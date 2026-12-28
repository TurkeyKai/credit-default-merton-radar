# Credit Default & Merton Distance-to-Default Radar

[![CI](https://github.com/TurkeyKai/credit-default-merton-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/TurkeyKai/credit-default-merton-radar/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-15803d.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)

> **Structural Credit Risk, Corporate Distress & Basel Credit VaR Engine (English + 中文详解)**  
> A pure-Python, zero-dependency credit risk toolkit combining the **Merton / KMV Structural Distance-to-Default (DtD)** nonlinear solver, **Implied Credit Spreads**, **Altman Z-Score** accounting distress screening, and **Basel II/III Vasicek Single-Factor 99.9% Credit VaR** — with real CSV portfolio screening and warm editorial SVG reports.  
> 零第三方依赖的**结构化信用风险与企业违约预警雷达**：纯 Python 求解 Merton/KMV 违约距离（DtD）与隐含资产波动率、计算隐含信用利差与 Altman Z-Score 财务困境区间，并按巴塞尔协议（Basel II/III）Vasicek 单因子模型输出组合 **99.9% 信用 VaR 与非预期损失资本**。

---

## 1. Beginner Intuition | 新手直觉速懂

How do credit quants detect corporate distress **months before** rating agencies downgrade a bond?
1. **Merton Structural Model (默顿结构化模型 — 股权即看涨期权)**:  
   Shareholders effectively own a European **call option** on total firm assets $V_A$ with strike equal to debt $D$: if $V_A < D$ at maturity $T$, shareholders default and hand assets to creditors. Because equity prices $E$ and equity vol $\sigma_E$ react every second in the stock market, inverting Black-Scholes uncovers the firm's true **Asset Value ($V_A$)**, **Asset Volatility ($\sigma_A$)**, and **Distance-to-Default (DtD)**.
2. **Altman Z-Score (财务报表基本面交叉验证)**:  
   Combines 5 accounting ratios (`Working Capital`, `Retained Earnings`, `EBIT`, `Market Equity / Liabilities`, `Sales / Assets`) into `SAFE (>2.99)`, `GRAY (1.81–2.99)`, and `DISTRESS (<1.81)` zones.
3. **Basel II/III Vasicek Credit VaR (巴塞尔组合信用资本)**:  
   Because defaults cluster during recessions (systemic factor), a portfolio needs **Unexpected Loss Capital** (`99.9% Credit VaR − Expected Loss`) calibrated with Basel's correlation function $R(\text{PD}) \in [0.12, 0.24]$.

---

## 2. Step-by-Step Solver Walkthrough | 分步数值求解讲解

1. **Step 1 — Initialize KMV Guess**: Start with $V_A^{(0)} = E + D e^{-rT}$ and $\sigma_A^{(0)} = \sigma_E \cdot (E / V_A^{(0)})$.
2. **Step 2 — Iterate Simultaneous Merton System (阻尼牛顿 + 不动点联合迭代)**:
   $$E = V_A \Phi(d_1) - D e^{-rT}\Phi(d_2), \qquad \sigma_E E = \Phi(d_1) V_A \sigma_A$$
   Update $V_A$ via exact Newton step ($f'(V_A) = \Phi(d_1)$) and $\sigma_A = \sigma_E E / (V_A \Phi(d_1))$ until convergence `< 1e-8`.
3. **Step 3 — Compute DtD, 1Y PD & Implied Credit Spread**:
   $$\text{DtD} = d_2 = \frac{\ln(V_A / D) + (r - \tfrac{1}{2}\sigma_A^2)T}{\sigma_A\sqrt{T}}, \quad \text{PD}_{1Y} = \Phi(-\text{DtD}), \quad s_{\text{bps}} = -\frac{\ln(1 - \text{LGD}\cdot\text{PD})}{T}\times 10{,}000$$
4. **Step 4 — Aggregate Portfolio 99.9% Vasicek Credit VaR**: Compute conditional default rate under a 99.9th-percentile systemic macro shock for every issuer in the book.

---

## 3. Quick Start & Python API | 快速开始与代码调用

```bash
# Screen built-in 6-issuer multi-sector watchlist & export warm SVG report
PYTHONPATH=src python3 -m credit_radar --report docs/sample_credit_report.html

# Or screen your own corporate balance-sheet CSV
PYTHONPATH=src python3 -m credit_radar --csv issuers.csv --rate 0.045 --report docs/my_credit.html

# Verify all 6 unit tests (exact synthetic recovery, leverage monotonicity, Altman, Vasicek, CSV)
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

```python
from credit_radar import solve_merton_kmv, altman_z_score

res = solve_merton_kmv(equity_value=42.0, equity_vol=0.36, debt_face=95.0, rate=0.045)
print(f"Implied V_A=${res.asset_value:.1f}B, DtD={res.distance_to_default}σ, 1Y PD={res.pd_1y_pct}%, Spread={res.implied_spread_bps}bps")
```

---

## 4. Project Structure & Common Pitfalls | 目录结构与新手避坑
- `src/credit_radar/merton.py`: Pure-Python `norm_cdf`, `norm_inv_cdf`, and damped Newton-KMV solver.
- `src/credit_radar/scoring.py`: Classic Altman Z-Score & Basel II/III Vasicek portfolio Credit VaR.
- `src/credit_radar/screener.py` & `report.py`: Watchlist screener, CSV loader & warm SVG report (`docs/sample_credit_report.html`).
- **Pitfall (Financial Insurers & Altman Z)**: Notice in the sample output that life insurer `MFC` has a stellar Merton DtD (`7.71σ`, `AAA/AA`) even though classic manufacturing Altman Z flags high liability ratios — classic Altman Z was calibrated for **manufacturing corporates**, not insurers/banks! Combining structural Merton DtD with accounting ratios catches this immediately.
