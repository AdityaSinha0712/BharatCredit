"""Golden reconciliation and sensitivity tests for Tab 2 Amortizing Credit-Cost P&L."""

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from backend.main import app
from backend.routers.economics import (
    BADGE_FIELD_CALIBRATED,
    BADGE_MODELED,
    BranchPnlRequest,
    compute_branch_pnl,
)

client = TestClient(app)


def test_default_baseline_reconciles_all_prd_section_10_anchors() -> None:
    resp = client.post("/api/v1/economics/pnl", json={})
    assert resp.status_code == 200
    body = resp.json()

    assert body["roi_calibration_badge"] == BADGE_MODELED
    assert body["field_calibrated"] is False
    assert body["selected_guarantee"] == "CGTMSE_WOMEN_90"
    assert body["actual_psb_npa_reference_pct"] == 2.05

    funnel = body["funnel"]
    assert funnel["annual_enquiries"] == 600
    assert funnel["direct_sanctioned"] == 360
    assert funnel["edge_escalated"] == 48
    assert funnel["edge_approved"] == 30
    assert funnel["edge_declined"] == 18
    assert funnel["deferred_coaching"] == 120
    assert funnel["year2_pipeline_graduations"] == 60
    assert funnel["hard_ineligible"] == 42
    assert funnel["incomplete_revoked_dropoff"] == 30
    assert (
        funnel["direct_sanctioned"]
        + funnel["edge_escalated"]
        + funnel["deferred_coaching"]
        + funnel["hard_ineligible"]
        + funnel["incomplete_revoked_dropoff"]
        == 600
    )
    assert funnel["reconciled_enquiry_sum"] == 600
    assert funnel["total_disbursed_loans"] == 390
    assert funnel["legacy_disbursed_loans"] == 240
    assert funnel["incremental_disbursed_loans"] == 150

    cap = body["officer_capacity"]
    assert cap["legacy_hours_per_year"] == 5730.0
    assert cap["bharatcredit_hours_per_year"] == 745.2
    assert cap["hours_freed_per_year"] == 4984.8
    assert cap["hours_freed_pct"] == 87.0
    assert cap["legacy_cost_lakhs"] == 47.28
    assert cap["bharatcredit_internal_cost_lakhs"] == 6.82
    assert cap["re_paid_platform_and_facilitator_fees_lakhs"] == 6.60
    assert cap["net_officer_capacity_freed_lakhs"] == 33.86
    assert cap["legacy_unit_cost_inr"] == 19700.0
    assert cap["bharatcredit_unit_cost_inr"] == 3442.0
    assert cap["unit_cost_reduction_pct"] == 82.5

    y1 = body["single_cohort_year1"]
    assert y1["avg_incremental_balance_crores"] == 2.19
    assert y1["nii_lakhs"] == 12.05
    assert y1["net_credit_loss_lakhs"] == 0.88
    assert y1["guarantee_fee_lakhs"] == 0.73
    assert y1["net_credit_profit_lakhs"] == 10.44
    assert y1["total_branch_value_lakhs"] == 44.30

    lc = body["single_cohort_lifecycle_36m"]
    assert lc["avg_incremental_balance_crores"] == 2.37
    assert lc["nii_lakhs"] == 13.04
    assert lc["net_credit_loss_lakhs"] == 0.95
    assert lc["guarantee_fee_lakhs"] == 0.79
    assert lc["net_credit_profit_lakhs"] == 11.30
    assert lc["total_branch_value_lakhs"] == 45.16

    ss = body["steady_state_reference"]
    assert ss["avg_balance_crores"] == 4.50
    assert ss["cgtmse_total_lakhs"] == 55.31
    assert ss["cgfmu_post_nov2026_total_lakhs"] == 50.33

    pm = body["platform_margins"]
    assert pm["saas_fee_lakhs"] == 1.80
    assert pm["origination_fee_lakhs"] == 4.68
    assert pm["curing_fee_lakhs"] == 0.12
    assert pm["gross_billings_lakhs"] == 6.60
    assert pm["facilitator_pass_through_lakhs"] == 3.24
    assert pm["platform_net_revenue_lakhs"] == 3.36
    assert pm["variable_api_llm_cogs_inr"] == 45960.0
    assert pm["platform_gross_profit_inr"] == 290040.0
    assert pm["gross_margin_on_gross_billings_pct"] == 44.0
    assert pm["gross_margin_on_net_revenue_pct"] == 86.3


def test_field_calibrated_flag_switches_roi_badge_honestly() -> None:
    resp = client.post("/api/v1/economics/pnl", json={"field_calibrated": True})
    assert resp.status_code == 200
    body = resp.json()
    assert body["field_calibrated"] is True
    assert body["roi_calibration_badge"] == BADGE_FIELD_CALIBRATED


def test_guarantee_toggle_sensitivity_cgtmse_vs_cgfmu_post_and_pre_nov2026() -> None:
    cgtmse = compute_branch_pnl(
        BranchPnlRequest(selected_guarantee="CGTMSE_WOMEN_90")
    )
    cgfmu_post = compute_branch_pnl(
        BranchPnlRequest(selected_guarantee="CGFMU_POST_NOV2026")
    )
    cgfmu_pre = compute_branch_pnl(
        BranchPnlRequest(selected_guarantee="CGFMU_PRE_NOV2026")
    )

    assert cgfmu_post.guarantee_cover_pct == 72.75
    assert cgfmu_post.guarantee_fee_pct == 0.75
    assert cgfmu_pre.guarantee_cover_pct == 72.75
    assert cgfmu_pre.guarantee_fee_pct == 1.00

    assert (
        cgtmse.single_cohort_year1.net_credit_profit_lakhs
        > cgfmu_post.single_cohort_year1.net_credit_profit_lakhs
        > cgfmu_pre.single_cohort_year1.net_credit_profit_lakhs
    )
    assert (
        cgtmse.single_cohort_year1.total_branch_value_lakhs
        > cgfmu_post.single_cohort_year1.total_branch_value_lakhs
        > cgfmu_pre.single_cohort_year1.total_branch_value_lakhs
    )
    assert (
        cgfmu_post.single_cohort_year1.guarantee_fee_lakhs
        < cgfmu_pre.single_cohort_year1.guarantee_fee_lakhs
    )


def test_slider_sensitivity_npa_rate_and_exact_enquiry_funnel_conservation() -> None:
    low_npa = compute_branch_pnl(BranchPnlRequest(npa_stress_pct=2.05))
    mid_npa = compute_branch_pnl(BranchPnlRequest(npa_stress_pct=4.0))
    high_npa = compute_branch_pnl(BranchPnlRequest(npa_stress_pct=7.5))
    assert (
        low_npa.single_cohort_year1.net_credit_profit_lakhs
        > mid_npa.single_cohort_year1.net_credit_profit_lakhs
        > high_npa.single_cohort_year1.net_credit_profit_lakhs
    )

    low_rate = compute_branch_pnl(BranchPnlRequest(hourly_officer_rate_inr=600.0))
    high_rate = compute_branch_pnl(BranchPnlRequest(hourly_officer_rate_inr=1200.0))
    assert (
        high_rate.officer_capacity.net_officer_capacity_freed_lakhs
        > low_rate.officer_capacity.net_officer_capacity_freed_lakhs
    )

    for enquiries in (137, 400, 600, 900, 1111):
        out = compute_branch_pnl(BranchPnlRequest(annual_enquiries=enquiries))
        f = out.funnel
        total = (
            f.direct_sanctioned
            + f.edge_escalated
            + f.deferred_coaching
            + f.hard_ineligible
            + f.incomplete_revoked_dropoff
        )
        assert total == enquiries
        assert f.reconciled_enquiry_sum == enquiries


def test_branch_pnl_request_strictly_forbids_extra_fields() -> None:
    with pytest.raises(ValidationError):
        BranchPnlRequest(unexpected_knob=123)

    resp = client.post(
        "/api/v1/economics/pnl",
        json={"annual_enquiries": 600, "rogue_field": True},
    )
    assert resp.status_code == 422


def test_sbi_manager_field_calibrated_preset_reconciles_exact_values() -> None:
    resp = client.post(
        "/api/v1/economics/pnl",
        json={
            "legacy_clean_hours_per_file": 4.0,
            "legacy_stalled_hours_per_file": 10.0,
            "field_calibrated": True,
        },
    )
    assert resp.status_code == 200
    body = resp.json()

    assert body["field_calibrated"] is True
    assert body["roi_calibration_badge"] == BADGE_FIELD_CALIBRATED

    cap = body["officer_capacity"]
    assert cap["legacy_hours_per_year"] == 4560.0
    assert cap["hours_freed_per_year"] == 3814.8
    assert cap["hours_freed_pct"] == 83.7
    assert cap["net_officer_capacity_freed_lakhs"] == 24.21

    assert body["single_cohort_year1"]["total_branch_value_lakhs"] == 34.65
    assert body["single_cohort_lifecycle_36m"]["total_branch_value_lakhs"] == 35.51
    assert body["steady_state_reference"]["cgtmse_total_lakhs"] == 45.66
