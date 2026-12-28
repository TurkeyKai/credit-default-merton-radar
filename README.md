# Credit Default & Merton Distance-to-Default Radar

[![CI](https://github.com/TurkeyKai/credit-default-merton-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/TurkeyKai/credit-default-merton-radar/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-15803d.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)

> **Structural Credit Risk, Corporate Distress & Basel Credit VaR Engine (English + 中文详解)**  
> A pure-Python, zero-dependency credit risk toolkit combining the **Merton / KMV Structural Distance-to-Default (DtD)** nonlinear solver, **Implied Credit Spreads**, **Altman Z-Score** accounting distress screening, and **Basel II/III Vasicek Single-Factor 99.9% Credit VaR** — with real CSV portfolio screening and warm editorial SVG reports.  
> 零第三方依赖的**结构化信用风险与企业违约预警雷达**：纯 Python 求解 Merton/KMV 违约距离（DtD）与隐含资产波动率、计算隐含信用利差与 Altman Z-Score 财务困境区间，并按巴塞尔协议（Basel II/III）Vasicek 单因子模型输出组合 **99.9% 信用 VaR 与非预期损失资本**。

---

## Beginner Intuition | 新手直觉速懂

1. **Merton Structural Model (默顿结构化模型 — 把公司股权看作看涨期权)**  
   Shareholders hold a European **call option** on the firm's total assets $V_A$ with strike equal to debt $D$: if $V_A < D$ at maturity $T$, shareholders default and hand the assets to bondholders. Using observable **Equity Value ($E$)** and **Equity Volatility ($\sigma_E$)**, we numerically invert the Black-Scholes equations to uncover the unobservable **Asset Value ($V_A$)** and **Asset Volatility ($\sigma_A$)**, giving a forward-looking **Distance-to-Default (DtD)** and **1-Year PD**.
2. **Altman Z-Score (财务报表困境打分)**  
   Complements market-based Merton DtD with 5 balance-sheet ratios (`Safe > 2.99`, `Gray 1.81–2.99`, `Distress < 1.81`).
3. **Basel II/III Vasicek 99.9% Credit VaR (巴塞尔组合信用资本)**  
   Aggregates issuer PDs and LGDs using the Basel asset correlation formula $R(\text{PD}) \in [0.12, 0.24]$ to separate **Expected Loss (EL)** from **Unexpected Loss Capital (UL = Credit VaR$_{99.9\%}$ − EL)**.

---

## Core Equations | 核心公式

$$E = V_A \Phi(d_1) - D e^{-rT} \Phi(d_2), \qquad \sigma_E E = \Phi(d_1) V_A \sigma_A$$

$$\text{DtD} = d_2 = \frac{\ln(V_A / D) + (r - \tfrac{1}{2}\sigma_A^2)T}{\sigma_A \sqrt{T}}, \qquad \text{PD}_{1Y} = \Phi(-\text{DtD})$$

$$s_{\text{bps}} = -\frac{1}{T}\ln\!\big(1 - \text{LGD}\cdot \text{PD}\big)\times 10{,}000$$

---

## Quick Start | 快速开始

### 1. Screen Built-in Multi-Sector Watchlist (`MSFT`, `MFC`, `COST`, `F`, `AAL`, `DIST`)
```bash
PYTHONPATH=src python3 -m credit_radar --report docs/sample_credit_report.html
```

### 2. Screen Your Own Corporate Balance-Sheet CSV
```bash
PYTHONPATH=src python3 -m credit_radar --csv issuers.csv --rate 0.045 --report docs/my_credit.html
```

### 3. Run Unit Tests (`6/6`)
```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
