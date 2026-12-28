"""Warm editorial HTML & inline SVG report generator for Credit Default Merton Radar."""

from __future__ import annotations

from pathlib import Path

from .screener import CreditRadarReport


def render_credit_report_html(report: CreditRadarReport, output_path: str | Path | None = None) -> str:
    """Render a standalone warm editorial HTML credit risk dashboard with SVG chart."""
    rows = report.rows
    pf = report.portfolio

    # Horizontal bar SVG for Distance-to-Default (DtD)
    bar_h = 34
    svg_h = 44 + len(rows) * bar_h + 16
    svg_w = 860
    max_dtd = max(6.0, max(abs(r.merton.distance_to_default) for r in rows))
    bars = []
    for idx, r in enumerate(rows):
        y = 38 + idx * bar_h
        dtd = max(0.0, r.merton.distance_to_default)
        w = (dtd / max_dtd) * 560.0
        col = "#15803d" if dtd >= 3.0 else ("#d97706" if dtd >= 1.5 else "#b91c1c")
        bars.append(
            f'<text x="12" y="{y + 18}" font-size="12" font-weight="700" fill="#431407">{r.profile.ticker}</text>'
            f'<rect x="92" y="{y + 4}" width="{max(6.0, w):.1f}" height="20" rx="6" fill="{col}" opacity="0.88"/>'
            f'<text x="{100 + max(6.0, w):.1f}" y="{y + 18}" font-size="11" fill="#7c2d12">'
            f'DtD {r.merton.distance_to_default:.2f}σ · 1Y PD {r.merton.pd_1y_pct:.2f}% · {r.merton.implied_spread_bps:.0f} bps ({r.merton.implied_rating})</text>'
        )
    svg = (
        f'<svg viewBox="0 0 {svg_w} {svg_h}" style="width:100%;height:auto;display:block;'
        f'background:#fffdf9;border:1px solid #f0dfd0;border-radius:12px;">'
        f'<text x="12" y="22" font-size="13" font-weight="700" fill="#7c2d12">'
        f'Merton Distance-to-Default (Higher = Safer) &amp; Implied 1Y Credit Spread</text>'
        + "".join(bars)
        + "</svg>"
    )

    tr_html = "\n".join(
        f"<tr><td><b>{r.profile.ticker}</b><br><span style='font-size:11px;color:#8b6b58'>{r.profile.sector}</span></td>"
        f"<td>${r.merton.asset_value:,.1f}B</td><td>{r.merton.asset_vol * 100:.1f}%</td>"
        f"<td><b>{r.merton.distance_to_default:.2f}σ</b></td>"
        f"<td>{r.merton.pd_1y_pct:.3f}%</td>"
        f"<td>{r.merton.implied_spread_bps:,.1f} bps</td>"
        f"<td>{r.merton.implied_rating}</td>"
        f"<td>{r.altman.z_score:.2f} ({r.altman.zone})</td></tr>"
        for r in rows
    )

    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Credit Default &amp; Merton Distance-to-Default Radar</title>
<style>
body{{margin:0;padding:28px;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
background:linear-gradient(155deg,#fdfaf5 0%,#fff4e6 55%,#fae8d0 100%);color:#3d2b1f}}
.wrap{{max-width:980px;margin:0 auto}}.card{{background:#fffcf8;border:1px solid #efd8c2;border-radius:16px;
padding:20px 22px;margin-bottom:18px;box-shadow:0 8px 24px rgba(124,45,18,.06)}}
h1{{margin:0 0 6px;color:#7c2d12;font-size:26px}}.sub{{color:#785a46;font-size:14px;margin:0 0 14px}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}}
.kpi{{background:#fff7ed;border:1px solid #fed7aa;border-radius:12px;padding:12px 14px}}
.kpi .lbl{{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:#9a3412}}
.kpi .val{{font-size:21px;font-weight:700;color:#431407;margin-top:4px}}
table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{text-align:left;padding:9px 10px;border-bottom:1px solid #f2e1d0}}
th{{color:#9a3412;font-size:11px;text-transform:uppercase;letter-spacing:.05em}}
</style></head><body><div class="wrap">
<div class="card">
  <h1>Structural Credit Risk &amp; Merton Default Radar</h1>
  <p class="sub">KMV/Merton Distance-to-Default, Altman Z-Score &amp; Basel II/III Vasicek 99.9% Credit VaR · <b>credit-default-merton-radar</b></p>
  <div class="kpis">
    <div class="kpi"><div class="lbl">Portfolio EAD</div><div class="val">${pf.total_ead:,.1f}M</div></div>
    <div class="kpi"><div class="lbl">Expected Loss (EL)</div><div class="val">${pf.expected_loss:,.2f}M</div></div>
    <div class="kpi"><div class="lbl">Vasicek 99.9% Credit VaR</div><div class="val">${pf.credit_var_999:,.2f}M</div></div>
    <div class="kpi"><div class="lbl">Unexpected Loss Capital</div><div class="val">${pf.unexpected_loss_capital:,.2f}M</div></div>
    <div class="kpi"><div class="lbl">EAD-Weighted Avg 1Y PD</div><div class="val">{pf.avg_pd_pct:.3f}%</div></div>
  </div>
</div>
<div class="card">{svg}</div>
<div class="card">
  <h2 style="margin:0 0 10px;font-size:16px;color:#7c2d12">Corporate Issuer Credit Matrix (Sorted by Riskiest DtD First)</h2>
  <table><thead><tr><th>Issuer</th><th>Implied V_A</th><th>Asset σ_A</th><th>Merton DtD</th><th>1Y PD</th><th>Implied Spread</th><th>Rating</th><th>Altman Z</th></tr></thead>
  <tbody>{tr_html}</tbody></table>
</div></div></body></html>"""

    if output_path is not None:
        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(html, encoding="utf-8")
    return html
