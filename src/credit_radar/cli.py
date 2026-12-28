"""CLI entrypoint for Structural Credit Default Merton Radar."""

from __future__ import annotations

import argparse
from typing import Sequence

from .report import render_credit_report_html
from .screener import build_sample_corporates, load_corporates_csv, screen_corporates


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="credit-radar",
        description="Zero-dependency Merton Distance-to-Default, Altman Z-Score & Basel Vasicek Credit VaR Radar.",
    )
    parser.add_argument("--csv", default=None, help="Optional corporate balance-sheet CSV path")
    parser.add_argument("--rate", type=float, default=0.045, help="Risk-free rate (default: 0.045)")
    parser.add_argument("--horizon", type=float, default=1.0, help="Default horizon in years (default: 1.0)")
    parser.add_argument("--report", default=None, help="Output path for warm SVG HTML report")
    args = parser.parse_args(argv)

    profiles = load_corporates_csv(args.csv) if args.csv else build_sample_corporates()
    rep = screen_corporates(profiles, rate=args.rate, horizon_years=args.horizon)
    pf = rep.portfolio
    print(f"=== Structural Credit Risk Radar ({len(rep.rows)} issuers, T={args.horizon}Y) ===")
    print(
        f"Portfolio : EAD=${pf.total_ead:,.1f}M | EL=${pf.expected_loss:,.2f}M | "
        f"99.9% Credit VaR=${pf.credit_var_999:,.2f}M | UL Capital=${pf.unexpected_loss_capital:,.2f}M"
    )
    for r in rep.rows:
        print(
            f"  {r.profile.ticker:6s} | DtD={r.merton.distance_to_default:5.2f}σ | "
            f"1Y PD={r.merton.pd_1y_pct:6.3f}% | Spread={r.merton.implied_spread_bps:6.1f}bps | "
            f"Rating={r.merton.implied_rating:14s} | Altman Z={r.altman.z_score:5.2f} ({r.altman.zone})"
        )
    if args.report:
        render_credit_report_html(rep, args.report)
        print(f"Saved HTML report to {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
