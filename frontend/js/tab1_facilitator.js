(function (global) {
  "use strict";

  const BC = (global.BharatCredit = global.BharatCredit || {});

  function updateStepper(activeStep) {
    BC.setState({ current_step: activeStep });
    const items = document.querySelectorAll("#stepper-steps .stepper-item");
    items.forEach(function (li) {
      const stepNum = Number(li.getAttribute("data-step"));
      li.classList.toggle("is-active", stepNum === activeStep);
    });
  }

  function appendTranscript(knText, enText, tag) {
    const feed = document.getElementById("voice-transcript-feed");
    if (!feed) {
      return;
    }
    const entry = document.createElement("div");
    entry.className = "transcript-entry";
    const esc = BC.escapeHtml;
    entry.innerHTML =
      `<div class="kn-lg">${esc(knText)}</div>` +
      `<div class="card-subtitle">${tag ? `[${esc(tag)}] ` : ""}${esc(enText)}</div>`;
    feed.appendChild(entry);
    feed.scrollTop = feed.scrollHeight;
  }

  function renderPersonaChrome() {
    const isRekha = BC.state.persona_id === "REKHA";
    const debtCard = document.getElementById("informal-debt-card");
    if (debtCard) {
      if (isRekha) {
        debtCard.innerHTML =
          `<strong>Disclosed Informal &amp; Micro-Overdue (Rekha):</strong> Informal hand-loan ` +
          `<span class="mono">₹50,000</span> (<span class="mono">₹15,000/yr</span> interest) + ` +
          `<span class="mono">₹1,800</span> gold-loan overdue &amp; 2 inward bounces (Tier 3 Coaching Case).`;
      } else {
        debtCard.innerHTML =
          `<strong>Informal Hand-Loan Disclosed (Savitha):</strong> Principal <span class="mono">₹1,00,000</span> ` +
          `at <span class="mono">2.5%/mo</span> (<span class="mono">₹2,500/mo</span> | <span class="mono">₹30,000/yr</span>). ` +
          `Included strictly in Tool C Core DSCR numerator.`;
      }
    }

    const rekhaPanel = document.getElementById("rekha-coaching-panel");
    if (rekhaPanel) {
      rekhaPanel.classList.toggle("hidden", !isRekha);
    }

    const kfsLink = document.getElementById("link-tab1-kfs-pdf");
    if (kfsLink) {
      kfsLink.href = BC.api.getKfsPdfUrl(BC.state.case_id, BC.state.persona_id);
    }

    const cognisPill = document.getElementById("cognis-session-pill");
    if (cognisPill) {
      if (BC.state.consent_status === "REVOKED") {
        cognisPill.className = "badge badge-danger mono";
        cognisPill.textContent = "Cognis: Purged";
      } else if (BC.state.consent_status === "ACTIVE") {
        cognisPill.className = "badge badge-primary mono";
        if (BC.state.cognis_milestones_saved_count > 0) {
          cognisPill.textContent = `Cognis Memory: Active — ${BC.state.cognis_milestones_saved_count} Milestones Saved`;
        } else {
          cognisPill.textContent = `Cognis: ${BC.state.case_id}`;
        }
      } else {
        cognisPill.className = "badge badge-neutral mono";
        cognisPill.textContent = "Cognis: Ready";
      }
    }
  }

  function renderUdyamDicCard(uliResp) {
    const card = document.getElementById("udyam-dic-card");
    if (!card) {
      return;
    }
    const esc = BC.escapeHtml;
    const isMissing = BC.state.missing_udyam_toggle;
    card.classList.toggle("hidden", !isMissing);
    if (!isMissing) {
      return;
    }

    const bodyHtml =
      uliResp && uliResp.dic_office
        ? `<div class="callout callout-warning">` +
          `<strong>Pre-Filled Udyam / SIDBI UAP Hand-Off (${esc(uliResp.dic_routing_id)}):</strong> ` +
          `NIC <span class="mono">${esc(uliResp.nic_2008_code)}</span> (Custom Tailoring) routed to ` +
          `<strong>${esc(uliResp.dic_office.office_name)}</strong> — ${esc(uliResp.dic_office.address)} ` +
          `(${esc(uliResp.dic_office.email)} | ${esc(uliResp.dic_office.phone)}). ` +
          `Zero-Delay Fallback: <span class="mono">${esc(uliResp.zero_delay_fallback_scheme)}</span>.` +
          `</div>`
        : `<p style="margin:0;">Missing Udyam active for <strong>${esc(BC.state.district)}</strong> (NIC 14105). Approve Purpose Code 103 or sync to generate sandbox DIC routing packet.</p>`;

    const existingBody = card.querySelector("[data-udyam-body]");
    if (existingBody) {
      existingBody.innerHTML = bodyHtml;
    } else {
      const div = document.createElement("div");
      div.setAttribute("data-udyam-body", "true");
      div.innerHTML = bodyHtml;
      const oldP = card.querySelector("p");
      if (oldP) {
        oldP.replaceWith(div);
      } else {
        card.appendChild(div);
      }
    }
  }

  function renderPolicyCards(policyResp) {
    const eligList = document.getElementById("eligible-schemes-list");
    const disqList = document.getElementById("disqualified-schemes-list");
    if (!policyResp || !eligList || !disqList) {
      return;
    }
    const esc = BC.escapeHtml;
    const citationByCircular = {};
    (policyResp.verified_citations || []).forEach(function (cit) {
      if (!citationByCircular[cit.circular_id]) {
        citationByCircular[cit.circular_id] = cit;
      }
    });

    function buildSnippet(circularId) {
      const cit = citationByCircular[circularId];
      if (!cit) {
        return "";
      }
      const matchBadge = cit.verbatim_match ? "VERBATIM_MATCH: TRUE" : "VERBATIM_MATCH: FALSE";
      return (
        `<details class="verbatim-snippet">` +
        `<summary>Verbatim Primary Source Snippet (${esc(cit.circular_id)} · ${esc(matchBadge)})</summary>` +
        `<blockquote>${esc(cit.verbatim_excerpt)}</blockquote>` +
        `<div class="card-subtitle">Clause: ${esc(cit.clause_ref)} · Source: ${esc(cit.source_file || "local citation")}</div>` +
        `</details>`
      );
    }

    const eligibleAll = [].concat(
      policyResp.eligible_schemes || [],
      policyResp.conditional_schemes || []
    );
    eligList.innerHTML = eligibleAll
      .map(function (s) {
        const badgeCls = s.status === "ELIGIBLE" ? "badge-primary" : "badge-warning";
        return (
          `<div class="scheme-item is-eligible">` +
          `<div class="row-between"><strong>${esc(s.name)}</strong>` +
          `<span class="badge ${badgeCls} mono">${esc(s.status)}</span></div>` +
          `<p style="margin:6px 0 0;font-size:12px;">${esc(s.reason)}</p>` +
          buildSnippet(s.circular_id) +
          `</div>`
        );
      })
      .join("");

    disqList.innerHTML = (policyResp.disqualified_schemes || [])
      .map(function (s) {
        return (
          `<div class="scheme-item is-disqualified">` +
          `<div class="row-between"><strong>${esc(s.name)}</strong>` +
          `<span class="badge badge-danger mono">${esc(s.status)}</span></div>` +
          `<p style="margin:6px 0 0;font-size:12px;">${esc(s.reason)}</p>` +
          buildSnippet(s.circular_id) +
          `</div>`
        );
      })
      .join("");
  }

  function renderMultiLenderTable(cbsResp) {
    const table = document.getElementById("multi-lender-table");
    if (!table || !cbsResp) {
      return;
    }
    const tbody = table.querySelector("tbody");
    if (!tbody) {
      return;
    }
    const esc = BC.escapeHtml;
    const fmt = BC.formatInr;
    const base = BC.state.api_base_url || "";
    const citation = cbsResp.regulatory_citation || "RBI/2025-26/36 Para 6";

    let caption = table.querySelector("caption");
    if (!caption) {
      caption = document.createElement("caption");
      caption.style.textAlign = "left";
      caption.style.marginBottom = "8px";
      table.prepend(caption);
    }
    caption.innerHTML =
      `<span class="badge badge-primary mono">${esc(citation)}</span> ` +
      `<span class="card-subtitle">Unbiased Multi-Lender View — Matched &amp; Explicitly Named Unmatched Lenders (Zero Dark Patterns · ₹0 Borrower Fee)</span>`;

    const matchedRows = (cbsResp.matched_lenders || []).map(function (item, idx) {
      const checked =
        BC.state.selected_lender_id === item.lender_id || (idx === 0 && !BC.state.selected_lender_id)
          ? "checked"
          : "";
      return (
        `<tr>` +
        `<td><label><input type="radio" name="cbs_lender_choice" value="${esc(item.lender_id)}" ${checked} /> ` +
        `<strong>${esc(item.lender_name)}</strong></label></td>` +
        `<td><span class="badge badge-primary">MATCHED</span></td>` +
        `<td class="num">${Number(item.apr_pct).toFixed(2)}%</td>` +
        `<td class="num">${esc(fmt(item.emi_inr, 2))}</td>` +
        `<td>${esc(item.scheme_name)} (${esc(item.tenure_months)}m) · Processing Fee ${esc(fmt(item.processing_fee_inr))} · ` +
        `<a href="${esc(base + item.kfs_preview_path)}?persona_id=${esc(BC.state.persona_id)}" target="_blank" rel="noopener">KFS PDF</a></td>` +
        `</tr>`
      );
    });

    const unmatchedRows = (cbsResp.unmatched_lenders || []).map(function (item) {
      return (
        `<tr>` +
        `<td><strong>${esc(item.lender_name)}</strong></td>` +
        `<td><span class="badge badge-neutral">UNMATCHED</span></td>` +
        `<td class="num">—</td>` +
        `<td class="num">—</td>` +
        `<td>${esc(item.reason)} (<span class="mono">${esc(item.reason_code)}</span>)</td>` +
        `</tr>`
      );
    });

    tbody.innerHTML = matchedRows.concat(unmatchedRows).join("");
    tbody.querySelectorAll('input[name="cbs_lender_choice"]').forEach(function (radio) {
      radio.addEventListener("change", function () {
        if (radio.checked) {
          BC.setState({ selected_lender_id: radio.value });
        }
      });
    });
  }

  function renderCounterfactualLadder(cfResp) {
    const ladder = document.getElementById("rekha-progression-ladder");
    if (!ladder || !cfResp || !Array.isArray(cfResp.milestones)) {
      return;
    }
    const esc = BC.escapeHtml;
    const fmt = BC.formatInr;
    ladder.innerHTML = cfResp.milestones
      .map(function (m) {
        const badgeCls = m.dscr_pass ? "badge-primary" : "badge-danger";
        const deltaStr = m.milestone === "T0" ? "Baseline" : `+${Number(m.delta_vs_t0).toFixed(2)} pts`;
        return (
          `<div class="ladder-step">` +
          `<div class="row-between"><span class="kpi-label">${esc(m.milestone)}</span>` +
          `<span class="badge ${badgeCls} mono">${Number(m.core_dscr).toFixed(2)}x ${m.dscr_pass ? "PASS" : "FAIL"}</span></div>` +
          `<div class="kpi-value">${Number(m.bcri).toFixed(2)}</div>` +
          `<div class="card-subtitle">${esc(m.tier)} · ${esc(deltaStr)} · Loan ${esc(fmt(m.loan_amount_inr))} (EMI ${esc(fmt(m.emi, 2))})</div>` +
          `</div>`
        );
      })
      .join("");
  }

  async function syncPolicyAndUli() {
    if (BC.state.consent_status === "REVOKED") {
      return;
    }
    try {
      const policy = await BC.api.verifyPolicy({
        case_id: BC.state.case_id,
        policy_as_of_date: BC.state.policy_as_of_date,
        loan_amount_inr: BC.state.loan_amount_inr,
        existing_unit: true,
        is_woman_owned: true,
        udyam_registered: !BC.state.missing_udyam_toggle,
        requested_guarantees: [
          BC.state.missing_udyam_toggle
            ? BC.state.policy_as_of_date === "2026-11-01"
              ? "CGFMU_PRE_NOV2026"
              : "CGFMU_POST_NOV2026"
            : "CGTMSE_WOMEN_90",
        ],
      });
      BC.setState({ latest_policy: policy });
      renderPolicyCards(policy);
    } catch (err) {
      const eligList = document.getElementById("eligible-schemes-list");
      BC.api.renderErrorBanner(eligList, err, syncPolicyAndUli);
    }

    try {
      const uli = await BC.api.checkMockUliDic({
        case_id: BC.state.case_id,
        district: BC.state.district,
        missing_udyam: BC.state.missing_udyam_toggle,
      });
      BC.setState({ latest_uli_dic: uli });
      renderUdyamDicCard(uli);
    } catch (err) {
      const card = document.getElementById("udyam-dic-card");
      if (BC.state.missing_udyam_toggle && card) {
        BC.api.renderErrorBanner(card, err, syncPolicyAndUli);
      }
    }

    if (BC.state.consent_status === "ACTIVE" && BC.tab2) {
      await BC.tab2.syncBranchDossier();
    } else if (BC.tab2) {
      BC.tab2.renderAuditDrawer();
    }
  }

  async function loadRekhaCounterfactuals() {
    if (BC.state.persona_id !== "REKHA" || BC.state.consent_status === "REVOKED") {
      return;
    }
    try {
      const cf = await BC.api.getCounterfactuals(BC.state.case_id, "REKHA");
      BC.setState({ latest_counterfactuals: cf });
      renderCounterfactualLadder(cf);
    } catch (err) {
      const out = document.getElementById("rekha-nudge-output");
      BC.api.renderErrorBanner(out, err, loadRekhaCounterfactuals);
    }
  }

  function renderSuperflowProgress(sfResp) {
    const progressBox = document.getElementById("superflow-node-progress");
    const s8Box = document.getElementById("superflow-s8-status");
    const esc = BC.escapeHtml;
    const nodes = (sfResp && Array.isArray(sfResp.node_progress)
      ? sfResp.node_progress
      : BC.state.superflow_node_progress) || [];
    const halted = Boolean((sfResp && sfResp.halted) || BC.state.superflow_halted);
    const statusText = (sfResp && (sfResp.next_state || sfResp.status)) || BC.state.superflow_status || "IDLE";
    const execId = (sfResp && sfResp.execution_id) || BC.state.superflow_execution_id || "—";
    const modeText = (sfResp && sfResp.mode) || BC.state.superflow_mode || "STANDBY";

    if (progressBox) {
      const badgeCls = halted
        ? "badge-danger"
        : statusText === "success" || statusText === "S9"
          ? "badge-primary"
          : statusText === "waiting_for_approval" || statusText === "GATE_S1_CONSENT" || statusText === "GATE_S8_KFS_OTP"
            ? "badge-warning"
            : "badge-neutral";
      const pillsHtml = nodes.length
        ? nodes
            .map(function (n) {
              const cls =
                n.status === "S_HALT" || n.status === "failed" || n.status === "halted"
                  ? "badge-danger"
                  : n.status === "waiting_for_approval"
                    ? "badge-warning"
                    : n.status === "completed"
                      ? "badge-primary"
                      : "badge-neutral";
              return `<span class="badge ${cls} mono" style="margin:2px 4px 2px 0;">${esc(n.node_name)}: ${esc(n.status)}</span>`;
            })
            .join("")
        : `<span class="card-subtitle">Awaiting SuperFlow trigger...</span>`;

      progressBox.innerHTML =
        `<div class="row-between">` +
        `<strong>Lyzr SuperFlow Live Node Progress (<span class="mono">${esc(modeText)}</span> · <span class="mono">${esc(execId)}</span>)</strong>` +
        `<span id="superflow-status-badge" class="badge ${badgeCls} mono">${esc(statusText)}</span>` +
        `</div>` +
        `<div style="margin-top:6px;">${pillsHtml}</div>` +
        (sfResp && sfResp.message
          ? `<div class="card-subtitle" style="margin-top:6px;">${esc(sfResp.message)}</div>`
          : "");
    }

    if (s8Box) {
      if (halted) {
        s8Box.className = "callout callout-danger";
        s8Box.innerHTML = `<strong>S_HALT (Fail-Closed):</strong> ${(sfResp && sfResp.message) ? esc(sfResp.message) : "Workflow halted upon gate rejection."}`;
      } else if (statusText === "S9" || statusText === "success") {
        s8Box.className = "callout callout-primary";
        s8Box.innerHTML = `<strong>Gate S8 Approved (${esc(modeText)}):</strong> Execution <span class="mono">${esc(execId)}</span> reached <span class="mono">S9</span>.`;
      } else if (BC.state.superflow_execution_id) {
        s8Box.className = "card-subtle";
        s8Box.innerHTML = `Gate S8 SuperFlow Status (<span class="mono">${esc(modeText)}</span> · <span class="mono">${esc(execId)}</span>): <span class="mono">${esc(statusText)}</span>.`;
      } else {
        s8Box.className = "card-subtle";
        s8Box.textContent = "Gate S8 SuperFlow Approval: Awaiting borrower KFS OTP confirmation.";
      }
    }
  }

  async function pollAndApproveGateS1(execId, caseId, ownerId, attempt) {
    if (BC.state.superflow_halted || BC.state.consent_status === "REVOKED" || BC.state.case_id !== caseId) {
      return;
    }
    try {
      const traceResp = await BC.api.getSuperflowTrace(execId, caseId);
      BC.setState({
        superflow_status: traceResp.status,
        superflow_approval_id: traceResp.pending_approval_id || BC.state.superflow_approval_id,
        superflow_node_progress: traceResp.node_progress || [],
        superflow_trace: traceResp.trace || null,
      });
      renderSuperflowProgress(traceResp);
      if (traceResp.pending_approval_id && traceResp.pending_gate_id === "GATE_S1_CONSENT") {
        const apvResp = await BC.api.approveSuperflow({
          execution_id: execId,
          approval_id: traceResp.pending_approval_id,
          case_id: caseId,
          owner_id: ownerId,
          gate_id: "GATE_S1_CONSENT",
          approved: true,
        });
        BC.setState({
          superflow_status: apvResp.next_state || apvResp.status,
          superflow_approval_id: apvResp.pending_approval_id || null,
          superflow_node_progress: apvResp.node_progress || [],
        });
        renderSuperflowProgress(apvResp);
        if (BC.tab2 && typeof BC.tab2.syncSuperflowTrace === "function") {
          BC.tab2.syncSuperflowTrace();
        }
        return;
      }
      if (!traceResp.halted && traceResp.status !== "success" && attempt < 16) {
        setTimeout(function () {
          pollAndApproveGateS1(execId, caseId, ownerId, attempt + 1);
        }, 2500);
      }
    } catch (_err) {
      return null;
    }
  }

  async function syncSuperflowGateS1() {
    const caseId = BC.state.case_id;
    const ownerId = BC.state.owner_id;
    try {
      const trig = await BC.api.triggerSuperflow({
        case_id: caseId,
        owner_id: ownerId,
        persona_id: BC.state.persona_id,
        district: BC.state.district,
        policy_as_of_date: BC.state.policy_as_of_date,
        voice_mode: BC.state.voice_mode,
        missing_udyam: BC.state.missing_udyam_toggle,
        selected_guarantee: BC.state.selected_guarantee,
      });
      BC.setState({
        superflow_execution_id: trig.execution_id,
        superflow_approval_id: trig.approval_id,
        superflow_mode: trig.mode,
        superflow_status: trig.status,
        superflow_halted: Boolean(trig.halted),
        superflow_node_progress: trig.node_progress || [],
      });
      renderSuperflowProgress(trig);

      if (trig.approval_id && trig.gate_id === "GATE_S1_CONSENT") {
        const apv = await BC.api.approveSuperflow({
          execution_id: trig.execution_id,
          approval_id: trig.approval_id,
          case_id: caseId,
          owner_id: ownerId,
          gate_id: "GATE_S1_CONSENT",
          approved: true,
        });
        BC.setState({
          superflow_status: apv.next_state || apv.status,
          superflow_approval_id: apv.pending_approval_id || null,
          superflow_halted: Boolean(apv.halted),
          superflow_node_progress: apv.node_progress || [],
        });
        renderSuperflowProgress(apv);
      } else if (!trig.halted && trig.mode === "LIVE_LYZR") {
        setTimeout(function () {
          pollAndApproveGateS1(trig.execution_id, caseId, ownerId, 0);
        }, 2500);
      }
      if (BC.tab2 && typeof BC.tab2.syncSuperflowTrace === "function") {
        BC.tab2.syncSuperflowTrace();
      }
    } catch (_err) {
      return null;
    }
  }

  async function syncSuperflowGateS8(otp) {
    const execId = BC.state.superflow_execution_id || `offline-${BC.state.case_id}`;
    try {
      const apv = await BC.api.approveSuperflow({
        execution_id: execId,
        approval_id: BC.state.superflow_approval_id,
        case_id: BC.state.case_id,
        owner_id: BC.state.owner_id,
        gate_id: "GATE_S8_KFS_OTP",
        approved: true,
        otp_code: otp,
      });
      BC.setState({
        superflow_execution_id: apv.execution_id,
        superflow_mode: apv.mode,
        superflow_status: apv.next_state || apv.status,
        superflow_approval_id: apv.pending_approval_id || null,
        superflow_halted: Boolean(apv.halted),
        superflow_node_progress: apv.node_progress || [],
      });
      renderSuperflowProgress(apv);
      if (BC.tab2 && typeof BC.tab2.syncSuperflowTrace === "function") {
        BC.tab2.syncSuperflowTrace();
      }
      return apv;
    } catch (_err) {
      return null;
    }
  }

  async function handleRejectSuperflowGate(gateId) {
    const revBanner = document.getElementById("revoked-403-banner");
    const receiptCard = document.getElementById("sandbox-receipt-card");
    const submitCbsBtn = document.getElementById("btn-submit-sandbox-cbs");
    let execId = BC.state.superflow_execution_id;
    let approvalId = BC.state.superflow_approval_id;

    try {
      if (!execId) {
        const trig = await BC.api.triggerSuperflow({
          case_id: BC.state.case_id,
          owner_id: BC.state.owner_id,
          persona_id: BC.state.persona_id,
          district: BC.state.district,
          policy_as_of_date: BC.state.policy_as_of_date,
          voice_mode: BC.state.voice_mode,
          missing_udyam: BC.state.missing_udyam_toggle,
          selected_guarantee: BC.state.selected_guarantee,
        });
        execId = trig.execution_id;
        approvalId = trig.approval_id;
      }

      const haltResp = await BC.api.approveSuperflow({
        execution_id: execId,
        approval_id: approvalId,
        case_id: BC.state.case_id,
        owner_id: BC.state.owner_id,
        gate_id: gateId,
        approved: false,
        rejection_reason: `Fail-closed rejection by operator/borrower at ${gateId}.`,
      });

      BC.setState({
        consent_status: "REVOKED",
        superflow_execution_id: haltResp.execution_id,
        superflow_mode: haltResp.mode,
        superflow_status: "S_HALT",
        superflow_halted: true,
        superflow_approval_id: null,
        superflow_node_progress: haltResp.node_progress || [],
        latest_rebit_aa: null,
        latest_dossier: null,
      });
      renderSuperflowProgress(haltResp);
      renderPersonaChrome();

      if (submitCbsBtn) {
        submitCbsBtn.disabled = true;
      }
      if (revBanner) {
        revBanner.classList.remove("hidden");
        revBanner.className = "callout callout-danger";
        revBanner.innerHTML =
          `<strong>S_HALT (Fail-Closed at ${BC.escapeHtml(gateId)}):</strong> ${BC.escapeHtml(haltResp.message)}`;
      }
      if (gateId === "GATE_S8_KFS_OTP" && receiptCard) {
        receiptCard.classList.remove("hidden");
        receiptCard.className = "callout callout-danger";
        receiptCard.innerHTML =
          `<strong>S_HALT — Gate S8 Rejected:</strong> ${BC.escapeHtml(haltResp.message)} CBS submission blocked fail-closed.`;
      }
      if (BC.tab2) {
        BC.tab2.renderRevokedTab2();
      }
    } catch (err) {
      BC.api.renderErrorBanner(
        gateId === "GATE_S8_KFS_OTP" ? receiptCard : revBanner,
        err
      );
    }
  }

  async function handleApproveConsent() {
    const revBanner = document.getElementById("revoked-403-banner");
    const preview = document.getElementById("rebit-summary-preview");
    if (revBanner) {
      revBanner.classList.add("hidden");
    }

    try {
      await BC.api.grantConsent({
        case_id: BC.state.case_id,
        owner_id: BC.state.owner_id,
        session_id: BC.state.session_id,
        consent_artefact_id: BC.state.consent_artefact_id,
        purpose_code: "103",
        fetch_type: "ONETIME",
        expires_at_ist: BC.futureIstIso(24),
        sahamati_flags: {
          CC016_revocable: true,
          CC017_data_life_separated: true,
          CC032_no_wrapper_consent: true,
        },
      });
      BC.setState({ consent_status: "ACTIVE" });
      renderPersonaChrome();
      updateStepper(3);

      const aaResp = await BC.api.fetchMockAA({
        case_id: BC.state.case_id,
        consent_artefact_id: BC.state.consent_artefact_id,
        persona_id: BC.state.persona_id,
        session_id: BC.state.session_id,
      });
      BC.setState({ latest_rebit_aa: aaResp });

      if (preview) {
        const acct = aaResp.Account || {};
        const summary = acct.Summary || {};
        const txCount =
          acct.Transactions && Array.isArray(acct.Transactions.Transaction)
            ? acct.Transactions.Transaction.length
            : 0;
        const esc = BC.escapeHtml;
        preview.innerHTML =
          `<div class="row-between"><strong>ReBIT DEPOSIT v1.1.3 Fetched (${esc(aaResp.sandbox_badge)})</strong>` +
          `<span class="badge badge-primary mono">ACTIVE · Purpose ${esc(aaResp.purpose_code)}</span></div>` +
          `<p class="card-subtitle" style="margin-top:6px;">Account <span class="mono">${esc(acct.maskedAccNumber)}</span> · ` +
          `12m Transactions: <span class="mono">${esc(txCount)}</span> · ` +
          `Closing Balance: <span class="mono">${esc(BC.formatInr(summary.currentBalance, 2))}</span> · ` +
          `Consent: <span class="mono">${esc(aaResp.consent_artefact_id)}</span></p>`;
      }

      const cbsOffers = await BC.api.callMockCbs({
        action: "OFFERS",
        case_id: BC.state.case_id,
        loan_amount_inr: BC.state.loan_amount_inr,
        session_id: BC.state.session_id,
      });
      BC.setState({ latest_cbs_offers: cbsOffers });
      renderMultiLenderTable(cbsOffers);

      await syncPolicyAndUli();
      if (BC.state.persona_id === "REKHA") {
        await loadRekhaCounterfactuals();
        await persistRekhaCognisMilestones();
      }
      syncSuperflowGateS1();
      updateStepper(5);
    } catch (err) {
      BC.api.renderErrorBanner(revBanner, err, handleApproveConsent);
    }
  }

  async function handleRevokePurge() {
    const revBanner = document.getElementById("revoked-403-banner");
    const modal = document.getElementById("erasure-receipt-modal");
    const preview = document.getElementById("rebit-summary-preview");

    try {
      const receipt = await BC.api.revokePurgeConsent({
        consent_artefact_id: BC.state.consent_artefact_id,
        case_id: BC.state.case_id,
        owner_id: BC.state.owner_id,
        session_id: BC.state.session_id,
      });
      BC.setState({
        consent_status: "REVOKED",
        latest_erasure_receipt: receipt,
        latest_rebit_aa: null,
        latest_dossier: null,
      });

      let probeMsg = "Fail-closed 403 CONSENT_REVOKED confirmed on /api/v1/mock/aa.";
      try {
        await BC.api.fetchMockAA({
          case_id: BC.state.case_id,
          consent_artefact_id: BC.state.consent_artefact_id,
          persona_id: BC.state.persona_id,
          session_id: BC.state.session_id,
        });
        probeMsg = "WARNING: /api/v1/mock/aa unexpectedly succeeded after revocation.";
      } catch (probeErr) {
        if (probeErr && probeErr.status === 403) {
          probeMsg = `Verified HTTP 403 ${probeErr.error_code}: ${probeErr.message}`;
        }
      }

      if (revBanner) {
        revBanner.classList.remove("hidden");
        revBanner.className = "callout callout-danger";
        revBanner.innerHTML =
          `<strong>HTTP 403 CONSENT_REVOKED (Fail-Closed Verified):</strong> ${BC.escapeHtml(probeMsg)}`;
      }

      if (preview) {
        preview.innerHTML =
          `<div class="row-between"><strong>ReBIT AA Summary Purged</strong>` +
          `<span class="badge badge-danger mono">REVOKED · PURGED</span></div>` +
          `<p class="card-subtitle" style="margin-top:6px;">Financial data wiped per RBI Digital Lending Para 12.ii / 13.i.</p>`;
      }

      if (modal) {
        const esc = BC.escapeHtml;
        modal.classList.remove("hidden");
        modal.innerHTML =
          `<div class="row-between"><strong>DPDP Erasure &amp; Revocation Receipt</strong>` +
          `<span class="badge badge-danger mono">${esc(receipt.purge_completion_status)}</span></div>` +
          `<ul style="margin:8px 0 10px 18px;font-size:12px;">` +
          `<li>Receipt ID: <span class="mono">${esc(receipt.erasure_receipt_id)}</span></li>` +
          `<li>Purged Stores: <span class="mono">${esc(receipt.purged_stores.join(", "))}</span></li>` +
          `<li>SuperFlow Cancel Status: <span class="mono">${esc(receipt.superflow_cancel_status)}</span></li>` +
          `<li>RE Non-Financial Audit Retention: <span class="mono">${esc(receipt.re_audit_log_retention_days)} days</span></li>` +
          `<li>Timestamp (IST): <span class="mono">${esc(receipt.timestamp_ist)}</span></li>` +
          `</ul>` +
          `<p style="margin:0 0 10px;font-size:12px;">${esc(receipt.scope_disclaimer)}</p>` +
          `<button id="btn-reset-fresh-session" class="btn btn-primary" type="button">Start Fresh Case Session</button>`;

        const resetBtn = document.getElementById("btn-reset-fresh-session");
        if (resetBtn) {
          resetBtn.addEventListener("click", function () {
            resetUiForFreshSession(BC.state.persona_id);
          });
        }
      }

      renderPersonaChrome();
      if (BC.tab2) {
        BC.tab2.renderRevokedTab2();
      }
    } catch (err) {
      BC.api.renderErrorBanner(revBanner, err, handleRevokePurge);
    }
  }

  async function renderDocAuditVerdict(verdict) {
    const barEl = document.getElementById("ocr-confidence-bar");
    const labelEl = document.getElementById("ocr-confidence-label");
    const badgeEl = document.getElementById("gstin-status-badge");
    const bubbleEl = document.getElementById("retake-coach-bubble");

    BC.setState({
      latest_doc_audit: verdict,
      vendor_gstin_verified: Boolean(verdict.gstin_validation && verdict.gstin_validation.is_valid),
      ocr_audit_passed: verdict.status === "PASS",
    });

    const confNum = Number(verdict.ocr_confidence || 0);
    const pct = Math.round(confNum * 100);
    if (barEl) {
      barEl.style.width = `${pct}%`;
      barEl.style.background = verdict.status === "PASS" ? "#0B5D4B" : "#B42318";
    }
    if (labelEl) {
      labelEl.textContent = `${confNum.toFixed(2)} (Threshold ≥ 0.75)`;
    }

    if (badgeEl) {
      if (verdict.status === "PASS") {
        badgeEl.className = "badge badge-primary mono";
        const gstinStr = verdict.gstin_validation && verdict.gstin_validation.gstin
          ? `GSTIN ${verdict.gstin_validation.gstin}`
          : "LEDGER VERIFIED";
        badgeEl.textContent = `PASS · ${gstinStr}`;
      } else {
        badgeEl.className = "badge badge-danger mono";
        const firstDefect =
          (verdict.gstin_validation && !verdict.gstin_validation.is_valid && verdict.gstin_validation.error_code) ||
          (Array.isArray(verdict.defect_codes) && verdict.defect_codes[0]) ||
          "AUDIT_FAIL";
        badgeEl.textContent = `FAIL · ${firstDefect}`;
      }
    }

    if (bubbleEl) {
      const esc = BC.escapeHtml;
      if (verdict.status === "PASS") {
        bubbleEl.className = "callout callout-primary";
        const gstinLabel =
          verdict.gstin_validation && verdict.gstin_validation.gstin
            ? `15-ಅಕ್ಷರಗಳ GSTIN (${esc(verdict.gstin_validation.gstin)}) ಮಾನ್ಯವಾಗಿದೆ.`
            : "ದಾಖಲೆಯ ಗುಣಮಟ್ಟ ಮತ್ತು ಬೆಳಕು ಸ್ಪಷ್ಟವಾಗಿದೆ.";
        const varianceLabel =
          verdict.upi_variance_pct !== null && verdict.upi_variance_pct !== undefined
            ? `, UPI variance ${esc(verdict.upi_variance_pct)}%`
            : "";
        bubbleEl.innerHTML =
          `<div class="kn">ದಾಖಲೆ ಪರಿಶೀಲನೆ ಯಶಸ್ವಿಯಾಗಿದೆ (PASS). OCR ${esc(pct)}%, ${gstinLabel}</div>` +
          `<div class="card-subtitle" style="margin-top:4px;">Deterministic Python PASS: OCR ${esc(pct)}%${varianceLabel}.</div>`;
        updateStepper(4);
      } else {
        bubbleEl.className = "callout callout-danger";
        bubbleEl.innerHTML =
          `<div class="kn">${esc(verdict.kannada_retake_instruction || "")}</div>` +
          `<div class="card-subtitle" style="margin-top:4px;">Deterministic Python FAIL (OCR ${esc(pct)}%): ${esc((verdict.defect_codes || []).join(", "))}</div>`;
        BC.voice.runTts({
          caseId: BC.state.case_id,
          voiceMode: BC.state.voice_mode,
          textKn: verdict.kannada_retake_instruction,
          clipId: "turn_02_retake_kn",
        });
      }
    }

    if (BC.state.consent_status === "ACTIVE" && BC.tab2) {
      await BC.tab2.syncBranchDossier();
    }
  }

  async function runDocAudit(payload, previewSrc) {
    const imgEl = document.getElementById("doc-preview-img");
    const bubbleEl = document.getElementById("retake-coach-bubble");

    if (imgEl && previewSrc) {
      imgEl.src = previewSrc;
    }

    try {
      const verdict = await BC.api.auditDocument(
        Object.assign({ case_id: BC.state.case_id }, payload)
      );
      await renderDocAuditVerdict(verdict);
    } catch (err) {
      BC.api.renderErrorBanner(bubbleEl, err, function () {
        runDocAudit(payload, previewSrc);
      });
    }
  }

  async function runDocAuditUpload(file, previewSrc) {
    const imgEl = document.getElementById("doc-preview-img");
    const bubbleEl = document.getElementById("retake-coach-bubble");
    const docTypeSel = document.getElementById("doc-type-select");

    if (imgEl && previewSrc) {
      imgEl.src = previewSrc;
    }

    const formData = new FormData();
    formData.append("case_id", BC.state.case_id);
    formData.append("document_type", docTypeSel ? docTypeSel.value : "naap_ledger");
    formData.append("file", file, file.name || "uploaded_document.png");

    try {
      const verdict = await BC.api.auditDocumentUpload(formData);
      await renderDocAuditVerdict(verdict);
    } catch (err) {
      BC.api.renderErrorBanner(bubbleEl, err, function () {
        runDocAuditUpload(file, previewSrc);
      });
    }
  }

  async function handleSubmitSandboxCbs() {
    const otpInput = document.getElementById("gate-s8-otp-input");
    const receiptCard = document.getElementById("sandbox-receipt-card");
    const otp = otpInput ? otpInput.value.trim() : "";

    if (BC.state.superflow_halted || BC.state.consent_status === "REVOKED") {
      if (receiptCard) {
        receiptCard.classList.remove("hidden");
        receiptCard.className = "callout callout-danger";
        receiptCard.innerHTML =
          "<strong>S_HALT / 403 CONSENT_REVOKED:</strong> Session halted fail-closed; sandbox CBS submission is blocked.";
      }
      return;
    }

    if (!/^\d{6}$/.test(otp)) {
      if (receiptCard) {
        receiptCard.classList.remove("hidden");
        receiptCard.className = "callout callout-danger";
        receiptCard.innerHTML =
          "<strong>Gate S8 OTP Required:</strong> Enter a valid 6-digit borrower KFS consent OTP before sandbox CBS submission.";
      }
      return;
    }

    try {
      const resp = await BC.api.callMockCbs({
        action: "SUBMIT",
        case_id: BC.state.case_id,
        loan_amount_inr: BC.state.loan_amount_inr,
        consent_artefact_id: BC.state.consent_artefact_id,
        session_id: BC.state.session_id,
        selected_lender_id: BC.state.selected_lender_id,
        gate_s8_otp_verified: true,
      });
      BC.setState({ latest_cbs_receipt: resp });
      syncSuperflowGateS8(otp);
      updateStepper(8);

      if (receiptCard) {
        const esc = BC.escapeHtml;
        receiptCard.classList.remove("hidden");
        receiptCard.className = "callout callout-primary";
        receiptCard.innerHTML =
          `<div class="row-between"><strong>Sandbox CBS Submission Receipt: <span class="mono">${esc(resp.sandbox_submission_id)}</span></strong>` +
          `<span class="badge badge-warning mono">${esc(resp.sandbox_badge)}</span></div>` +
          `<p style="margin:6px 0 0;font-size:12px;">Selected Lender: <strong>${esc(resp.selected_lender)}</strong> · ` +
          `Citation: <span class="mono">${esc(resp.regulatory_citation)}</span> · ` +
          `Timestamp: <span class="mono">${esc(resp.timestamp_ist)}</span></p>` +
          `<p style="margin:6px 0 0;font-size:12px;"><strong>${esc(resp.non_sanction_disclaimer)}</strong></p>`;
      }
    } catch (err) {
      BC.api.renderErrorBanner(receiptCard, err, handleSubmitSandboxCbs);
    }
  }

  async function persistRekhaCognisMilestones() {
    if (BC.state.persona_id !== "REKHA" || BC.state.consent_status !== "ACTIVE") {
      return null;
    }
    const milestones =
      BC.state.latest_counterfactuals &&
      Array.isArray(BC.state.latest_counterfactuals.pending_milestones) &&
      BC.state.latest_counterfactuals.pending_milestones.length > 0
        ? BC.state.latest_counterfactuals.pending_milestones
        : [
            "Clear ₹1,800 gold-loan overdue (RBI/2024-25/60 fortnightly CIC update)",
            "Right-size loan request from ₹3.0L to ₹2.4L (Core DSCR 1.65x PASS)",
            "Route +₹18,000/month tailoring collections onto UPI QR",
          ];
    try {
      const saved = await BC.api.saveCognisMilestones({
        case_id: BC.state.case_id,
        owner_id: BC.state.owner_id,
        consent_artefact_id: BC.state.consent_artefact_id,
        session_id: BC.state.session_id,
        case_stage: "S6_COACHING",
        informal_debt_detected: false,
        target_loan_inr: 240000.0,
        pending_milestones: milestones,
      });
      BC.setState({
        cognis_milestones_saved_count: saved.saved_facts.pending_milestones.length,
        latest_cognis_save: saved,
      });
      renderPersonaChrome();
      return saved;
    } catch (err) {
      const nudgeOut = document.getElementById("rekha-nudge-output");
      BC.api.renderErrorBanner(nudgeOut, err, persistRekhaCognisMilestones);
      return null;
    }
  }

  async function handleSimulate7dNudge() {
    const nudgeOut = document.getElementById("rekha-nudge-output");
    const revBanner = document.getElementById("revoked-403-banner");

    if (BC.state.consent_status === "PENDING") {
      if (nudgeOut) {
        nudgeOut.classList.remove("hidden");
        nudgeOut.className = "callout callout-warning";
        nudgeOut.innerHTML =
          "<strong>Gate S1 Consent Required:</strong> Approve Purpose Code 103 consent first so Rekha's allowlisted milestones are persisted in Cognis memory before simulating the +7 days follow-up.";
      }
      return;
    }

    try {
      const resp = await BC.api.triggerCognis7dNudge({
        case_id: BC.state.case_id,
        owner_id: BC.state.owner_id,
        session_id: BC.state.session_id,
        persona_id: "REKHA",
        simulated_days_elapsed: 7,
      });
      BC.setState({
        latest_cognis_nudge: resp,
        latest_counterfactuals: resp.counterfactual_progression,
      });
      renderCounterfactualLadder(resp.counterfactual_progression);

      if (nudgeOut) {
        const esc = BC.escapeHtml;
        const milestonesList = (resp.pending_milestones || [])
          .map(function (m) {
            return `<li>${esc(m)}</li>`;
          })
          .join("");
        nudgeOut.classList.remove("hidden");
        nudgeOut.className = "callout callout-primary";
        nudgeOut.innerHTML =
          `<div class="row-between"><strong>Cognis +${esc(resp.simulated_days_elapsed)} Days Follow-Up (${esc(resp.namespace)})</strong>` +
          `<span class="badge badge-primary mono">${esc(resp.case_stage)}</span></div>` +
          `<div class="kn-lg" style="margin-top:8px;">${esc(resp.kannada_nudge_message)}</div>` +
          `<p style="margin:6px 0 0;font-size:12px;">${esc(resp.english_nudge_summary)}</p>` +
          `<ul style="margin:8px 0 8px 18px;font-size:12px;">${milestonesList}</ul>` +
          `<div class="disclaimer-box">${esc(resp.recourse_disclaimer)}</div>`;
      }

      BC.voice.runTts({
        caseId: BC.state.case_id,
        voiceMode: BC.state.voice_mode,
        textKn: resp.kannada_nudge_message,
        clipId: "turn_04_rekha_nudge_kn",
      });
    } catch (err) {
      if (err && err.status === 403 && err.error_code === "CONSENT_REVOKED") {
        if (nudgeOut) {
          nudgeOut.innerHTML = "";
          nudgeOut.classList.add("hidden");
        }
        BC.api.renderErrorBanner(revBanner, err);
      } else {
        BC.api.renderErrorBanner(nudgeOut, err, handleSimulate7dNudge);
      }
    }
  }

  function resetUiForFreshSession(personaId) {
    BC.resetCaseSession(personaId);
    BC.setState({ cognis_milestones_saved_count: 0, latest_cognis_nudge: null });
    const revBanner = document.getElementById("revoked-403-banner");
    const modal = document.getElementById("erasure-receipt-modal");
    const receiptCard = document.getElementById("sandbox-receipt-card");
    const nudgeOut = document.getElementById("rekha-nudge-output");
    const preview = document.getElementById("rebit-summary-preview");
    const submitCbsBtn = document.getElementById("btn-submit-sandbox-cbs");

    if (revBanner) revBanner.classList.add("hidden");
    if (modal) modal.classList.add("hidden");
    if (receiptCard) receiptCard.classList.add("hidden");
    if (nudgeOut) nudgeOut.classList.add("hidden");
    if (submitCbsBtn) submitCbsBtn.disabled = false;
    renderSuperflowProgress(null);
    if (preview) {
      preview.innerHTML =
        `<div class="row-between"><strong>ReBIT DEPOSIT v1.1.3 Summary (Sandbox)</strong>` +
        `<span class="badge badge-neutral mono">ONETIME · Purpose 103</span></div>` +
        `<p class="card-subtitle" style="margin-top:6px;">Fresh session <span class="mono">${BC.escapeHtml(BC.state.case_id)}</span> ready. Approve Purpose Code 103 to fetch masked AA data.</p>`;
    }

    renderPersonaChrome();
    renderUdyamDicCard(null);
    updateStepper(1);
    syncPolicyAndUli();
    if (BC.state.persona_id === "REKHA") {
      loadRekhaCounterfactuals();
    }
  }

  async function probeBackendHealth() {
    const badge = document.getElementById("connectivity-badge");
    try {
      const h = await BC.api.getHealth();
      if (badge && h && h.sqlite_status === "ready") {
        badge.className = "badge badge-primary mono";
        badge.textContent = BC.state.connectivity_mode;
      }
    } catch (_err) {
      if (badge) {
        badge.className = "badge badge-warning mono";
        badge.textContent = "LOCAL_REPLAY";
      }
      BC.setState({ connectivity_mode: "LOCAL_REPLAY" });
    }
  }

  function wireGlobalAndTab1() {
    const tabBtns = document.querySelectorAll("[data-tab-target]");
    const tabPanels = document.querySelectorAll(".tab-panel");
    tabBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        const targetId = btn.getAttribute("data-tab-target");
        tabBtns.forEach(function (t) {
          const active = t === btn;
          t.classList.toggle("is-active", active);
          t.setAttribute("aria-selected", active ? "true" : "false");
        });
        tabPanels.forEach(function (p) {
          p.classList.toggle("is-active", p.id === targetId);
        });
        BC.setState({ active_tab: targetId === "panel-tab2" ? "TAB2" : "TAB1" });
        if (targetId === "panel-tab2" && BC.tab2) {
          if (BC.state.consent_status === "ACTIVE" && !BC.state.latest_dossier) {
            BC.tab2.syncBranchDossier();
          } else {
            BC.tab2.renderAuditDrawer();
          }
        }
      });
    });

    const personaSel = document.getElementById("persona-select");
    if (personaSel) {
      personaSel.addEventListener("change", function () {
        resetUiForFreshSession(personaSel.value);
      });
    }

    const udyamToggle = document.getElementById("missing-udyam-toggle");
    if (udyamToggle) {
      udyamToggle.addEventListener("change", function () {
        const missing = Boolean(udyamToggle.checked);
        BC.setState({
          missing_udyam_toggle: missing,
          selected_guarantee: missing
            ? BC.state.policy_as_of_date === "2026-11-01"
              ? "CGFMU_PRE_NOV2026"
              : "CGFMU_POST_NOV2026"
            : "CGTMSE_WOMEN_90",
        });
        syncPolicyAndUli();
      });
    }

    const policyDateSel = document.getElementById("policy-date-toggle");
    if (policyDateSel) {
      policyDateSel.addEventListener("change", function () {
        BC.setState({ policy_as_of_date: policyDateSel.value });
        syncPolicyAndUli();
      });
    }

    const voiceModeSel = document.getElementById("voice-mode-select");
    if (voiceModeSel) {
      voiceModeSel.addEventListener("change", function () {
        BC.setState({ voice_mode: voiceModeSel.value });
      });
    }

    const micBtn = document.getElementById("btn-mic-toggle");
    if (micBtn) {
      micBtn.addEventListener("click", async function () {
        updateStepper(1);
        try {
          const intakeClipId =
            BC.state.persona_id === "REKHA"
              ? "turn_04_rekha_nudge_kn"
              : "turn_01_intake_kn";
          const res = await BC.voice.runAsr({
            caseId: BC.state.case_id,
            voiceMode: BC.state.voice_mode,
            clipId: intakeClipId,
            onStatus: function (note) {
              appendTranscript("ಧ್ವನಿ ಮೋಡ್ ಬದಲಾವಣೆ", note, "VOICE_FAILOVER");
            },
          });
          appendTranscript(
            res.transcript_kn || "ಕನ್ನಡ ಧ್ವನಿ ದಾಖಲಾಗಿದೆ.",
            res.english_translation || "Kannada voice turn captured.",
            res.mode_used
          );
          updateStepper(2);
        } catch (err) {
          appendTranscript(
            "ಧ್ವನಿ ಸೇವೆ ಲಭ್ಯವಿಲ್ಲ — ದಯವಿಟ್ಟು ಮರುಪ್ರಯತ್ನಿಸಿ.",
            err.message || "Voice request failed.",
            "ERROR"
          );
        }
      });
    }

    const approveBtn = document.getElementById("btn-approve-consent-103");
    if (approveBtn) {
      approveBtn.addEventListener("click", handleApproveConsent);
    }

    const rejectS1Btn = document.getElementById("btn-reject-consent-s1");
    if (rejectS1Btn) {
      rejectS1Btn.addEventListener("click", function () {
        handleRejectSuperflowGate("GATE_S1_CONSENT");
      });
    }

    const revokeBtn = document.getElementById("btn-revoke-purge");
    if (revokeBtn) {
      revokeBtn.addEventListener("click", handleRevokePurge);
    }

    const croppedBtn = document.getElementById("btn-load-cropped-fixture");
    if (croppedBtn) {
      croppedBtn.addEventListener("click", function () {
        runDocAudit(
          { fixture_id: "CROPPED_LEDGER_14_DIGIT_GSTIN" },
          croppedBtn.getAttribute("data-fixture")
        );
      });
    }

    const cleanBtn = document.getElementById("btn-load-clean-fixture");
    if (cleanBtn) {
      cleanBtn.addEventListener("click", function () {
        runDocAudit(
          { fixture_id: "CLEAN_RETAKE_SAVITHA" },
          cleanBtn.getAttribute("data-fixture")
        );
      });
    }

    const uploadInput = document.getElementById("doc-upload-input");
    if (uploadInput) {
      uploadInput.addEventListener("change", function () {
        const file = uploadInput.files && uploadInput.files[0];
        if (!file) {
          return;
        }
        const previewUrl = URL.createObjectURL(file);
        runDocAuditUpload(file, previewUrl);
      });
    }

    const playKfsBtn = document.getElementById("btn-play-kfs-audio");
    const kfsAudioEl = document.getElementById("kfs-audio-player");
    if (playKfsBtn) {
      playKfsBtn.addEventListener("click", async function () {
        try {
          await BC.voice.runTts({
            caseId: BC.state.case_id,
            voiceMode: BC.state.voice_mode,
            clipId: "turn_03_kfs_readout_kn",
            audioEl: kfsAudioEl,
          });
        } catch (err) {
          const receiptCard = document.getElementById("sandbox-receipt-card");
          BC.api.renderErrorBanner(receiptCard, err);
        }
      });
    }

    const submitCbsBtn = document.getElementById("btn-submit-sandbox-cbs");
    if (submitCbsBtn) {
      submitCbsBtn.addEventListener("click", handleSubmitSandboxCbs);
    }

    const rejectS8Btn = document.getElementById("btn-reject-gate-s8");
    if (rejectS8Btn) {
      rejectS8Btn.addEventListener("click", function () {
        handleRejectSuperflowGate("GATE_S8_KFS_OTP");
      });
    }

    const nudgeBtn = document.getElementById("btn-simulate-7d-nudge");
    if (nudgeBtn) {
      nudgeBtn.addEventListener("click", handleSimulate7dNudge);
    }

    if (BC.tab2) {
      BC.tab2.wire();
    }

    renderPersonaChrome();
    renderUdyamDicCard(null);
    probeBackendHealth();
    syncPolicyAndUli();
  }

  document.addEventListener("DOMContentLoaded", wireGlobalAndTab1);

  BC.tab1 = {
    resetUiForFreshSession: resetUiForFreshSession,
    syncPolicyAndUli: syncPolicyAndUli,
    handleApproveConsent: handleApproveConsent,
    handleRevokePurge: handleRevokePurge,
    handleRejectSuperflowGate: handleRejectSuperflowGate,
    syncSuperflowGateS1: syncSuperflowGateS1,
    syncSuperflowGateS8: syncSuperflowGateS8,
    runDocAudit: runDocAudit,
  };
})(window);
