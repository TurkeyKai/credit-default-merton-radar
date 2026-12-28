"""Altman Z-Score corporate distress scoring & Basel II/III Vasicek Credit VaR."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from .merton import norm_cdf, norm_inv_cdf


@dataclass(frozen=True)
class AltmanResult:
    """Altman Z-Score and distress zone classification."""

    z_score: float
    zone: str  # SAFE / GRAY / DISTRESS


@dataclass(frozen=True)
class PortfolioCreditCapital:
    """Basel II/III Vasicek Single-Factor portfolio credit loss & capital summary."""

    total_ead: float
    expected_loss: float
    credit_var_999: float
    unexpected_loss_capital: float
    avg_pd_pct: float


def altman_z_score(
    working_capital: float,
    retained_earnings: float,
    ebit: float,
    market_equity: float,
    total_liabilities: float,
    sales: float,
    total_assets: float,
) -> AltmanResult:
    """Compute classic 5-factor Altman Z-Score for public corporates."""
    if total_assets <= 0 or total_liabilities <= 0:
        raise ValueError("total_assets and total_liabilities must be positive.")
    x1 = working_capital / total_assets
    x2 = retained_earnings / total_assets
    x3 = ebit / total_assets
    x4 = market_equity / total_liabilities
    x5 = sales / total_assets
    z = 1.2 * x1 + 1.4 * x2 + 3.3 * x3 + 0.6 * x4 + 1.0 * x5
    zone = "SAFE" if z > 2.99 else ("GRAY" if z >= 1.81 else "DISTRESS")
    return AltmanResult(z_score=round(z, 3), zone=zone)


def basel_asset_correlation(pd_prob: float) -> float:
    """Basel II/III corporate asset correlation R(PD) in [0.12, 0.24]."""
    pd_clamped = max(1e-5, min(0.9999, pd_prob))
    w = (1.0 - math.exp(-50.0 * pd_clamped)) / (1.0 - math.exp(-50.0))
    return 0.12 * w + 0.24 * (1.0 - w)


def vasicek_portfolio_capital(
    exposures: Sequence[tuple[float, float, float]],
    confidence: float = 0.999,
) -> PortfolioCreditCapital:
    """Compute portfolio Expected Loss (EL) and Vasicek 99.9% Credit VaR / Unexpected Loss.

    Each item in `exposures` is (ead, pd_prob, lgd).
    """
    if not exposures:
        raise ValueError("exposures must not be empty.")
    z_alpha = norm_inv_cdf(confidence)
    total_ead = 0.0
    total_el = 0.0
    total_cvar = 0.0

    for ead, pd_prob, lgd in exposures:
        p = max(1e-5, min(0.9999, pd_prob))
        rho = basel_asset_correlation(p)
        cond_pd = norm_cdf((norm_inv_cdf(p) + math.sqrt(rho) * z_alpha) / math.sqrt(1.0 - rho))
        total_ead += ead
        total_el += ead * lgd * p
        total_cvar += ead * lgd * cond_pd

    avg_pd = sum(ead * p for ead, p, _ in exposures) / max(total_ead, 1e-9)
    return PortfolioCreditCapital(
        total_ead=round(total_ead, 2),
        expected_loss=round(total_el, 2),
        credit_var_999=round(total_cvar, 2),
        unexpected_loss_capital=round(max(0.0, total_cvar - total_el), 2),
        avg_pd_pct=round(avg_pd * 100.0, 3),
    )
