"""Zero-dependency Merton / KMV structural credit risk & Distance-to-Default solver."""

from __future__ import annotations

import math
from dataclasses import dataclass

_INV_SQRT_2 = 1.0 / math.sqrt(2.0)
_INV_SQRT_2PI = 1.0 / math.sqrt(2.0 * math.pi)


def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x * _INV_SQRT_2))


def norm_pdf(x: float) -> float:
    return _INV_SQRT_2PI * math.exp(-0.5 * x * x)


def norm_inv_cdf(p: float) -> float:
    """Acklam-style rational approximation for standard normal inverse CDF."""
    if not (0.0 < p < 1.0):
        raise ValueError("Probability p must be strictly between 0 and 1.")
    # Bisection on norm_cdf is exact to 1e-10 and completely dependency-free
    lo, hi = -10.0, 10.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if norm_cdf(mid) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


@dataclass(frozen=True)
class MertonResult:
    """Solved structural credit metrics for a single corporate issuer."""

    asset_value: float
    asset_vol: float
    distance_to_default: float
    pd_1y_pct: float
    implied_spread_bps: float
    implied_rating: str
    iterations: int


def _rating_from_pd(pd_prob: float) -> str:
    if pd_prob < 0.0005:
        return "AAA/AA"
    if pd_prob < 0.0020:
        return "A"
    if pd_prob < 0.0075:
        return "BBB"
    if pd_prob < 0.0250:
        return "BB"
    if pd_prob < 0.0800:
        return "B"
    return "CCC/Distressed"


def solve_merton_kmv(
    equity_value: float,
    equity_vol: float,
    debt_face: float,
    rate: float = 0.045,
    horizon_years: float = 1.0,
    lgd: float = 0.45,
    tol: float = 1e-8,
    max_iter: int = 80,
) -> MertonResult:
    """Solve Merton's simultaneous equations for (V_A, sigma_A) via damped fixed-point + Newton.

    Equations:
      (1) E = V_A * N(d1) - D * exp(-rT) * N(d2)
      (2) sigma_E * E = N(d1) * V_A * sigma_A
    """
    if equity_value <= 0 or equity_vol <= 0 or debt_face <= 0 or horizon_years <= 0:
        raise ValueError("equity_value, equity_vol, debt_face, and horizon_years must be positive.")

    disc_d = debt_face * math.exp(-rate * horizon_years)
    sqrt_t = math.sqrt(horizon_years)

    # Initial KMV-style guess
    va = equity_value + disc_d
    sig_a = max(0.02, equity_vol * (equity_value / va))

    iters = 0
    for it in range(1, max_iter + 1):
        iters = it
        d1 = (math.log(va / debt_face) + (rate + 0.5 * sig_a * sig_a) * horizon_years) / (sig_a * sqrt_t)
        d2 = d1 - sig_a * sqrt_t
        nd1 = max(1e-8, norm_cdf(d1))
        nd2 = norm_cdf(d2)

        # Update V_A from (1) via exact Newton step on f(V_A) = V_A N(d1) - disc_d N(d2) - E
        # Note df/dV_A = N(d1)
        f_val = va * nd1 - disc_d * nd2 - equity_value
        va_new = max(equity_value * 1.0001, va - f_val / nd1)

        # Update sigma_A from (2): sigma_A = sigma_E * E / (V_A * N(d1))
        sig_new = max(0.005, min(3.0, equity_vol * equity_value / (va_new * nd1)))

        if abs(va_new - va) / max(va, 1.0) < tol and abs(sig_new - sig_a) < tol:
            va, sig_a = va_new, sig_new
            break
        va = 0.65 * va_new + 0.35 * va
        sig_a = 0.65 * sig_new + 0.35 * sig_a

    # Final Distance-to-Default (risk-neutral d2) and 1Y PD
    d1 = (math.log(va / debt_face) + (rate + 0.5 * sig_a * sig_a) * horizon_years) / (sig_a * sqrt_t)
    dtd = d1 - sig_a * sqrt_t
    pd_prob = norm_cdf(-dtd)

    # Implied credit spread from risky zero-coupon debt price vs risk-free
    # s = -(1/T) * ln(1 - LGD * PD)
    eff_loss = min(0.9999, max(0.0, lgd * pd_prob))
    spread_bps = 0.0 if eff_loss < 1e-12 else (-math.log(1.0 - eff_loss) / horizon_years) * 10_000.0

    return MertonResult(
        asset_value=round(va, 4),
        asset_vol=round(sig_a, 4),
        distance_to_default=round(dtd, 3),
        pd_1y_pct=round(pd_prob * 100.0, 4),
        implied_spread_bps=round(spread_bps, 1),
        implied_rating=_rating_from_pd(pd_prob),
        iterations=iters,
    )
