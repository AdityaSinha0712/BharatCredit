(function (global) {
  "use strict";

  const BC = (global.BharatCredit = global.BharatCredit || {});

  let bcriChartInstance = null;
  let fairnessChartInstance = null;
  let pnlDebounceTimer = null;

  function statusBadgeClass(status) {
    if (status === "Verified-Mock" || status === "OCR-Checked") {
      return "badge-primary";
    }
    if (status === "DIC-Routed" || status === "Pending") {
      return "badge-warning";
    }
    return "badge-neutral";
  }

  function renderBcriChart(breakdown) {
    const canvas = document.getElementById("bcri-attribution-chart");
    if (!canvas || typeof global.Chart !== "function") {
      return;
    }
    if (bcriChartInstance) {
      bcriChartInstance.destroy();
      bcriChartInstance = null;
    }
    const items = Array.isArray(breakdown) ? breakdown : [];
    const labels = items.map(function (row) {
      return `${row.feature_key.toUpperCase()} ${row.description}`;
    });
    const deltas = items.map(function (row) {
      return Number(row.delta_vs_median);
    });
    const colors = deltas.map(function (val) {
      return val >= 0 ? "#0B5D4B" : "#B42318";
    });

    bcriChartInstance = new global.Chart(canvas.getContext("2d"), {
      type: "bar",
      data: {
        labels: labels,
        datasets: [
          {
            label: "Delta vs. Population Median (53.26)",
            data: deltas,
            backgroundColor: colors,
            borderRadius: 3,
          },
        ],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: function (ctx) {
                const v = Number(ctx.parsed.x);
                const sign = v >= 0 ? "+" : "";
                return ` ${sign}${v.toFixed(2)} pts vs. median`;
              },
            },
          },
        },
        scales: {
          x: {
            grid: { color: "#DDD9CE" },
            ticks: { font: { family: "IBM Plex Mono, monospace", size: 11 } },
          },
          y: {
            grid: { display: false },
            ticks: { font: { family: "IBM Plex Sans, sans-serif", size: 11 } },
          },
        },
      },
    });
  }

  function renderFairnessAuditChart(audit) {
    const canvas = document.getElementById("fairness-audit-chart");
    if (!canvas || typeof global.Chart !== "function" || !audit || !audit.groups) {
      return;
    }
    if (fairnessChartInstance) {
      fairnessChartInstance.destroy();
      fairnessChartInstance = null;
    }
    const ru = audit.groups.rural_vs_urban;
    const wm = audit.groups.women_vs_men;
    const threshold = Number(audit.guardrail_dir_threshold || 0.8);

    fairnessChartInstance = new global.Chart(canvas.getContext("2d"), {
      type: "bar",
      data: {
        labels: [ru.label, wm.label],
        datasets: [
          {
            label: "Baseline Distorted Legacy DIR (< 0.80)",
            data: [Number(ru.baseline_dir), Number(wm.baseline_dir)],
            backgroundColor: "#B42318",
            borderRadius: 3,
          },
          {
            label: "Normalized Demographic-Blind BCRI DIR (≥ 0.80)",
            data: [Number(ru.bcri_dir), Number(wm.bcri_dir)],
            backgroundColor: "#0B5D4B",
            borderRadius: 3,
          },
          {
            label: "0.80 DIR Guardrail",
            data: [threshold, threshold],
            backgroundColor: "#9A4D06",
            borderRadius: 3,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: true, position: "bottom" },
          tooltip: {
            callbacks: {
              label: function (ctx) {
                return ` ${ctx.dataset.label}: ${Number(ctx.parsed.y).toFixed(4)}`;
              },
            },
          },
        },
        scales: {
          y: {
            min: 0,
            max: 1.25,
            grid: { color: "#DDD9CE" },
            ticks: { font: { family: "IBM Plex Mono, monospace", size: 11 } },
          },
          x: {
            grid: { display: false },
            ticks: { font: { family: "IBM Plex Sans, sans-serif", size: 12 } },
          },
        },
      },
    });

    const fairnessCard = document.getElementById("module-tab2-fairness");
    if (fairnessCard) {
      const box = fairnessCard.querySelector(".disclaimer-box");
      if (box && audit.disclaimer) {
        box.textContent = audit.disclaimer;
      }
    }
  }

  async function syncFairnessAudit() {
    try {
      const audit = await BC.api.getFairnessAudit();
      BC.setState({ latest_fairness_audit: audit });
      renderFairnessAuditChart(audit);
      return audit;
    } catch (err) {
      const fairnessCard = document.getElementById("module-tab2-fairness");
      if (fairnessCard) {
        const box = fairnessCard.querySelector(".disclaimer-box");
        if (box) {
          box.textContent = `Fairness audit artifact unavailable: ${err.message || err}`;
        }
      }
      return null;
    }
  }

  function resolveActiveGuaranteeChoice() {
    if (BC.state.selected_guarantee === "CGTMSE_WOMEN_90") {
      return "CGTMSE_WOMEN_90";
    }
    return BC.state.policy_as_of_date === "2026-11-01"
      ? "CGFMU_PRE_NOV2026"
      : "CGFMU_POST_NOV2026";
  }

  function renderBranchPnl(pnl) {
    if (!pnl) {
      return;
    }
    const cap = pnl.officer_capacity;
    const y1 = pnl.single_cohort_year1;
    const lc = pnl.single_cohort_lifecycle_36m;
    const ss = pnl.steady_state_reference;
    const funnel = pnl.funnel;

    const hoursEl = document.getElementById("pnl-hours-freed");
    if (hoursEl) {
      hoursEl.textContent = `${Number(cap.hours_freed_per_year).toLocaleString("en-IN", {
        minimumFractionDigits: 1,
        maximumFractionDigits: 1,
      })} hrs/yr`;
    }

    const capEl = document.getElementById("pnl-capacity-value");
    if (capEl) {
      capEl.textContent = `₹${Number(cap.net_officer_capacity_freed_lakhs).toFixed(2)}L/yr`;
    }

    const singleEl = document.getElementById("pnl-single-cohort-value");
    if (singleEl) {
      singleEl.textContent = `₹${Number(y1.total_branch_value_lakhs).toFixed(2)}L–₹${Number(
        lc.total_branch_value_lakhs
      ).toFixed(2)}L`;
    }

    const badgeEl = document.getElementById("roi-calibration-badge");
    if (badgeEl && pnl.roi_calibration_badge) {
      badgeEl.textContent = pnl.roi_calibration_badge;
      badgeEl.className = pnl.field_calibrated ? "badge badge-primary" : "badge badge-warning";
    }

    const cardBadgeEl = document.getElementById("pnl-card-calibration-badge");
    if (cardBadgeEl && pnl.roi_calibration_badge) {
      cardBadgeEl.textContent = pnl.roi_calibration_badge;
      cardBadgeEl.className = pnl.field_calibrated ? "badge badge-primary mono" : "badge badge-warning mono";
    }

    const pnlCard = document.getElementById("module-tab2-pnl");
    if (pnlCard) {
      const summaryEl = pnlCard.querySelector("details.verbatim-snippet summary");
      const quoteEl = pnlCard.querySelector("details.verbatim-snippet blockquote");
      if (summaryEl) {
        summaryEl.textContent =
          `Steady-State Maturity Reference (Secondary Footnote — ₹${Number(ss.avg_balance_crores).toFixed(2)} Cr Avg. Balance)`;
      }
      if (quoteEl) {
        quoteEl.textContent =
          `Funnel: ${funnel.annual_enquiries} enquiries -> ${funnel.total_disbursed_loans} disbursed ` +
          `(+${funnel.incremental_disbursed_loans} incremental; ${funnel.year2_pipeline_graduations} Yr-2 graduations separate) | ` +
          `Active (${pnl.selected_guarantee}, ${Number(pnl.npa_stress_pct).toFixed(2)}% NPA): ` +
          `Yr-1 net credit profit ₹${Number(y1.net_credit_profit_lakhs).toFixed(2)}L / 36m ₹${Number(lc.net_credit_profit_lakhs).toFixed(2)}L | ` +
          `Steady-State Ref: CGTMSE ₹${Number(ss.cgtmse_total_lakhs).toFixed(2)}L/yr | ` +
          `CGFMU Post-11 Nov ₹${Number(ss.cgfmu_post_nov2026_total_lakhs).toFixed(2)}L/yr | ` +
          `CGFMU Pre-11 Nov ₹${Number(ss.cgfmu_pre_nov2026_total_lakhs).toFixed(2)}L/yr.`;
      }
    }
  }

  async function syncBranchPnl() {
    const rateInput = document.getElementById("slider-hourly-rate");
    const enquiriesInput = document.getElementById("slider-annual-enquiries");
    const npaInput = document.getElementById("slider-npa-stress");
    const calibSelect = document.getElementById("pnl-calibration-select");
    const isFieldCalibrated = !calibSelect || calibSelect.value === "SBI_FIELD_CALIBRATED";

    const payload = {
      hourly_officer_rate_inr: rateInput ? Number(rateInput.value) : 750.0,
      annual_enquiries: enquiriesInput ? parseInt(enquiriesInput.value, 10) : 600,
      npa_stress_pct: npaInput ? Number(npaInput.value) : 4.0,
      nii_spread_pct: 5.5,
      selected_guarantee: resolveActiveGuaranteeChoice(),
      field_calibrated: isFieldCalibrated,
      legacy_clean_hours_per_file: isFieldCalibrated ? 4.0 : 11.5,
      legacy_stalled_hours_per_file: isFieldCalibrated ? 10.0 : 8.25,
    };

    try {
      const pnl = await BC.api.computeBranchPnl(payload);
      BC.setState({
        roi_calibration_badge: pnl.roi_calibration_badge,
        latest_pnl: pnl,
      });
      renderBranchPnl(pnl);
      return pnl;
    } catch (err) {
      const pnlCard = document.getElementById("module-tab2-pnl");
      const quoteEl = pnlCard ? pnlCard.querySelector("details.verbatim-snippet blockquote") : null;
      if (quoteEl) {
        quoteEl.textContent = `P&L service unavailable: ${err.message || err}`;
      }
      return null;
    }
  }

  function scheduleBranchPnlSync() {
    if (pnlDebounceTimer) {
      clearTimeout(pnlDebounceTimer);
    }
    pnlDebounceTimer = setTimeout(function () {
      pnlDebounceTimer = null;
      syncBranchPnl();
    }, 120);
  }

  function renderPnlSliderLabels() {
    const bindings = [
      {
        id: "slider-hourly-rate",
        fmt: function (v) {
          return `₹${Number(v).toLocaleString("en-IN")}/hr`;
        },
      },
      {
        id: "slider-annual-enquiries",
        fmt: function (v) {
          return `${Number(v)} / yr`;
        },
      },
      {
        id: "slider-npa-stress",
        fmt: function (v) {
          return `${Number(v).toFixed(2)}%`;
        },
      },
    ];
    bindings.forEach(function (cfg) {
      const input = document.getElementById(cfg.id);
      const display = document.querySelector(`[data-slider-display="${cfg.id}"]`);
      if (!input || !display) {
        return;
      }
      display.textContent = cfg.fmt(input.value);
      input.addEventListener("input", function () {
        display.textContent = cfg.fmt(input.value);
        scheduleBranchPnlSync();
      });
      input.addEventListener("change", function () {
        display.textContent = cfg.fmt(input.value);
        syncBranchPnl();
      });
    });
  }

  async function refreshReAuditLog() {
    try {
      const logResp = await BC.api.getConsentAuditLog(null, 25);
      BC.setState({ latest_re_audit_log: logResp });
      return logResp;
    } catch (_err) {
      return null;
    }
  }

  async function syncSuperflowTrace() {
    const execId = BC.state.superflow_execution_id || `offline-${BC.state.case_id}`;
    try {
      const traceResp = await BC.api.getSuperflowTrace(execId, BC.state.case_id);
      BC.setState({
        superflow_trace: traceResp.trace || null,
        superflow_mode: traceResp.mode || BC.state.superflow_mode,
        superflow_status: BC.state.superflow_halted
          ? "S_HALT"
          : traceResp.status || BC.state.superflow_status,
        superflow_node_progress:
          BC.state.superflow_node_progress && BC.state.superflow_node_progress.length > 0
            ? BC.state.superflow_node_progress
            : traceResp.node_progress || [],
      });
      renderAuditDrawer();
      return traceResp;
    } catch (_err) {
      return null;
    }
  }

  function renderAuditDrawer() {
    const logsEl = document.getElementById("audit-verbatim-logs");
    const rebitEl = document.getElementById("audit-rebit-json");
    const matrixEl = document.getElementById("audit-compliance-matrix");
    const metaEl = document.getElementById("audit-trace-meta");

    const policy = BC.state.latest_policy;
    if (logsEl) {
      if (BC.state.consent_status === "REVOKED") {
        logsEl.textContent = "HTTP 403 CONSENT_REVOKED — Policy trace cleared for revoked session.";
      } else if (policy && Array.isArray(policy.verified_citations) && policy.verified_citations.length > 0) {
        const formatted = policy.verified_citations.map(function (c) {
          return {
            circular_id: c.circular_id,
            clause_ref: c.clause_ref,
            source_file: c.source_file,
            verbatim_match: c.verbatim_match ? "PASS" : "FAIL",
            verbatim_excerpt: c.verbatim_excerpt,
          };
        });
        logsEl.textContent = JSON.stringify(formatted, null, 2);
      } else {
        logsEl.textContent = "Awaiting Tool B policy verification output...";
      }
    }

    if (rebitEl) {
      if (BC.state.consent_status === "REVOKED") {
        rebitEl.textContent =
          "PURGED — 403 CONSENT_REVOKED: Raw ReBIT DEPOSIT v1.1.3 payload deleted from rebit_raw store per RBI Digital Lending Para 12.ii / 13.i.";
      } else if (BC.state.latest_rebit_aa) {
        const acct = BC.state.latest_rebit_aa.Account || {};
        const txns =
          acct.Transactions && Array.isArray(acct.Transactions.Transaction)
            ? acct.Transactions.Transaction.slice(0, 3)
            : [];
        rebitEl.textContent = JSON.stringify(
          {
            sandbox_badge: BC.state.latest_rebit_aa.sandbox_badge || "SANDBOX / SIMULATED",
            provenance_badge: BC.state.latest_rebit_aa.provenance_badge || "ILLUSTRATIVE (SYNTHETIC)",
            purpose_code: BC.state.latest_rebit_aa.purpose_code,
            fi_type: BC.state.latest_rebit_aa.fi_type,
            schema_version: BC.state.latest_rebit_aa.schema_version,
            maskedAccNumber: acct.maskedAccNumber,
            summary: acct.Summary,
            sample_transactions_first_3: txns,
          },
          null,
          2
        );
      } else {
        rebitEl.textContent = "Awaiting Purpose Code 103 ReBIT AA fetch (SANDBOX / SIMULATED)...";
      }
    }

    if (matrixEl) {
      const liveLog = BC.state.latest_re_audit_log;
      matrixEl.textContent = JSON.stringify(
        {
          compliance_matrix: {
            sahamati_v2_2_0: "Purpose Code 103 ONETIME (CC016 revocable, CC017 data life separated, CC032 no wrapper consent)",
            rbi_digital_lending_2025: "RBI/2025-26/36 Para 6, 8, 9, 9.iv, 10, 12, 13",
            rbi_mse_zero_collateral: "RBI/2025-26/206 (<= Rs 20 Lakh, w.e.f. 01 Apr 2026)",
            dpdp_rules_2025: "Rule 3 itemized notice, Rule 6(1)(e) & Rule 8(3) 365-day RE non-financial audit log vs. immediate LSP financial purge",
          },
          re_compliance_audit_log_live: liveLog
            ? {
                retention_days: liveLog.retention_days,
                total_events: liveLog.total_events,
                dpdp_reconciliation_note: liveLog.dpdp_reconciliation_note,
                events: liveLog.events,
              }
            : "Open drawer or approve/revoke consent to load live SQLite non-financial RE audit log (SHA-256 case_id_hash only).",
        },
        null,
        2
      );
    }

    if (metaEl) {
      metaEl.textContent = JSON.stringify(
        {
          superflow_dag: {
            flow_name: "BharatCredit_Underwriting_SuperFlow",
            version: "1.3.0",
            approval_gates: ["GATE_S1_CONSENT", "GATE_S8_KFS_OTP"],
            cognis_namespace: "bharatcredit_case_financials",
            zero_llm_math_enforced: true,
          },
          runtime_session: {
            case_id: BC.state.case_id,
            session_id: BC.state.session_id,
            consent_artefact_id: BC.state.consent_artefact_id,
            consent_status: BC.state.consent_status,
            policy_as_of_date: BC.state.policy_as_of_date,
            selected_guarantee: BC.state.selected_guarantee,
            connectivity_mode: BC.state.connectivity_mode,
            erasure_receipt_id: BC.state.latest_erasure_receipt
              ? BC.state.latest_erasure_receipt.erasure_receipt_id
              : null,
          },
          superflow_live_execution: {
            execution_id: BC.state.superflow_execution_id,
            mode: BC.state.superflow_mode,
            status: BC.state.superflow_status,
            halted: Boolean(BC.state.superflow_halted),
            pending_approval_id: BC.state.superflow_approval_id,
            node_progress: BC.state.superflow_node_progress || [],
          },
        },
        null,
        2
      );
    }
  }

  function renderRevokedTab2() {
    const dscrBadge = document.getElementById("tab2-dscr-badge");
    const bcriScore = document.getElementById("tab2-bcri-score");
    const bcriTier = document.getElementById("tab2-bcri-tier");
    const diffBanner = document.getElementById("policy-date-diff-banner");
    const kfsBtn = document.getElementById("btn-download-kfs-pdf");
    const cmaBtn = document.getElementById("btn-download-cma-xlsx");

    if (dscrBadge) {
      dscrBadge.className = "badge badge-danger mono";
      dscrBadge.textContent = BC.state.superflow_halted
        ? "S_HALT · 403 BLOCKED"
        : "403 CONSENT_REVOKED";
    }
    if (bcriScore) {
      bcriScore.className = "badge badge-danger mono";
      bcriScore.textContent = "PURGED";
    }
    if (bcriTier) {
      bcriTier.className = "badge badge-danger mono";
      bcriTier.textContent = "BLOCKED";
    }
    if (diffBanner) {
      diffBanner.className = "callout callout-danger";
      diffBanner.innerHTML =
        "<strong>HTTP 403 CONSENT_REVOKED:</strong> Borrower revoked consent; financial underwriting outputs purged and downloads fail closed.";
    }
    if (kfsBtn) {
      kfsBtn.setAttribute("href", "#revoked");
      kfsBtn.classList.add("disabled");
    }
    if (cmaBtn) {
      cmaBtn.setAttribute("href", "#revoked");
      cmaBtn.classList.add("disabled");
    }
    if (bcriChartInstance) {
      bcriChartInstance.destroy();
      bcriChartInstance = null;
    }
    renderAuditDrawer();
  }

  function renderDossier(dossier) {
    if (!dossier) {
      return;
    }
    const cf = dossier.cashflow_summary;
    const bcri = dossier.bcri_summary;
    const ge = dossier.guarantee_election;
    const esc = BC.escapeHtml;
    const fmt = BC.formatInr;

    const dscrBadge = document.getElementById("tab2-dscr-badge");
    if (dscrBadge) {
      dscrBadge.className = `badge ${cf.dscr_pass ? "badge-primary" : "badge-danger"} mono`;
      dscrBadge.textContent = `Core DSCR ${Number(cf.core_dscr).toFixed(2)}x · ${cf.dscr_pass ? "PASS" : "FAIL"}`;
    }

    const breakdownEl = document.getElementById("tab2-turnover-breakdown");
    if (breakdownEl) {
      breakdownEl.innerHTML =
        `<div class="kpi-box"><div class="kpi-label">Denoised UPI (R_UPI)</div><div class="kpi-value">${esc(fmt(cf.r_upi))}</div></div>` +
        `<div class="kpi-box"><div class="kpi-label">Recognized Cash (λ=${esc(cf.lambda_trust)})</div><div class="kpi-value">${esc(fmt(cf.recognized_cash))}</div></div>` +
        `<div class="kpi-box"><div class="kpi-label">Cloth Capacity (C_phys)</div><div class="kpi-value">${esc(fmt(cf.c_phys))}</div></div>` +
        `<div class="kpi-box"><div class="kpi-label">Synthesized (R_synth)</div><div class="kpi-value">${esc(fmt(cf.r_synth))}</div></div>` +
        `<div class="kpi-box"><div class="kpi-label">Nayak 20% MPBF</div><div class="kpi-value">${esc(fmt(cf.mpbf_nayak, 2))}</div></div>` +
        `<div class="kpi-box"><div class="kpi-label">5% Borrower WC Margin</div><div class="kpi-value">${esc(fmt(cf.borrower_wc_margin, 2))}</div></div>` +
        `<div class="kpi-box"><div class="kpi-label">Post-EMI Free Surplus</div><div id="tab2-free-surplus" class="kpi-value">${esc(fmt(cf.post_emi_free_surplus_annual, 2))}/yr</div></div>`;
    }

    const omittedEl = document.getElementById("tab2-omitted-interest-callout");
    if (omittedEl) {
      omittedEl.innerHTML =
        `<strong>Informal Interest Sensitivity Callout:</strong> Omitting ${esc(fmt(cf.informal_debt_interest))}/yr ` +
        `informal hand-loan interest falsely inflates Core DSCR to <span class="mono">${Number(cf.omitted_interest_false_pass_dscr).toFixed(2)}x</span> ` +
        `(True Core DSCR: <span class="mono">${Number(cf.core_dscr).toFixed(2)}x</span>; ` +
        `Sanity double-deducted: <span class="mono">${Number(cf.double_deducted_sanity_dscr).toFixed(2)}x</span>).`;
    }

    const lockEl = document.getElementById("tab2-end-use-lock-badge");
    if (lockEl) {
      lockEl.textContent = `LOCKED: ${cf.end_use_control.disbursement_mode} (${cf.end_use_control.citation})`;
    }

    const bcriScoreEl = document.getElementById("tab2-bcri-score");
    if (bcriScoreEl) {
      bcriScoreEl.className = `badge ${bcri.tier === "TIER_1_BANK_READY" ? "badge-primary" : "badge-warning"} mono`;
      bcriScoreEl.textContent = `${Number(bcri.bcri).toFixed(2)} / 100`;
    }

    const bcriTierEl = document.getElementById("tab2-bcri-tier");
    if (bcriTierEl) {
      bcriTierEl.className = `badge ${bcri.tier === "TIER_1_BANK_READY" ? "badge-primary" : bcri.tier === "TIER_2_MANUAL_REVIEW" ? "badge-warning" : "badge-danger"} mono`;
      bcriTierEl.textContent = bcri.tier;
    }

    renderBcriChart(bcri.feature_breakdown);

    const optCgtmse = ge.options[0];
    const optCgfmu = ge.options[1];
    const radioCgtmse = document.getElementById("guarantee-radio-cgtmse");
    const radioCgfmu = document.getElementById("guarantee-radio-cgfmu");

    if (radioCgtmse && optCgtmse) {
      radioCgtmse.value = optCgtmse.guarantee_id;
      radioCgtmse.disabled = optCgtmse.eligible === false;
      radioCgtmse.checked = ge.effective_guarantee === optCgtmse.guarantee_id;
      const cardA = radioCgtmse.closest(".guarantee-card");
      if (cardA) {
        cardA.title =
          optCgtmse.eligible === false
            ? "Disabled: CGTMSE requires verified Udyam/UAC registration. Use CGFMU for zero-delay sanction."
            : "Option A: CGTMSE Revamped CGS-I (90% Women Cover)";
        const subA = cardA.querySelector(".card-subtitle");
        if (subA) {
          subA.textContent =
            `${optCgtmse.guarantee_cover_pct}% cover · ${optCgtmse.annual_fee_pct}% AGF ` +
            `(Yr-1 est. ${fmt(optCgtmse.estimated_year1_fee_inr, 2)}) · ${optCgtmse.coverage_basis} · ${optCgtmse.citation}`;
        }
      }
    }

    if (radioCgfmu && optCgfmu) {
      radioCgfmu.value = optCgfmu.guarantee_id;
      radioCgfmu.checked = ge.effective_guarantee === optCgfmu.guarantee_id;
      const cardB = radioCgfmu.closest(".guarantee-card");
      if (cardB) {
        const badgeB = cardB.querySelector(".badge");
        if (badgeB) {
          badgeB.textContent =
            ge.policy_as_of_date === "2026-11-15"
              ? `${optCgfmu.annual_fee_pct}% Fee · Dual Basis`
              : `${optCgfmu.annual_fee_pct}% Fee · Pre-Nov Legacy`;
        }
        const subB = cardB.querySelector(".card-subtitle");
        if (subB) {
          subB.textContent =
            `${optCgfmu.guarantee_cover_pct}% baseline effective cover · ${optCgfmu.annual_fee_pct}% p.a. ` +
            `(Yr-1 est. ${fmt(optCgfmu.estimated_year1_fee_inr, 2)}) · ${optCgfmu.coverage_basis} · ${optCgfmu.citation}`;
        }
      }
    }

    const diffBanner = document.getElementById("policy-date-diff-banner");
    if (diffBanner) {
      if (ge.policy_as_of_date === "2026-11-01") {
        diffBanner.className = "callout callout-warning";
        diffBanner.innerHTML =
          `<strong>Policy Date Diff (2026-11-01 Pre-Revision):</strong> Legacy CGFMU fee <span class="mono">${esc(ge.cgfmu_fee_pct)}%</span> ` +
          `(${esc(ge.cgfmu_coverage_basis)}). Switch Policy Date to <span class="mono">2026-11-15</span> to see 11 Nov 2026 0.75% fee cut &amp; dual coverage basis.`;
      } else {
        diffBanner.className = "callout callout-primary";
        diffBanner.innerHTML =
          `<strong>Policy Date Diff (2026-11-15 Post-11 Nov CGFMU Revision):</strong> Active CGFMU fee cut from ` +
          `<span class="mono">1.00%</span> to <span class="mono">${esc(ge.cgfmu_fee_pct)}%</span> with ${esc(ge.cgfmu_coverage_basis)}.`;
      }
    }

    const fallbackBanner = document.getElementById("zero-delay-fallback-banner");
    if (fallbackBanner) {
      if (ge.zero_delay_fallback_banner) {
        fallbackBanner.classList.remove("hidden");
        fallbackBanner.innerHTML = `<strong>Zero-Delay Credit Fallback Active:</strong> ${esc(ge.zero_delay_fallback_banner)}`;
      } else {
        fallbackBanner.classList.add("hidden");
      }
    }

    const kfsBtn = document.getElementById("btn-download-kfs-pdf");
    const cmaBtn = document.getElementById("btn-download-cma-xlsx");
    const base = BC.state.api_base_url || "";
    if (kfsBtn && dossier.download_urls) {
      kfsBtn.href = `${base}${dossier.download_urls.kfs_pdf_url}`;
      kfsBtn.classList.remove("disabled");
    }
    if (cmaBtn && dossier.download_urls) {
      cmaBtn.href = `${base}${dossier.download_urls.cma_xlsx_url}`;
      cmaBtn.classList.remove("disabled");
    }

    const tevEl = document.getElementById("card-tev-dpr");
    if (tevEl && dossier.tev_dpr_card) {
      const t = dossier.tev_dpr_card;
      tevEl.innerHTML =
        `<div class="row-between"><strong>Zero-Diversion TEV-DPR</strong><span class="badge badge-neutral mono">PRINTABLE CARD 1</span></div>` +
        `<p class="card-subtitle" style="margin-top:6px;">${esc(t.business_name)} (${esc(t.district)}) · ` +
        `TL ${esc(fmt(t.term_loan_inr))} + WC ${esc(fmt(t.working_capital_inr))} · ` +
        `Core DSCR ${Number(t.core_dscr).toFixed(2)}x · ${esc(t.summary)}</p>`;
    }

    const nwEl = document.getElementById("card-net-worth");
    if (nwEl && dossier.net_worth_card) {
      const n = dossier.net_worth_card;
      nwEl.innerHTML =
        `<div class="row-between"><strong>Net-Worth Statement</strong><span class="badge badge-neutral mono">PRINTABLE CARD 2</span></div>` +
        `<p class="card-subtitle" style="margin-top:6px;">Assets ${esc(fmt(n.indicative_machinery_and_assets_inr))} · ` +
        `Informal Liability ${esc(fmt(n.informal_hand_loan_principal_inr))} (${esc(fmt(n.informal_debt_interest_annual_inr))}/yr) · ` +
        `Indicative Net Worth ${esc(fmt(n.indicative_net_worth_inr))}. ${esc(n.disclosure_note)}</p>`;
    }

    const udyamEl = document.getElementById("card-udyam-dic");
    if (udyamEl && dossier.udyam_dic_card) {
      const u = dossier.udyam_dic_card;
      const officeStr = u.dic_office
        ? `${u.dic_office.office_name} (${u.dic_office.address}, ${u.dic_office.email})`
        : `${u.district} · Udyam ${u.udyam_registration_number || "Verified"}`;
      udyamEl.innerHTML =
        `<div class="row-between"><strong>Udyam / DIC Packet</strong><span class="badge ${u.udyam_status === "MISSING" ? "badge-warning" : "badge-primary"} mono">${esc(u.udyam_status)}</span></div>` +
        `<p class="card-subtitle" style="margin-top:6px;">NIC ${esc(u.nic_2008_code)} · ${esc(officeStr)}. ${esc(u.sidbi_uap_draft_summary)}</p>`;
    }

    const tbody = document.getElementById("statutory-checklist-tbody");
    if (tbody && Array.isArray(dossier.statutory_checklist)) {
      tbody.innerHTML = dossier.statutory_checklist
        .map(function (item) {
          const num = String(item.item_number).padStart(2, "0");
          return (
            `<tr>` +
            `<td class="mono">${esc(num)}</td>` +
            `<td>${esc(item.document_name)} <span class="card-subtitle">(${esc(item.category)})</span></td>` +
            `<td class="mono">${esc(item.evidence_ref)}</td>` +
            `<td><span class="badge ${statusBadgeClass(item.status)}">${esc(item.status)}</span></td>` +
            `</tr>`
          );
        })
        .join("");
    }

    renderAuditDrawer();
  }

  async function syncBranchDossier() {
    if (BC.state.consent_status === "REVOKED") {
      renderRevokedTab2();
      return null;
    }

    const activeGuarantee =
      BC.state.selected_guarantee === "CGTMSE_WOMEN_90"
        ? "CGTMSE_WOMEN_90"
        : BC.state.policy_as_of_date === "2026-11-01"
          ? "CGFMU_PRE_NOV2026"
          : "CGFMU_POST_NOV2026";

    try {
      const dossier = await BC.api.compileDossier({
        case_id: BC.state.case_id,
        persona_id: BC.state.persona_id,
        district: BC.state.district,
        missing_udyam: BC.state.missing_udyam_toggle,
        selected_guarantee: activeGuarantee,
        policy_as_of_date: BC.state.policy_as_of_date,
        vendor_gstin_verified: BC.state.vendor_gstin_verified,
        ocr_audit_passed: BC.state.ocr_audit_passed,
      });
      BC.setState({
        latest_dossier: dossier,
        selected_guarantee: dossier.guarantee_election.effective_guarantee,
      });
      renderDossier(dossier);
      return dossier;
    } catch (err) {
      if (err && err.status === 403 && err.error_code === "CONSENT_REVOKED") {
        BC.setState({ consent_status: "REVOKED" });
        renderRevokedTab2();
      } else {
        const diffBanner = document.getElementById("policy-date-diff-banner");
        BC.api.renderErrorBanner(diffBanner, err, syncBranchDossier);
      }
      return null;
    }
  }

  function wireTab2Controls() {
    const radioCgtmse = document.getElementById("guarantee-radio-cgtmse");
    const radioCgfmu = document.getElementById("guarantee-radio-cgfmu");

    function handleGuaranteeChange(evt) {
      const target = evt.target;
      if (!target || !target.checked) {
        return;
      }
      const chosen =
        target.id === "guarantee-radio-cgtmse"
          ? "CGTMSE_WOMEN_90"
          : BC.state.policy_as_of_date === "2026-11-01"
            ? "CGFMU_PRE_NOV2026"
            : "CGFMU_POST_NOV2026";
      BC.setState({ selected_guarantee: chosen });
      syncBranchDossier();
      syncBranchPnl();
    }

    if (radioCgtmse) {
      radioCgtmse.addEventListener("change", handleGuaranteeChange);
    }
    if (radioCgfmu) {
      radioCgfmu.addEventListener("change", handleGuaranteeChange);
    }

    const policyDateSel = document.getElementById("policy-date-toggle");
    if (policyDateSel) {
      policyDateSel.addEventListener("change", function () {
        scheduleBranchPnlSync();
      });
    }

    const calibSel = document.getElementById("pnl-calibration-select");
    if (calibSel) {
      calibSel.addEventListener("change", function () {
        syncBranchPnl();
      });
    }

    const drawerBtn = document.getElementById("btn-toggle-audit-drawer");
    const drawerPanel = document.getElementById("audit-drawer-panel");
    if (drawerBtn && drawerPanel) {
      drawerBtn.addEventListener("click", async function () {
        const willOpen = drawerPanel.classList.contains("hidden");
        drawerPanel.classList.toggle("hidden", !willOpen);
        drawerBtn.setAttribute("aria-expanded", willOpen ? "true" : "false");
        drawerBtn.textContent = willOpen
          ? "Close Back-Stage Audit Drawer"
          : "Open Back-Stage Audit Drawer";
        if (willOpen) {
          await Promise.all([refreshReAuditLog(), syncSuperflowTrace()]);
          renderAuditDrawer();
        }
      });
    }

    renderPnlSliderLabels();
    syncFairnessAudit();
    syncBranchPnl();
    refreshReAuditLog().then(renderAuditDrawer);
  }

  BC.tab2 = {
    wire: wireTab2Controls,
    syncBranchDossier: syncBranchDossier,
    syncBranchPnl: syncBranchPnl,
    syncFairnessAudit: syncFairnessAudit,
    refreshReAuditLog: refreshReAuditLog,
    syncSuperflowTrace: syncSuperflowTrace,
    renderDossier: renderDossier,
    renderRevokedTab2: renderRevokedTab2,
    renderAuditDrawer: renderAuditDrawer,
  };
})(window);
