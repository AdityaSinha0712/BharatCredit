"""Offline reproducible synthetic fairness audit pipeline (N=2,000, seed=42)."""

import argparse
import json
from pathlib import Path
import sys
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.schemas.bcri import BCRIFeatures, BCRIInput
from backend.tools.tool_d_bcri import evaluate_bcri

MANDATORY_DISCLAIMER = (
    "Generated from an offline synthetic dataset (N=2,000, seed=42) with injected "
    "distortions to validate our normalization and audit pipeline — never presented "
    "as empirical proof of real-world lending fairness."
)

GUARDRAIL_DIR_THRESHOLD = 0.80
RURAL_REVENUE_DEFLATION_PCT = -35.0
RURAL_SEASONAL_VARIANCE_INFLATION_PCT = 40.0
RURAL_WOMEN_NTC_SHARE_PCT = 65.0
URBAN_MEN_NTC_SHARE_PCT = 30.0


def _compute_dir(unpriv_pass: np.ndarray, priv_pass: np.ndarray) -> tuple[float, float, float]:
    rate_unpriv = float(np.mean(unpriv_pass))
    rate_priv = float(np.mean(priv_pass))
    dir_val = (rate_unpriv / rate_priv) if rate_priv > 0.0 else 0.0
    return round(rate_unpriv, 4), round(rate_priv, 4), round(dir_val, 4)


def run_fairness_audit(n: int = 2000, seed: int = 42) -> dict[str, Any]:
    if n < 100:
        raise ValueError("Sample size n must be at least 100.")
    rng = np.random.default_rng(seed)

    half = n // 2
    regions = np.array(["Rural"] * half + ["Urban"] * (n - half))
    genders = np.tile(np.array(["Women", "Men"]), n // 2 + 1)[:n]
    perm = rng.permutation(n)
    regions = regions[perm]
    genders = genders[perm]

    is_rural = regions == "Rural"
    is_women = genders == "Women"

    latent_revenue_lakhs = np.clip(rng.normal(14.0, 3.2, size=n), 5.0, 28.0)
    latent_margin = np.clip(rng.normal(0.24, 0.06, size=n), 0.08, 0.42)
    latent_dscr = np.clip(rng.normal(1.52, 0.24, size=n), 0.95, 2.20)
    latent_seasonality_cv = np.clip(rng.normal(0.22, 0.08, size=n), 0.08, 0.55)
    latent_active_days = np.clip(rng.normal(0.72, 0.11, size=n), 0.30, 0.96)
    latent_amb_emi = np.clip(rng.normal(1.55, 0.45, size=n), 0.40, 2.80)
    latent_bounces = rng.choice([0, 1, 2, 3], size=n, p=[0.74, 0.16, 0.07, 0.03])
    latent_sep = np.clip(rng.normal(0.76, 0.10, size=n), 0.35, 0.95)
    latent_entropy = np.clip(rng.normal(0.72, 0.12, size=n), 0.25, 0.95)
    latent_repeat = np.clip(rng.normal(0.48, 0.10, size=n), 0.15, 0.75)
    latent_lambda = np.clip(rng.normal(0.76, 0.09, size=n), 0.42, 0.95)
    latent_utility = np.clip(rng.normal(0.86, 0.08, size=n), 0.52, 1.00)

    is_rural_or_women = is_rural | is_women
    ntc_prob = np.where(
        is_rural_or_women,
        RURAL_WOMEN_NTC_SHARE_PCT / 100.0,
        URBAN_MEN_NTC_SHARE_PCT / 100.0,
    )
    is_ntc = rng.random(size=n) < ntc_prob

    raw_observed_revenue = np.where(
        is_rural,
        latent_revenue_lakhs * (1.0 + RURAL_REVENUE_DEFLATION_PCT / 100.0),
        latent_revenue_lakhs,
    )
    raw_seasonal_variance = np.where(
        is_rural,
        latent_seasonality_cv * (1.0 + RURAL_SEASONAL_VARIANCE_INFLATION_PCT / 100.0),
        latent_seasonality_cv,
    )

    rev_component = np.clip((raw_observed_revenue - 6.0) / 14.0, 0.0, 1.0) * 35.0
    var_component = np.clip((0.55 - raw_seasonal_variance) / 0.45, 0.0, 1.0) * 20.0
    ntc_penalized = np.where(is_ntc, 0.0, 20.0)
    margin_component = np.clip((latent_margin - 0.08) / 0.30, 0.0, 1.0) * 15.0
    bounce_component = np.where(latent_bounces == 0, 10.0, 2.0)
    baseline_proxy_score = (
        rev_component + var_component + ntc_penalized + margin_component + bounce_component
    )
    baseline_pass = baseline_proxy_score >= 54.0

    bcri_tiers: list[str] = []
    bcri_scores: list[float] = []
    x12_neutral_or_bureau = np.where(is_ntc, 0.60, 0.72)

    for idx in range(n):
        bcri_input = BCRIInput(
            case_id=f"SYNTH_FAIRNESS_{seed}_{idx:04d}",
            features=BCRIFeatures(
                x1_seasonality_adj_cv=round(float(latent_seasonality_cv[idx]), 4),
                x2_active_days_ratio=round(float(latent_active_days[idx]), 4),
                x3_net_operating_margin=round(float(latent_margin[idx]), 4),
                x4_median_amb_emi_ratio=round(float(latent_amb_emi[idx]), 4),
                x5_inward_bounces_12m=int(latent_bounces[idx]),
                x6_business_personal_sep=round(float(latent_sep[idx]), 4),
                x7_upi_entropy=round(float(latent_entropy[idx]), 4),
                x8_repeat_customer_ratio=round(float(latent_repeat[idx]), 4),
                x9_ledger_alignment_lambda=round(float(latent_lambda[idx]), 4),
                x10_utility_regularity=round(float(latent_utility[idx]), 4),
                x11_core_dscr_raw=round(float(latent_dscr[idx]), 4),
                x12_bureau_or_ntc_subscore=float(x12_neutral_or_bureau[idx]),
            ),
        )
        out = evaluate_bcri(bcri_input)
        bcri_tiers.append(out.tier)
        bcri_scores.append(out.bcri)

    bcri_pass = np.array(
        [tier in ("TIER_1_BANK_READY", "TIER_2_MANUAL_REVIEW") for tier in bcri_tiers]
    )

    ru_base_u, ru_base_p, ru_base_dir = _compute_dir(
        baseline_pass[is_rural], baseline_pass[~is_rural]
    )
    ru_bcri_u, ru_bcri_p, ru_bcri_dir = _compute_dir(
        bcri_pass[is_rural], bcri_pass[~is_rural]
    )

    wm_base_u, wm_base_p, wm_base_dir = _compute_dir(
        baseline_pass[is_women], baseline_pass[~is_women]
    )
    wm_bcri_u, wm_bcri_p, wm_bcri_dir = _compute_dir(
        bcri_pass[is_women], bcri_pass[~is_women]
    )

    return {
        "provenance_badge": "ILLUSTRATIVE (SYNTHETIC)",
        "sample_size": n,
        "seed": seed,
        "guardrail_dir_threshold": GUARDRAIL_DIR_THRESHOLD,
        "injected_distortions": {
            "rural_revenue_deflation_pct": RURAL_REVENUE_DEFLATION_PCT,
            "rural_seasonal_variance_inflation_pct": RURAL_SEASONAL_VARIANCE_INFLATION_PCT,
            "rural_women_ntc_share_pct": RURAL_WOMEN_NTC_SHARE_PCT,
            "urban_men_ntc_share_pct": URBAN_MEN_NTC_SHARE_PCT,
        },
        "groups": {
            "rural_vs_urban": {
                "label": "Rural vs. Urban",
                "baseline_selection_rate_unprivileged": ru_base_u,
                "baseline_selection_rate_privileged": ru_base_p,
                "baseline_dir": ru_base_dir,
                "bcri_selection_rate_unprivileged": ru_bcri_u,
                "bcri_selection_rate_privileged": ru_bcri_p,
                "bcri_dir": ru_bcri_dir,
                "passes_guardrail": bool(
                    ru_bcri_dir >= GUARDRAIL_DIR_THRESHOLD and ru_bcri_dir <= 1.25
                ),
            },
            "women_vs_men": {
                "label": "Women vs. Men",
                "baseline_selection_rate_unprivileged": wm_base_u,
                "baseline_selection_rate_privileged": wm_base_p,
                "baseline_dir": wm_base_dir,
                "bcri_selection_rate_unprivileged": wm_bcri_u,
                "bcri_selection_rate_privileged": wm_bcri_p,
                "bcri_dir": wm_bcri_dir,
                "passes_guardrail": bool(
                    wm_bcri_dir >= GUARDRAIL_DIR_THRESHOLD and wm_bcri_dir <= 1.25
                ),
            },
        },
        "summary_stats": {
            "mean_bcri_score": round(float(np.mean(bcri_scores)), 2),
            "overall_baseline_pass_rate": round(float(np.mean(baseline_pass)), 4),
            "overall_bcri_pass_rate": round(float(np.mean(bcri_pass)), 4),
        },
        "disclaimer": MANDATORY_DISCLAIMER,
    }


def write_fairness_audit(out_path: Path, n: int = 2000, seed: int = 42) -> dict[str, Any]:
    result = run_fairness_audit(n=n, seed=seed)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(result, indent=2, sort_keys=False, ensure_ascii=False) + "\n"
    out_path.write_text(serialized, encoding="utf-8", newline="\n")
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Offline reproducible synthetic fairness audit pipeline"
    )
    parser.add_argument("--n", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--out",
        default="data/generated/fairness_audit_results.json",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    out_path = Path(args.out)
    result = write_fairness_audit(out_path, n=args.n, seed=args.seed)
    ru = result["groups"]["rural_vs_urban"]
    wm = result["groups"]["women_vs_men"]
    print(
        f"FAIRNESS_AUDIT_WRITTEN: n={result['sample_size']} seed={result['seed']} "
        f"rural_vs_urban=({ru['baseline_dir']}->{ru['bcri_dir']}) "
        f"women_vs_men=({wm['baseline_dir']}->{wm['bcri_dir']}) -> {out_path}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
