"""FastAPI voice router (/api/v1/voice/asr, /tts, /demo-audio)."""

import re
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from backend.services.voice_adapter import (
    BhashiniVoiceAdapter,
    DEMO_AUDIO_DIR,
    DemoAudioManifest,
    VoiceAsrRequest,
    VoiceAsrResponse,
    VoiceTtsRequest,
    VoiceTtsResponse,
)
from backend.state_store import StateStore
from backend.tools.tool_a_consent import discard_if_revoked, get_state_store

SAFE_CLIP_ID_REGEX = re.compile(r"^[A-Za-z0-9_-]+$")

router = APIRouter(prefix="/api/v1/voice", tags=["voice"])

_default_voice_adapter: BhashiniVoiceAdapter | None = None


def get_voice_adapter() -> BhashiniVoiceAdapter:
    global _default_voice_adapter
    if _default_voice_adapter is None:
        _default_voice_adapter = BhashiniVoiceAdapter()
    return _default_voice_adapter


@router.post("/asr", response_model=VoiceAsrResponse)
async def voice_asr_endpoint(
    payload: VoiceAsrRequest,
    store: StateStore = Depends(get_state_store),
    adapter: BhashiniVoiceAdapter = Depends(get_voice_adapter),
) -> VoiceAsrResponse:
    discard_if_revoked(case_id=payload.case_id, session_id=None, store=store)
    return await adapter.transcribe_asr(payload)


@router.post("/tts", response_model=VoiceTtsResponse)
async def voice_tts_endpoint(
    payload: VoiceTtsRequest,
    store: StateStore = Depends(get_state_store),
    adapter: BhashiniVoiceAdapter = Depends(get_voice_adapter),
) -> VoiceTtsResponse:
    discard_if_revoked(case_id=payload.case_id, session_id=None, store=store)
    return await adapter.synthesize_tts(payload)


@router.get("/demo-audio", response_model=DemoAudioManifest)
def list_demo_audio_manifest(
    adapter: BhashiniVoiceAdapter = Depends(get_voice_adapter),
) -> DemoAudioManifest:
    return adapter.load_manifest()


@router.get("/demo-audio/{clip_id:path}")
def serve_demo_audio_clip(
    clip_id: str,
    adapter: BhashiniVoiceAdapter = Depends(get_voice_adapter),
) -> FileResponse:
    if not SAFE_CLIP_ID_REGEX.fullmatch(clip_id):
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "DEMO_CLIP_NOT_FOUND",
                "message": "Invalid demo audio clip identifier.",
            },
        )

    clip = adapter.get_demo_clip(clip_id)
    base_dir = DEMO_AUDIO_DIR.resolve()
    target_path = (base_dir / clip.filename).resolve()
    if not target_path.is_relative_to(base_dir) or not target_path.is_file():
        raise HTTPException(
            status_code=404,
            detail={
                "error_code": "DEMO_CLIP_NOT_FOUND",
                "message": "Demo audio file not found.",
            },
        )

    media_type = (
        "audio/wav" if target_path.suffix.lower() == ".wav" else "audio/mpeg"
    )
    return FileResponse(path=str(target_path), media_type=media_type)
