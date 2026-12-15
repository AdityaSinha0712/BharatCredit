(function (global) {
  "use strict";

  const BC = (global.BharatCredit = global.BharatCredit || {});

  function randomToken(len) {
    const chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    let out = "";
    for (let i = 0; i < len; i += 1) {
      out += chars.charAt(Math.floor(Math.random() * chars.length));
    }
    return out;
  }

  function personaDefaults(personaId) {
    if (personaId === "REKHA") {
      return {
        persona_id: "REKHA",
        owner_id: "OWNER_REKHA_SYNTHETIC",
        district: "Bengaluru Rural",
        loan_amount_inr: 300000,
        informal_principal_inr: 50000,
        informal_interest_annual_inr: 15000,
      };
    }
    return {
      persona_id: "SAVITHA",
      owner_id: "OWNER_SAVITHA_SYNTHETIC",
      district: "Ramanagara",
      loan_amount_inr: 300000,
      informal_principal_inr: 100000,
      informal_interest_annual_inr: 30000,
    };
  }

  function buildSessionIds(personaId) {
    const suffix = randomToken(6);
    const prefix = personaId === "REKHA" ? "REKHA" : "SAVITHA";
    return {
      case_id: `${prefix}_CASE_${suffix}`,
      session_id: `SESS_${prefix}_${suffix}`,
      consent_artefact_id: `CONSENT_103_${prefix}_${suffix}`,
    };
  }

  function resolveApiBase(connectivityMode) {
    return connectivityMode === "LOCAL_REPLAY" ? "http://localhost:8000" : "";
  }

  const initialPersona = personaDefaults("SAVITHA");
  const initialIds = buildSessionIds("SAVITHA");

  const state = {
    active_tab: "TAB1",
    persona_id: initialPersona.persona_id,
    case_id: initialIds.case_id,
    owner_id: initialPersona.owner_id,
    session_id: initialIds.session_id,
    district: initialPersona.district,
    loan_amount_inr: initialPersona.loan_amount_inr,
    missing_udyam_toggle: false,
    policy_as_of_date: "2026-11-15",
    voice_mode: "DEMO_CACHED_AUDIO",
    consent_status: "PENDING",
    consent_artefact_id: initialIds.consent_artefact_id,
    pending_approval_id: null,
    superflow_execution_id: null,
    superflow_approval_id: null,
    superflow_mode: null,
    superflow_status: "IDLE",
    superflow_halted: false,
    superflow_node_progress: [],
    superflow_trace: null,
    selected_guarantee: "CGTMSE_WOMEN_90",
    roi_calibration_badge: "MODELED ROI (PENDING FIELD CALIBRATION)",
    connectivity_mode: "LIVE_CLOUD",
    api_base_url: resolveApiBase("LIVE_CLOUD"),
    vendor_gstin_verified: true,
    ocr_audit_passed: true,
    selected_lender_id: "KAGB_PMMY",
    current_step: 1,
    latest_rebit_aa: null,
    latest_uli_dic: null,
    latest_doc_audit: null,
    latest_policy: null,
    latest_dossier: null,
    latest_cbs_offers: null,
    latest_cbs_receipt: null,
    latest_erasure_receipt: null,
    latest_counterfactuals: null,
    last_error: null,
  };

  const listeners = new Set();

  function subscribe(fn) {
    listeners.add(fn);
    return function unsubscribe() {
      listeners.delete(fn);
    };
  }

  function setState(patch) {
    const nextPatch = Object.assign({}, patch);
    if (nextPatch.connectivity_mode && nextPatch.api_base_url === undefined) {
      nextPatch.api_base_url = resolveApiBase(nextPatch.connectivity_mode);
    }
    Object.assign(state, nextPatch);
    listeners.forEach(function (fn) {
      try {
        fn(state, nextPatch);
      } catch (err) {
        if (global.console && global.console.error) {
          global.console.error("State listener error:", err);
        }
      }
    });
    return state;
  }

  function resetCaseSession(personaId) {
    const targetPersona = personaId || state.persona_id || "SAVITHA";
    const defs = personaDefaults(targetPersona);
    const ids = buildSessionIds(targetPersona);
    const defaultGuarantee = state.missing_udyam_toggle
      ? state.policy_as_of_date === "2026-11-01"
        ? "CGFMU_PRE_NOV2026"
        : "CGFMU_POST_NOV2026"
      : "CGTMSE_WOMEN_90";

    return setState({
      persona_id: defs.persona_id,
      owner_id: defs.owner_id,
      district: defs.district,
      loan_amount_inr: defs.loan_amount_inr,
      case_id: ids.case_id,
      session_id: ids.session_id,
      consent_artefact_id: ids.consent_artefact_id,
      consent_status: "PENDING",
      pending_approval_id: null,
      superflow_execution_id: null,
      superflow_approval_id: null,
      superflow_mode: null,
      superflow_status: "IDLE",
      superflow_halted: false,
      superflow_node_progress: [],
      superflow_trace: null,
      selected_guarantee: defaultGuarantee,
      vendor_gstin_verified: true,
      ocr_audit_passed: true,
      selected_lender_id: "KAGB_PMMY",
      current_step: 1,
      latest_rebit_aa: null,
      latest_uli_dic: null,
      latest_doc_audit: null,
      latest_policy: null,
      latest_dossier: null,
      latest_cbs_offers: null,
      latest_cbs_receipt: null,
      latest_erasure_receipt: null,
      latest_counterfactuals: null,
      last_error: null,
    });
  }

  function escapeHtml(raw) {
    return String(raw === null || raw === undefined ? "" : raw)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatInr(amount, decimals) {
    const num = Number(amount);
    if (!Number.isFinite(num)) {
      return "—";
    }
    const digits = typeof decimals === "number" ? decimals : 0;
    return (
      "₹" +
      num.toLocaleString("en-IN", {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      })
    );
  }

  function futureIstIso(hoursAhead) {
    const dt = new Date(Date.now() + (hoursAhead || 24) * 3600 * 1000);
    const istMs = dt.getTime() + 330 * 60 * 1000;
    const istDate = new Date(istMs);
    const pad = function (n) {
      return String(n).padStart(2, "0");
    };
    return (
      `${istDate.getUTCFullYear()}-${pad(istDate.getUTCMonth() + 1)}-${pad(istDate.getUTCDate())}` +
      `T${pad(istDate.getUTCHours())}:${pad(istDate.getUTCMinutes())}:${pad(istDate.getUTCSeconds())}+05:30`
    );
  }

  BC.state = state;
  BC.subscribe = subscribe;
  BC.setState = setState;
  BC.resetCaseSession = resetCaseSession;
  BC.personaDefaults = personaDefaults;
  BC.escapeHtml = escapeHtml;
  BC.formatInr = formatInr;
  BC.futureIstIso = futureIstIso;
})(window);
