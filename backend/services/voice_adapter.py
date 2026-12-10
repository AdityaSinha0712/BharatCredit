"""Split client/server Kannada voice adapter (LIVE_BHASHINI, FALLBACK_ASR_TTS, DEMO_CACHED_AUDIO)."""

import asyncio
import json
from pathlib import Path
from typing import Any, Literal

from fastapi import HTTPException
import httpx
from pydantic import BaseModel, ConfigDict, Field

from backend.config import Settings, get_settings

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEMO_AUDIO_DIR = REPO_ROOT / "backend" / "assets" / "demo_audio"
DEFAULT_MANIFEST_PATH = DEMO_AUDIO_DIR / "manifest.json"

VoiceMode = Literal["LIVE_BHASHINI", "FALLBACK_ASR_TTS", "DEMO_CACHED_AUDIO"]


class DemoAudioClip(BaseModel):
    model_config = ConfigDict(extra="forbid")

    clip_id: str = Field(..., min_length=1)
    filename: str = Field(..., min_length=1)
    speaker: str = Field(..., min_length=1)
    kannada_transcript: str = Field(..., min_length=1)
    english_translation: str = Field(..., min_length=1)
    scenario_tag: Literal["SCENARIO_1", "SCENARIO_3", "SCENARIO_4"]


class DemoAudioManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provenance_badge: Literal["ILLUSTRATIVE (SYNTHETIC)"]
    clips: dict[str, DemoAudioClip]


class VoiceAsrRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(..., min_length=1)
    voice_mode: VoiceMode = "LIVE_BHASHINI"
    audio_base64: str | None = None
    clip_id: str | None = None
    source_language: Literal["kn"] = "kn"


class VoiceAsrResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    requested_mode: VoiceMode
    mode_used: VoiceMode
    transcript_kn: str | None = None
    english_translation: str | None = None
    audio_url: str | None = None
    fallback_directive: Literal["USE_BROWSER_WEB_SPEECH"] | None = None
    fallback_reason: str | None = None


class VoiceTtsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(..., min_length=1)
    voice_mode: VoiceMode = "LIVE_BHASHINI"
    text_kn: str = Field(..., min_length=1)
    clip_id: str | None = None
    gender: Literal["female"] = "female"


class VoiceTtsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    requested_mode: VoiceMode
    mode_used: VoiceMode
    audio_base64: str | None = None
    audio_url: str | None = None
    transcript_kn: str | None = None
    english_translation: str | None = None
    fallback_directive: Literal["USE_BROWSER_WEB_SPEECH"] | None = None
    fallback_reason: str | None = None


class BhashiniVoiceAdapter:
    def __init__(
        self,
        settings: Settings | None = None,
        manifest_path: Path | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        timeout_sec: float = 3.5,
    ) -> None:
        self._explicit_settings = settings
        self.manifest_path = manifest_path or DEFAULT_MANIFEST_PATH
        self.transport = transport
        self.timeout_sec = timeout_sec
        self._manifest_cache: DemoAudioManifest | None = None
        self._pipeline_cache: dict[str, str] | None = None
        self._pipeline_lock = asyncio.Lock()

    def _settings(self) -> Settings:
        return self._explicit_settings or get_settings()

    def load_manifest(self) -> DemoAudioManifest:
        if self._manifest_cache is None:
            raw = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            self._manifest_cache = DemoAudioManifest.model_validate(raw)
        return self._manifest_cache

    def get_demo_clip(self, clip_id: str) -> DemoAudioClip:
        manifest = self.load_manifest()
        clip = manifest.clips.get(clip_id)
        if clip is None:
            raise HTTPException(
                status_code=404,
                detail={
                    "error_code": "DEMO_CLIP_NOT_FOUND",
                    "message": f"Unknown demo audio clip_id: {clip_id!r}",
                },
            )
        return clip

    @staticmethod
    def resolve_asr_clip_id(case_id: str, clip_id: str | None) -> str:
        if clip_id and clip_id.strip():
            return clip_id.strip()
        if "REKHA" in case_id.upper():
            return "turn_04_rekha_nudge_kn"
        return "turn_01_intake_kn"

    @staticmethod
    def resolve_tts_clip_id(case_id: str, clip_id: str | None) -> str:
        if clip_id and clip_id.strip():
            return clip_id.strip()
        if "REKHA" in case_id.upper():
            return "turn_04_rekha_nudge_kn"
        return "turn_03_kfs_readout_kn"

    async def _get_ulca_pipeline_config(
        self, client: httpx.AsyncClient, settings: Settings
    ) -> dict[str, str]:
        if self._pipeline_cache is not None:
            return self._pipeline_cache

        async with self._pipeline_lock:
            if self._pipeline_cache is not None:
                return self._pipeline_cache

            ulca_payload = {
                "pipelineTasks": [
                    {"taskType": "asr", "config": {"language": {"sourceLanguage": "kn"}}},
                    {"taskType": "tts", "config": {"language": {"sourceLanguage": "kn"}}},
                ],
                "pipelineRequestConfig": {"pipelineId": "64392f96daac500b55c543cd"},
            }
            headers = {
                "userID": settings.BHASHINI_USER_ID,
                "ulcaApiKey": settings.BHASHINI_API_KEY,
            }
            resp = await client.post(
                settings.BHASHINI_ULCA_URL, json=ulca_payload, headers=headers
            )
            if resp.status_code >= 400:
                raise httpx.HTTPStatusError(
                    f"ULCA HTTP {resp.status_code}",
                    request=resp.request,
                    response=resp,
                )

            data: dict[str, Any] = resp.json()
            endpoint_cfg = data["pipelineInferenceAPIEndPoint"]
            callback_url = str(endpoint_cfg["callbackUrl"])
            auth_key_info = endpoint_cfg["inferenceApiKey"]
            auth_header_name = str(auth_key_info["name"])
            auth_header_value = str(auth_key_info["value"])

            asr_service_id = ""
            tts_service_id = ""
            for task_cfg in data.get("pipelineResponseConfig", []):
                t_type = task_cfg.get("taskType")
                configs = task_cfg.get("config") or []
                if configs:
                    svc_id = str(configs[0].get("serviceId", ""))
                    if t_type == "asr" and not asr_service_id:
                        asr_service_id = svc_id
                    elif t_type == "tts" and not tts_service_id:
                        tts_service_id = svc_id

            self._pipeline_cache = {
                "callback_url": callback_url,
                "auth_header_name": auth_header_name,
                "auth_header_value": auth_header_value,
                "asr_service_id": asr_service_id or "ai4bharat/conformer-multilingual-dravidian-gpu--t4",
                "tts_service_id": tts_service_id or "ai4bharat/indic-tts-coqui-dravidian-gpu--t4",
            }
            return self._pipeline_cache

    async def transcribe_asr(self, payload: VoiceAsrRequest) -> VoiceAsrResponse:
        if payload.voice_mode == "DEMO_CACHED_AUDIO":
            resolved_clip_id = self.resolve_asr_clip_id(
                payload.case_id, payload.clip_id
            )
            clip = self.get_demo_clip(resolved_clip_id)
            return VoiceAsrResponse(
                case_id=payload.case_id,
                requested_mode=payload.voice_mode,
                mode_used="DEMO_CACHED_AUDIO",
                transcript_kn=clip.kannada_transcript,
                english_translation=clip.english_translation,
                audio_url=f"/api/v1/voice/demo-audio/{clip.clip_id}",
            )

        if payload.voice_mode == "FALLBACK_ASR_TTS":
            return VoiceAsrResponse(
                case_id=payload.case_id,
                requested_mode=payload.voice_mode,
                mode_used="FALLBACK_ASR_TTS",
                fallback_directive="USE_BROWSER_WEB_SPEECH",
                fallback_reason="CLIENT_SELECTED_BROWSER_WEB_SPEECH",
            )

        settings = self._settings()
        if not (
            settings.BHASHINI_USER_ID
            and settings.BHASHINI_API_KEY
            and settings.BHASHINI_ULCA_URL
        ):
            return VoiceAsrResponse(
                case_id=payload.case_id,
                requested_mode=payload.voice_mode,
                mode_used="FALLBACK_ASR_TTS",
                fallback_directive="USE_BROWSER_WEB_SPEECH",
                fallback_reason="MISSING_BHASHINI_CREDENTIALS",
            )

        if not payload.audio_base64:
            return VoiceAsrResponse(
                case_id=payload.case_id,
                requested_mode=payload.voice_mode,
                mode_used="FALLBACK_ASR_TTS",
                fallback_directive="USE_BROWSER_WEB_SPEECH",
                fallback_reason="MISSING_AUDIO_BASE64",
            )

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_sec, transport=self.transport
            ) as client:
                cfg = await self._get_ulca_pipeline_config(client, settings)
                dhruva_req = {
                    "pipelineTasks": [
                        {
                            "taskType": "asr",
                            "config": {
                                "language": {"sourceLanguage": payload.source_language},
                                "serviceId": cfg["asr_service_id"],
                                "audioFormat": "wav",
                                "samplingRate": 16000,
                            },
                        }
                    ],
                    "inputData": {"audio": [{"audioContent": payload.audio_base64}]},
                }
                resp = await client.post(
                    cfg["callback_url"],
                    json=dhruva_req,
                    headers={cfg["auth_header_name"]: cfg["auth_header_value"]},
                )
                if resp.status_code >= 400:
                    return VoiceAsrResponse(
                        case_id=payload.case_id,
                        requested_mode=payload.voice_mode,
                        mode_used="FALLBACK_ASR_TTS",
                        fallback_directive="USE_BROWSER_WEB_SPEECH",
                        fallback_reason=f"BHASHINI_HTTP_{resp.status_code}",
                    )
                body = resp.json()
                transcript = str(
                    body["pipelineResponse"][0]["output"][0]["source"]
                )
                return VoiceAsrResponse(
                    case_id=payload.case_id,
                    requested_mode=payload.voice_mode,
                    mode_used="LIVE_BHASHINI",
                    transcript_kn=transcript,
                )
        except httpx.TimeoutException:
            return VoiceAsrResponse(
                case_id=payload.case_id,
                requested_mode=payload.voice_mode,
                mode_used="FALLBACK_ASR_TTS",
                fallback_directive="USE_BROWSER_WEB_SPEECH",
                fallback_reason="BHASHINI_TIMEOUT_EXCEEDED_3_5S",
            )
        except httpx.HTTPStatusError as exc:
            return VoiceAsrResponse(
                case_id=payload.case_id,
                requested_mode=payload.voice_mode,
                mode_used="FALLBACK_ASR_TTS",
                fallback_directive="USE_BROWSER_WEB_SPEECH",
                fallback_reason=f"BHASHINI_HTTP_{exc.response.status_code}",
            )
        except Exception:
            return VoiceAsrResponse(
                case_id=payload.case_id,
                requested_mode=payload.voice_mode,
                mode_used="FALLBACK_ASR_TTS",
                fallback_directive="USE_BROWSER_WEB_SPEECH",
                fallback_reason="BHASHINI_UPSTREAM_ERROR",
            )

    async def synthesize_tts(self, payload: VoiceTtsRequest) -> VoiceTtsResponse:
        if payload.voice_mode == "DEMO_CACHED_AUDIO":
            resolved_clip_id = self.resolve_tts_clip_id(
                payload.case_id, payload.clip_id
            )
            clip = self.get_demo_clip(resolved_clip_id)
            return VoiceTtsResponse(
                case_id=payload.case_id,
                requested_mode=payload.voice_mode,
                mode_used="DEMO_CACHED_AUDIO",
                audio_url=f"/api/v1/voice/demo-audio/{clip.clip_id}",
                transcript_kn=clip.kannada_transcript,
                english_translation=clip.english_translation,
            )

        if payload.voice_mode == "FALLBACK_ASR_TTS":
            return VoiceTtsResponse(
                case_id=payload.case_id,
                requested_mode=payload.voice_mode,
                mode_used="FALLBACK_ASR_TTS",
                fallback_directive="USE_BROWSER_WEB_SPEECH",
                fallback_reason="CLIENT_SELECTED_BROWSER_WEB_SPEECH",
            )

        settings = self._settings()
        if not (
            settings.BHASHINI_USER_ID
            and settings.BHASHINI_API_KEY
            and settings.BHASHINI_ULCA_URL
        ):
            return VoiceTtsResponse(
                case_id=payload.case_id,
                requested_mode=payload.voice_mode,
                mode_used="FALLBACK_ASR_TTS",
                fallback_directive="USE_BROWSER_WEB_SPEECH",
                fallback_reason="MISSING_BHASHINI_CREDENTIALS",
            )

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_sec, transport=self.transport
            ) as client:
                cfg = await self._get_ulca_pipeline_config(client, settings)
                dhruva_req = {
                    "pipelineTasks": [
                        {
                            "taskType": "tts",
                            "config": {
                                "language": {"sourceLanguage": "kn"},
                                "serviceId": cfg["tts_service_id"],
                                "gender": payload.gender,
                                "samplingRate": 16000,
                            },
                        }
                    ],
                    "inputData": {"input": [{"source": payload.text_kn}]},
                }
                resp = await client.post(
                    cfg["callback_url"],
                    json=dhruva_req,
                    headers={cfg["auth_header_name"]: cfg["auth_header_value"]},
                )
                if resp.status_code >= 400:
                    return VoiceTtsResponse(
                        case_id=payload.case_id,
                        requested_mode=payload.voice_mode,
                        mode_used="FALLBACK_ASR_TTS",
                        fallback_directive="USE_BROWSER_WEB_SPEECH",
                        fallback_reason=f"BHASHINI_HTTP_{resp.status_code}",
                    )
                body = resp.json()
                audio_b64 = str(
                    body["pipelineResponse"][0]["audio"][0]["audioContent"]
                )
                return VoiceTtsResponse(
                    case_id=payload.case_id,
                    requested_mode=payload.voice_mode,
                    mode_used="LIVE_BHASHINI",
                    audio_base64=audio_b64,
                    transcript_kn=payload.text_kn,
                )
        except httpx.TimeoutException:
            return VoiceTtsResponse(
                case_id=payload.case_id,
                requested_mode=payload.voice_mode,
                mode_used="FALLBACK_ASR_TTS",
                fallback_directive="USE_BROWSER_WEB_SPEECH",
                fallback_reason="BHASHINI_TIMEOUT_EXCEEDED_3_5S",
            )
        except httpx.HTTPStatusError as exc:
            return VoiceTtsResponse(
                case_id=payload.case_id,
                requested_mode=payload.voice_mode,
                mode_used="FALLBACK_ASR_TTS",
                fallback_directive="USE_BROWSER_WEB_SPEECH",
                fallback_reason=f"BHASHINI_HTTP_{exc.response.status_code}",
            )
        except Exception:
            return VoiceTtsResponse(
                case_id=payload.case_id,
                requested_mode=payload.voice_mode,
                mode_used="FALLBACK_ASR_TTS",
                fallback_directive="USE_BROWSER_WEB_SPEECH",
                fallback_reason="BHASHINI_UPSTREAM_ERROR",
            )
