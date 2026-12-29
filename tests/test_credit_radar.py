"""Unit tests for Structural Credit Default & Merton Distance-to-Default Radar."""

from __future__ import annotations

import math
import tempfile
import unittest
from pathlib import Path

from credit_radar import (
    altman_z_score,
    build_sample_corporates,
    load_corporates_csv,
    norm_cdf,
    render_credit_report_html,
    screen_corporates,
    solve_merton_kmv,
    vasicek_portfolio_capital,
)


class TestCreditDefaultMertonRadar(unittest.TestCase):
    def test_merton_solver_recovers_known_asset_value_and_volatility(self) -> None:
        # Ground-truth firm: V_A = 150, sigma_A = 0.25, D = 80, r = 0.04, T = 1.0
        va_true, sig_true, d_face, r, t = 150.0, 0.25, 80.0, 0.04, 1.0
        d1 = (math.log(va_true / d_face) + (r + 0.5 * sig_true * sig_true) * t) / (sig_true * math.sqrt(t))
        d2 = d1 - sig_true * math.sqrt(t)
        eq_true = va_true * norm_cdf(d1) - d_face * math.exp(-r * t) * norm_cdf(d2)
        sig_e_true = (va_true / eq_true) * norm_cdf(d1) * sig_true

        solved = solve_merton_kmv(eq_true, sig_e_true, d_face, rate=r, horizon_years=t)
        self.assertAlmostEqual(solved.asset_value, va_true, places=2)
        self.assertAlmostEqual(solved.asset_vol, sig_true, places=3)
        self.assertAlmostEqual(solved.distance_to_default, d2, places=2)

    def test_higher_leverage_and_vol_increase_pd_and_spread(self) -> None:
        safe = solve_merton_kmv(equity_value=200.0, equity_vol=0.20, debt_face=40.0)
        risky = solve_merton_kmv(equity_value=20.0, equity_vol=0.65, debt_face=80.0)
        self.assertGreater(safe.distance_to_default, risky.distance_to_default)
        self.assertLess(safe.pd_1y_pct, risky.pd_1y_pct)
        self.assertLess(safe.implied_spread_bps, risky.implied_spread_bps)

    def test_altman_z_score_classifies_safe_and_distress(self) -> None:
        safe = altman_z_score(60, 150, 80, 500, 120, 220, 350)
        distress = altman_z_score(-10, -25, 1, 5, 90, 30, 80)
        self.assertEqual(safe.zone, "SAFE")
        self.assertEqual(distress.zone, "DISTRESS")

    def test_vasicek_credit_var_exceeds_expected_loss(self) -> None:
        cap = vasicek_portfolio_capital([(10.0, 0.01, 0.45), (10.0, 0.05, 0.50)])
        self.assertEqual(cap.total_ead, 20.0)
        self.assertGreater(cap.credit_var_999, cap.expected_loss)
        self.assertGreater(cap.unexpected_loss_capital, 0.0)

    def test_csv_loader_and_screening_pipeline(self) -> None:
        csv_text = (
            "ticker,sector,equity_value,equity_vol,debt_face,working_capital,retained_earnings,"
            "ebit,total_liabilities,sales,total_assets,ead_million,lgd\n"
            "AAA,Tech,500,0.20,30,40,120,60,80,150,220,10,0.40\n"
            "HYB,Retail,4,0.75,15,-2,-8,0.3,20,10,16,5,0.55\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "issuers.csv"
            p.write_text(csv_text, encoding="utf-8")
            profiles = load_corporates_csv(p)
            rep = screen_corporates(profiles)
            self.assertEqual(len(rep.rows), 2)
            # Sorted riskiest first
            self.assertEqual(rep.rows[0].profile.ticker, "HYB")

    def test_warm_svg_report_generation(self) -> None:
        rep = screen_corporates(build_sample_corporates())
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "credit.html"
            html = render_credit_report_html(rep, out)
            self.assertTrue(out.exists())
            self.assertIn("<svg", html)
            self.assertIn("MSFT", html)

    def test_vasicek_capital_decomposition_and_norm_cdf_symmetry(self) -> None:
        cap = vasicek_portfolio_capital([(25.0, 0.02, 0.45), (15.0, 0.04, 0.50)])
        self.assertAlmostEqual(cap.credit_var_999, cap.expected_loss + cap.unexpected_loss_capital, places=6)
        for z in (0.0, 0.75, 1.96, 2.58):
            self.assertAlmostEqual(norm_cdf(z) + norm_cdf(-z), 1.0, places=8)


if __name__ == "__main__":
    unittest.main()
