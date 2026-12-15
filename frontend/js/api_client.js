(function (global) {
  "use strict";

  const BC = (global.BharatCredit = global.BharatCredit || {});

  class ApiError extends Error {
    constructor(status, errorCode, message, detail) {
      super(message || errorCode || `HTTP ${status}`);
      this.name = "ApiError";
      this.status = status;
      this.error_code = errorCode || `HTTP_${status}`;
      this.message = message || errorCode || `Request failed with HTTP ${status}`;
      this.detail = detail || null;
    }
  }

  function apiBase() {
    return (BC.state && BC.state.api_base_url) || "";
  }

  function parseErrorDetail(status, body) {
    if (body && typeof body === "object") {
      const detail = body.detail;
      if (detail && typeof detail === "object" && !Array.isArray(detail)) {
        return new ApiError(
          status,
          detail.error_code || `HTTP_${status}`,
          detail.message || JSON.stringify(detail),
          detail
        );
      }
      if (Array.isArray(detail)) {
        const msg = detail
          .map(function (item) {
            return item.msg || JSON.stringify(item);
          })
          .join("; ");
        return new ApiError(status, "VALIDATION_ERROR", msg, detail);
      }
      if (typeof detail === "string") {
        return new ApiError(status, `HTTP_${status}`, detail, detail);
      }
    }
    return new ApiError(status, `HTTP_${status}`, `Request failed with HTTP ${status}`, body);
  }

  async function requestJson(path, options) {
    const opts = Object.assign({ method: "GET", headers: {} }, options || {});
    const headers = Object.assign({ Accept: "application/json" }, opts.headers);
    if (opts.body !== undefined && typeof opts.body !== "string") {
      headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(opts.body);
    }
    opts.headers = headers;

    let response;
    try {
      response = await fetch(`${apiBase()}${path}`, opts);
    } catch (networkErr) {
      throw new ApiError(
        503,
        "SERVICE_UNAVAILABLE",
        `Backend unreachable: ${networkErr.message || "network error"}`,
        null
      );
    }

    const contentType = response.headers.get("content-type") || "";
    let body = null;
    if (contentType.includes("application/json")) {
      try {
        body = await response.json();
      } catch (_parseErr) {
        body = null;
      }
    } else {
      body = await response.text();
    }

    if (!response.ok) {
      throw parseErrorDetail(response.status, body);
    }
    return body;
  }

  function renderErrorBanner(targetEl, err, onRetry) {
    if (!targetEl) {
      return;
    }
    const status = err && err.status ? err.status : 500;
    const code = err && err.error_code ? err.error_code : "REQUEST_ERROR";
    const msg = err && err.message ? err.message : String(err);
    const retryBtnId = `retry-${Date.now()}-${Math.floor(Math.random() * 1000)}`;

    targetEl.classList.remove("hidden");
    targetEl.className = "callout callout-danger";
    targetEl.innerHTML =
      `<div class="row-between">` +
      `<span><strong>HTTP ${BC.escapeHtml(status)} ${BC.escapeHtml(code)}:</strong> ${BC.escapeHtml(msg)}</span>` +
      (typeof onRetry === "function"
        ? `<button id="${retryBtnId}" class="btn" type="button">Retry</button>`
        : "") +
      `</div>`;

    if (typeof onRetry === "function") {
      const btn = document.getElementById(retryBtnId);
      if (btn) {
        btn.addEventListener("click", function () {
          targetEl.classList.add("hidden");
          onRetry();
        });
      }
    }
  }

  const api = {
    ApiError: ApiError,
    renderErrorBanner: renderErrorBanner,

    getHealth: function () {
      return requestJson("/health");
    },

    grantConsent: function (payload) {
      return requestJson("/api/v1/tools/a/consent/grant", {
        method: "POST",
        body: payload,
      });
    },

    verifyConsent: function (payload) {
      return requestJson("/api/v1/tools/a/consent/verify", {
        method: "POST",
        body: payload,
      });
    },

    revokePurgeConsent: function (payload) {
      return requestJson("/api/v1/tools/a/consent/revoke-purge", {
        method: "POST",
        body: payload,
      });
    },

    getConsentAuditLog: function (consentArtefactId, limit) {
      const params = new URLSearchParams();
      if (consentArtefactId) {
        params.set("consent_artefact_id", consentArtefactId);
      }
      if (typeof limit === "number") {
        params.set("limit", String(limit));
      }
      const qs = params.toString();
      return requestJson(`/api/v1/tools/a/consent/audit-log${qs ? `?${qs}` : ""}`);
    },

    fetchMockAA: function (payload) {
      return requestJson("/api/v1/mock/aa", {
        method: "POST",
        body: payload,
      });
    },

    checkMockUliDic: function (payload) {
      return requestJson("/api/v1/mock/uli-dic", {
        method: "POST",
        body: payload,
      });
    },

    callMockCbs: function (payload) {
      return requestJson("/api/v1/mock/cbs", {
        method: "POST",
        body: payload,
      });
    },

    auditDocument: function (payload) {
      return requestJson("/api/v1/tools/doc-audit", {
        method: "POST",
        body: payload,
      });
    },

    auditDocumentUpload: async function (formData) {
      let response;
      try {
        response = await fetch(`${apiBase()}/api/v1/tools/doc-audit`, {
          method: "POST",
          headers: { Accept: "application/json" },
          body: formData,
        });
      } catch (networkErr) {
        throw new ApiError(
          503,
          "SERVICE_UNAVAILABLE",
          `Backend unreachable: ${networkErr.message || "network error"}`,
          null
        );
      }

      const contentType = response.headers.get("content-type") || "";
      const body = contentType.includes("application/json")
        ? await response.json().catch(function () { return null; })
        : await response.text();

      if (!response.ok) {
        throw parseErrorDetail(response.status, body);
      }
      return body;
    },

    verifyPolicy: function (payload) {
      return requestJson("/api/v1/tools/b/policy/verify", {
        method: "POST",
        body: payload,
      });
    },

    getCounterfactuals: function (caseId, personaId) {
      const p = encodeURIComponent(personaId || "REKHA");
      return requestJson(`/api/v1/tools/d/counterfactuals/${encodeURIComponent(caseId)}?persona_id=${p}`);
    },

    compileDossier: function (payload) {
      return requestJson("/api/v1/tools/e/dossier", {
        method: "POST",
        body: payload,
      });
    },

    computeBranchPnl: function (payload) {
      return requestJson("/api/v1/economics/pnl", {
        method: "POST",
        body: payload,
      });
    },

    getFairnessAudit: function () {
      return requestJson("/api/v1/economics/fairness-audit");
    },

    saveCognisMilestones: function (payload) {
      return requestJson("/api/v1/cognis/milestones/save", {
        method: "POST",
        body: payload,
      });
    },

    triggerCognis7dNudge: function (payload) {
      return requestJson("/api/v1/cognis/nudge-7d", {
        method: "POST",
        body: payload,
      });
    },

    voiceAsr: function (payload) {
      return requestJson("/api/v1/voice/asr", {
        method: "POST",
        body: payload,
      });
    },

    voiceTts: function (payload) {
      return requestJson("/api/v1/voice/tts", {
        method: "POST",
        body: payload,
      });
    },

    getDemoAudioManifest: function () {
      return requestJson("/api/v1/voice/demo-audio");
    },

    getDemoAudioUrl: function (clipId) {
      return `${apiBase()}/api/v1/voice/demo-audio/${encodeURIComponent(clipId)}`;
    },

    getKfsPdfUrl: function (caseId, personaId) {
      return `${apiBase()}/api/v1/tools/e/download/kfs/${encodeURIComponent(caseId)}.pdf?persona_id=${encodeURIComponent(personaId || "SAVITHA")}`;
    },

    triggerSuperflow: function (payload) {
      return requestJson("/api/v1/superflow/trigger", {
        method: "POST",
        body: payload,
      });
    },

    approveSuperflow: function (payload) {
      return requestJson("/api/v1/superflow/approve", {
        method: "POST",
        body: payload,
      });
    },

    getSuperflowTrace: function (executionId, caseId) {
      const qs = caseId ? `?case_id=${encodeURIComponent(caseId)}` : "";
      return requestJson(`/api/v1/superflow/trace/${encodeURIComponent(executionId)}${qs}`);
    },
  };

  BC.api = api;
})(window);
