(function (global) {
  "use strict";

  const BC = (global.BharatCredit = global.BharatCredit || {});

  function playAudioSource(audioEl, src) {
    const target = audioEl || new Audio();
    target.src = src;
    const playPromise = target.play();
    if (playPromise && typeof playPromise.catch === "function") {
      playPromise.catch(function () {
        return null;
      });
    }
    return target;
  }

  function runBrowserSpeechRecognition() {
    return new Promise(function (resolve, reject) {
      const SpeechRec = global.SpeechRecognition || global.webkitSpeechRecognition;
      if (!SpeechRec) {
        reject(new Error("Browser SpeechRecognition API is unavailable."));
        return;
      }
      const recognition = new SpeechRec();
      recognition.lang = "kn-IN";
      recognition.interimResults = false;
      recognition.maxAlternatives = 1;

      let settled = false;
      const timer = setTimeout(function () {
        if (!settled) {
          settled = true;
          try {
            recognition.stop();
          } catch (_err) {
            return;
          }
          reject(new Error("Browser speech recognition timed out."));
        }
      }, 6000);

      recognition.onresult = function (event) {
        if (settled) {
          return;
        }
        settled = true;
        clearTimeout(timer);
        const transcript =
          event.results &&
          event.results[0] &&
          event.results[0][0] &&
          event.results[0][0].transcript
            ? event.results[0][0].transcript
            : "";
        resolve(transcript);
      };

      recognition.onerror = function (event) {
        if (settled) {
          return;
        }
        settled = true;
        clearTimeout(timer);
        reject(new Error(`Microphone/Speech error: ${event.error || "permission_denied"}`));
      };

      try {
        recognition.start();
      } catch (startErr) {
        settled = true;
        clearTimeout(timer);
        reject(startErr);
      }
    });
  }

  function speakBrowserTts(textKn) {
    if (!global.speechSynthesis || typeof global.SpeechSynthesisUtterance !== "function") {
      return false;
    }
    try {
      global.speechSynthesis.cancel();
      const utter = new global.SpeechSynthesisUtterance(textKn);
      utter.lang = "kn-IN";
      global.speechSynthesis.speak(utter);
      return true;
    } catch (_err) {
      return false;
    }
  }

  function defaultAsrClipId() {
    return BC.state && BC.state.persona_id === "REKHA"
      ? "turn_04_rekha_nudge_kn"
      : "turn_01_intake_kn";
  }

  function defaultTtsClipId() {
    return BC.state && BC.state.persona_id === "REKHA"
      ? "turn_04_rekha_nudge_kn"
      : "turn_03_kfs_readout_kn";
  }

  async function fallbackToDemoAsr(caseId, clipId, reason, onStatus) {
    if (typeof onStatus === "function" && reason) {
      onStatus(`${reason} Falling back cleanly to DEMO_CACHED_AUDIO.`);
    }
    const resp = await BC.api.voiceAsr({
      case_id: caseId,
      voice_mode: "DEMO_CACHED_AUDIO",
      clip_id: clipId || defaultAsrClipId(),
      source_language: "kn",
    });
    if (resp.audio_url) {
      playAudioSource(null, `${BC.state.api_base_url || ""}${resp.audio_url}`);
    }
    return resp;
  }

  async function fallbackToDemoTts(caseId, textKn, clipId, audioEl, reason, onStatus) {
    if (typeof onStatus === "function" && reason) {
      onStatus(`${reason} Playing DEMO_CACHED_AUDIO clip.`);
    }
    const resp = await BC.api.voiceTts({
      case_id: caseId,
      voice_mode: "DEMO_CACHED_AUDIO",
      text_kn: textKn,
      clip_id: clipId || defaultTtsClipId(),
      gender: "female",
    });
    if (resp.audio_url) {
      playAudioSource(audioEl, `${BC.state.api_base_url || ""}${resp.audio_url}`);
    }
    return resp;
  }

  async function runAsr(options) {
    const opts = options || {};
    const caseId = opts.caseId || BC.state.case_id;
    const mode = opts.voiceMode || BC.state.voice_mode || "DEMO_CACHED_AUDIO";
    const clipId = opts.clipId || defaultAsrClipId();
    const onStatus = opts.onStatus;

    if (mode === "DEMO_CACHED_AUDIO") {
      return fallbackToDemoAsr(caseId, clipId, null, onStatus);
    }

    if (mode === "FALLBACK_ASR_TTS") {
      try {
        const transcriptKn = await runBrowserSpeechRecognition();
        return {
          case_id: caseId,
          requested_mode: mode,
          mode_used: "FALLBACK_ASR_TTS",
          transcript_kn: transcriptKn,
          english_translation: "Captured via browser Web Speech API (kn-IN).",
          audio_url: null,
          fallback_directive: null,
          fallback_reason: null,
        };
      } catch (err) {
        return fallbackToDemoAsr(caseId, clipId, err.message, onStatus);
      }
    }

    const resp = await BC.api.voiceAsr({
      case_id: caseId,
      voice_mode: "LIVE_BHASHINI",
      audio_base64: opts.audioBase64 || null,
      clip_id: clipId,
      source_language: "kn",
    });

    if (resp.fallback_directive === "USE_BROWSER_WEB_SPEECH") {
      try {
        const transcriptKn = await runBrowserSpeechRecognition();
        return {
          case_id: caseId,
          requested_mode: "LIVE_BHASHINI",
          mode_used: "FALLBACK_ASR_TTS",
          transcript_kn: transcriptKn,
          english_translation: "Bhashini fallback -> browser Web Speech API (kn-IN).",
          audio_url: null,
          fallback_directive: null,
          fallback_reason: resp.fallback_reason,
        };
      } catch (micErr) {
        return fallbackToDemoAsr(
          caseId,
          clipId,
          `${resp.fallback_reason || "Bhashini fallback"} (${micErr.message})`,
          onStatus
        );
      }
    }

    if (resp.audio_url) {
      playAudioSource(null, `${BC.state.api_base_url || ""}${resp.audio_url}`);
    }
    return resp;
  }

  async function runTts(options) {
    const opts = options || {};
    const caseId = opts.caseId || BC.state.case_id;
    const mode = opts.voiceMode || BC.state.voice_mode || "DEMO_CACHED_AUDIO";
    const textKn =
      opts.textKn ||
      "ಪ್ರಧಾನ ಮಂತ್ರಿ ಮುದ್ರಾ ಯೋಜನೆ - ಕಿಶೋರ್ ಸಾಲ ₹3,00,000, ಅಡಮಾನ ರಹಿತ ಹಕ್ಕು (RBI/2025-26/206), ಮತ್ತು ಮಾಸಿಕ ಕಂತು ₹9,822.";
    const clipId = opts.clipId || defaultTtsClipId();
    const audioEl = opts.audioEl || null;
    const onStatus = opts.onStatus;

    if (mode === "DEMO_CACHED_AUDIO") {
      return fallbackToDemoTts(caseId, textKn, clipId, audioEl, null, onStatus);
    }

    if (mode === "FALLBACK_ASR_TTS") {
      const ok = speakBrowserTts(textKn);
      if (ok) {
        return {
          case_id: caseId,
          requested_mode: mode,
          mode_used: "FALLBACK_ASR_TTS",
          transcript_kn: textKn,
          english_translation: "Spoken via browser speechSynthesis (kn-IN).",
          audio_url: null,
        };
      }
      return fallbackToDemoTts(
        caseId,
        textKn,
        clipId,
        audioEl,
        "Browser speechSynthesis unavailable.",
        onStatus
      );
    }

    const resp = await BC.api.voiceTts({
      case_id: caseId,
      voice_mode: "LIVE_BHASHINI",
      text_kn: textKn,
      clip_id: clipId,
      gender: "female",
    });

    if (resp.audio_base64) {
      playAudioSource(audioEl, `data:audio/wav;base64,${resp.audio_base64}`);
      return resp;
    }

    if (resp.fallback_directive === "USE_BROWSER_WEB_SPEECH") {
      const ok = speakBrowserTts(textKn);
      if (ok) {
        return resp;
      }
      return fallbackToDemoTts(
        caseId,
        textKn,
        clipId,
        audioEl,
        resp.fallback_reason || "Bhashini TTS fallback.",
        onStatus
      );
    }

    if (resp.audio_url) {
      playAudioSource(audioEl, `${BC.state.api_base_url || ""}${resp.audio_url}`);
    }
    return resp;
  }

  BC.voice = {
    runAsr: runAsr,
    runTts: runTts,
  };
})(window);
