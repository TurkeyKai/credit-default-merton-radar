"""Corporate credit watchlist screener, CSV loader & realistic sample dataset."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from .merton import MertonResult, solve_merton_kmv
from .scoring import AltmanResult, PortfolioCreditCapital, altman_z_score, vasicek_portfolio_capital


@dataclass(frozen=True)
class CorporateProfile:
    """Market & balance-sheet inputs for a single issuer (values in $B)."""

    ticker: str
    sector: str
    equity_value: float
    equity_vol: float
    debt_face: float
    working_capital: float
    retained_earnings: float
    ebit: float
    total_liabilities: float
    sales: float
    total_assets: float
    ead_million: float = 10.0
    lgd: float = 0.45


@dataclass(frozen=True)
class IssuerScreeningRow:
    """Combined Merton structural & Altman fundamental assessment."""

    profile: CorporateProfile
    merton: MertonResult
    altman: AltmanResult


@dataclass
class CreditRadarReport:
    """Full corporate watchlist screening and portfolio Credit VaR report."""

    rows: list[IssuerScreeningRow]
    portfolio: PortfolioCreditCapital


def build_sample_corporates() -> list[CorporateProfile]:
    """Realistic multi-sector corporate watchlist spanning AAA/AA to CCC/Distressed ($B)."""
    return [
        CorporateProfile("MSFT", "Tech", 3100.0, 0.22, 65.0, 58.0, 173.0, 109.0, 243.0, 245.0, 512.0, 12.0, 0.40),
        CorporateProfile("MFC", "Life Insurance", 54.0, 0.24, 18.0, 12.0, 36.0, 6.2, 610.0, 52.0, 655.0, 10.0, 0.42),
        CorporateProfile("COST", "Consumer", 380.0, 0.21, 9.0, 2.5, 22.0, 9.3, 46.0, 254.0, 69.0, 10.0, 0.40),
        CorporateProfile("F", "Automotive", 42.0, 0.36, 95.0, 14.0, 31.0, 6.5, 232.0, 178.0, 276.0, 8.0, 0.45),
        CorporateProfile("AAL", "Airlines", 10.5, 0.52, 32.0, -4.5, -14.0, 2.8, 68.0, 53.0, 63.0, 6.0, 0.55),
        CorporateProfile("DIST", "High-Yield Retail", 1.8, 0.78, 8.2, -1.2, -5.5, 0.2, 11.5, 6.4, 9.8, 4.0, 0.60),
    ]


def load_corporates_csv(path: str | Path) -> list[CorporateProfile]:
    """Load corporate issuer inputs from a CSV file."""
    out: list[CorporateProfile] = []
    with Path(path).open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            out.append(
                CorporateProfile(
                    ticker=row["ticker"].strip().upper(),
                    sector=row.get("sector", "Corporate").strip(),
                    equity_value=float(row["equity_value"]),
                    equity_vol=float(row["equity_vol"]),
                    debt_face=float(row["debt_face"]),
                    working_capital=float(row["working_capital"]),
                    retained_earnings=float(row["retained_earnings"]),
                    ebit=float(row["ebit"]),
                    total_liabilities=float(row["total_liabilities"]),
                    sales=float(row["sales"]),
                    total_assets=float(row["total_assets"]),
                    ead_million=float(row.get("ead_million") or 10.0),
                    lgd=float(row.get("lgd") or 0.45),
                )
            )
    if not out:
        raise ValueError(f"No valid corporate rows found in {path}.")
    return out


def screen_corporates(
    profiles: Sequence[CorporateProfile],
    rate: float = 0.045,
    horizon_years: float = 1.0,
) -> CreditRadarReport:
    """Evaluate Merton DtD, Altman Z-Score, and Basel Vasicek Credit VaR across issuers."""
    rows: list[IssuerScreeningRow] = []
    exposures: list[tuple[float, float, float]] = []
    for p in profiles:
        m = solve_merton_kmv(
            equity_value=p.equity_value,
            equity_vol=p.equity_vol,
            debt_face=p.debt_face,
            rate=rate,
            horizon_years=horizon_years,
            lgd=p.lgd,
        )
        a = altman_z_score(
            working_capital=p.working_capital,
            retained_earnings=p.retained_earnings,
            ebit=p.ebit,
            market_equity=p.equity_value,
            total_liabilities=p.total_liabilities,
            sales=p.sales,
            total_assets=p.total_assets,
        )
        rows.append(IssuerScreeningRow(profile=p, merton=m, altman=a))
        exposures.append((p.ead_million, m.pd_1y_pct / 100.0, p.lgd))

    rows.sort(key=lambda r: r.merton.distance_to_default)
    portfolio = vasicek_portfolio_capital(exposures)
    return CreditRadarReport(rows=rows, portfolio=portfolio)
