"""
High-Upside Buy/Sell Trade Signals, Valuation (GARP), Relative Strength Technicals,
and Quantified Trade Setup Plans for Paper Trail.

Designed to be strictly point-in-time safe (all technicals take explicit `ref_idx`)
and modularly shared between live pipeline assembly (`build_data.py`) and the
out-of-sample signal cohort backtester (`signal_backtest.py`).
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np


def _clean(val: float | None, decimals: int = 2) -> float | None:
    if val is None or not math.isfinite(val):
        return None
    return round(float(val), decimals)


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(val)))


def _lin(val: float, x0: float, y0: float, x1: float, y1: float) -> float:
    if val <= x0:
        return y0
    if val >= x1:
        return y1
    return y0 + (y1 - y0) * ((val - x0) / (x1 - x0))


def compute_valuation_metrics(
    market_cap_usd: float | None,
    fundamentals: dict[str, Any] | None,
) -> dict[str, Any]:
    """
    Compute GARP valuation multiples and asymmetric valuation headroom from
    existing Market Cap + SEC EDGAR XBRL fundamentals:
      - priceToSales (TTM P/S)
      - priceToFcf (TTM P/FCF when FCF margin > 0)
      - ruleOf40 (Rev Growth YoY + profitability-aware margin)
      - garpRatio (Rule of 40 / max(1, P/S) — higher means cheaper growth)
      - valuationScore (0-100)
      - valuationLabel
      - valuationAdj (-6..+6 pts overlay for Actionability Matrix)
    """
    empty: dict[str, Any] = {
        "priceToSales": None,
        "priceToFcf": None,
        "ruleOf40": None,
        "garpRatio": None,
        "valuationScore": None,
        "valuationLabel": None,
        "valuationAdj": 0.0,
    }
    if not fundamentals:
        return empty

    rev_ttm = fundamentals.get("revenueTtmUsd")
    rg = fundamentals.get("revenueGrowthYoYPct")
    om = fundamentals.get("operatingMarginPct")
    fm = fundamentals.get("fcfMarginPct")
    dil = fundamentals.get("shareDilutionYoYPct")

    rg_f = float(rg) if rg is not None and math.isfinite(float(rg)) else None
    om_f = float(om) if om is not None and math.isfinite(float(om)) else None
    fm_f = float(fm) if fm is not None and math.isfinite(float(fm)) else None
    dil_f = float(dil) if dil is not None and math.isfinite(float(dil)) else None

    # Profitability-aware Rule of 40 (respecting CapEx-heavy hyperscalers with strong GAAP OpM)
    eff_margin: float | None = None
    if fm_f is not None and om_f is not None:
        eff_margin = max(fm_f, 0.75 * om_f) if om_f >= 10.0 else (0.55 * fm_f + 0.45 * om_f)
    elif fm_f is not None:
        eff_margin = fm_f
    elif om_f is not None:
        eff_margin = om_f

    rule_of_40: float | None = None
    if rg_f is not None and eff_margin is not None:
        rule_of_40 = round(_clamp(rg_f, -60.0, 150.0) + _clamp(eff_margin, -60.0, 75.0), 1)
    elif rg_f is not None:
        rule_of_40 = round(_clamp(rg_f, -60.0, 150.0), 1)

    ps: float | None = None
    pfcf: float | None = None
    if market_cap_usd and market_cap_usd > 0 and rev_ttm and float(rev_ttm) > 0:
        raw_ps = float(market_cap_usd) / float(rev_ttm)
        if 0.05 <= raw_ps <= 250.0:
            ps = round(raw_ps, 2)
        if fm_f is not None and fm_f > 0.5:
            fcf_usd = float(rev_ttm) * (fm_f / 100.0)
            if fcf_usd > 0:
                raw_pfcf = float(market_cap_usd) / fcf_usd
                if 1.0 <= raw_pfcf <= 400.0:
                    pfcf = round(raw_pfcf, 1)

    if ps is None and pfcf is None:
        return {
            **empty,
            "ruleOf40": rule_of_40,
        }

    garp_ratio: float | None = None
    if rule_of_40 is not None and ps is not None and ps > 0:
        garp_ratio = round(rule_of_40 / max(1.0, ps), 2)

    # Composite Valuation Score (0-100):
    # 1. Growth-adjusted P/S (GARP) — primary tech/growth valuation lens
    scores: list[tuple[float, float]] = []
    if garp_ratio is not None:
        # garp_ratio >= 8 (e.g., R40=80 at 10x P/S or R40=40 at 5x P/S) is strong GARP
        # garp_ratio <= 1.5 (e.g., R40=40 at 27x P/S or R40=90 at 60x P/S) is stretched
        garp_s = _lin(garp_ratio, 1.0, 15.0, 12.0, 95.0)
        if garp_ratio < 0.0:
            garp_s = 12.0
        scores.append((garp_s, 0.50))

    # 2. Absolute P/S discipline (calibrated to growth rate)
    if ps is not None:
        g_allow = max(0.0, rg_f or 15.0)
        fair_ps = _clamp(2.5 + g_allow * 0.22 + max(0.0, (eff_margin or 0.0) * 0.12), 2.5, 22.0)
        ps_ratio_to_fair = ps / fair_ps
        # <=0.6x fair_ps => 95, 1.0x => 68, 2.0x => 30, >=3.5x => 10
        if ps_ratio_to_fair <= 1.0:
            ps_s = _lin(ps_ratio_to_fair, 0.45, 96.0, 1.0, 68.0)
        else:
            ps_s = _lin(ps_ratio_to_fair, 1.0, 68.0, 3.2, 12.0)
        scores.append((ps_s, 0.25))

    # 3. Cash-flow yield / P/FCF discipline
    if pfcf is not None:
        g_boost = max(0.0, (rg_f or 15.0) - 10.0) * 0.55
        fair_pfcf = _clamp(22.0 + g_boost, 18.0, 55.0)
        pfcf_rel = pfcf / fair_pfcf
        if pfcf_rel <= 1.0:
            pfcf_s = _lin(pfcf_rel, 0.45, 95.0, 1.0, 68.0)
        else:
            pfcf_s = _lin(pfcf_rel, 1.0, 68.0, 3.0, 14.0)
        scores.append((pfcf_s, 0.25))

    tot_w = sum(w for _, w in scores)
    val_score = sum(s * w for s, w in scores) / tot_w if tot_w > 0 else 50.0

    # Penalize deep cash-burn + high P/S traps
    if eff_margin is not None and eff_margin < -15.0 and ps is not None and ps > 8.0:
        val_score = max(8.0, val_score - 18.0)
    if dil_f is not None and dil_f > 6.0:
        val_score = max(5.0, val_score - min(12.0, (dil_f - 6.0) * 1.5))

    val_score = round(_clamp(val_score, 0.0, 100.0), 1)

    if val_score >= 78.0:
        label = "Deep Value Growth"
    elif val_score >= 62.0:
        label = "Attractive GARP"
    elif val_score >= 44.0:
        label = "Fairly Priced"
    elif val_score >= 28.0:
        label = "Rich Multiple"
    else:
        label = "Extreme Multiple"

    # Compact valuation overlay (-5.0 to +5.0 pts) for Actionability Matrix
    if val_score >= 55.0:
        val_adj = round(_lin(val_score, 55.0, 0.0, 92.0, 5.0), 1)
    else:
        val_adj = round(_lin(val_score, 15.0, -5.0, 55.0, 0.0), 1)

    return {
        "priceToSales": ps,
        "priceToFcf": pfcf,
        "ruleOf40": rule_of_40,
        "garpRatio": garp_ratio,
        "valuationScore": val_score,
        "valuationLabel": label,
        "valuationAdj": val_adj,
    }


def compute_pit_technical_metrics(
    pdata: tuple[Any, int, int] | None,
    qqq_nav: np.ndarray | None,
    ref_idx: int,
    ohlcv_series: dict[str, list[float]] | None = None,
    cal_dates: list[str] | None = None,
) -> dict[str, Any]:
    """
    Strictly point-in-time technical trend, relative strength vs QQQ, 52-week drawdown,
    and 14-day ATR volatility metrics computed ONLY from prices <= ref_idx.
    """
    empty: dict[str, Any] = {
        "rs1mVsQqqPct": None,
        "rs3mVsQqqPct": None,
        "rs6mVsQqqPct": None,
        "distSma50Pct": None,
        "distSma200Pct": None,
        "sma50Above200": None,
        "pctFrom52wHigh": None,
        "high52wUsd": None,
        "low52wUsd": None,
        "sma50Usd": None,
        "sma200Usd": None,
        "atr14Pct": None,
        "trendStage": None,
        "technicalScore": None,
    }
    if pdata is None or ref_idx <= 0:
        return empty

    arr, first_idx, last_idx = pdata
    end_i = min(ref_idx, last_idx)
    if end_i < first_idx or math.isnan(arr[end_i]) or arr[end_i] <= 0:
        return empty

    cur_px = float(arr[end_i])

    def _rel_ret(days: int) -> float | None:
        s_i = end_i - days
        if s_i < first_idx or s_i < 0:
            return None
        p0 = float(arr[s_i])
        if math.isnan(p0) or p0 <= 0:
            return None
        stk_r = (cur_px / p0) - 1.0
        if qqq_nav is None or len(qqq_nav) <= end_i or s_i >= len(qqq_nav):
            return None
        q0 = float(qqq_nav[s_i])
        q1 = float(qqq_nav[end_i])
        if math.isnan(q0) or math.isnan(q1) or q0 <= 0:
            return None
        qqq_r = (q1 / q0) - 1.0
        return round((stk_r - qqq_r) * 100.0, 1)

    rs1m = _rel_ret(21)
    rs3m = _rel_ret(63)
    rs6m = _rel_ret(126)

    sma50: float | None = None
    dist50: float | None = None
    if end_i - first_idx >= 40:
        w50 = arr[max(first_idx, end_i - 49) : end_i + 1]
        if not np.any(np.isnan(w50)):
            sma50 = float(np.mean(w50))
            if sma50 > 0:
                dist50 = round(((cur_px / sma50) - 1.0) * 100.0, 1)

    sma200: float | None = None
    dist200: float | None = None
    if end_i - first_idx >= 160:
        w200 = arr[max(first_idx, end_i - 199) : end_i + 1]
        if not np.any(np.isnan(w200)):
            sma200 = float(np.mean(w200))
            if sma200 > 0:
                dist200 = round(((cur_px / sma200) - 1.0) * 100.0, 1)

    sma50_above_200 = (sma50 > sma200) if (sma50 is not None and sma200 is not None) else None

    w252 = arr[max(first_idx, end_i - 251) : end_i + 1]
    valid252 = w252[~np.isnan(w252)]
    high52 = float(np.max(valid252)) if len(valid252) >= 20 else None
    low52 = float(np.min(valid252)) if len(valid252) >= 20 else None
    pct_from_52h = round(((cur_px / high52) - 1.0) * 100.0, 1) if (high52 and high52 > 0) else None

    # 14-day ATR% (true range from OHLCV when available, else close-to-close volatility proxy)
    atr14_pct: float | None = None
    if ohlcv_series and cal_dates and end_i < len(cal_dates):
        cutoff_dt = cal_dates[end_i]
        recent_bars: list[tuple[str, list[float]]] = []
        for idx_b in range(max(first_idx, end_i - 28), end_i + 1):
            dt_b = cal_dates[idx_b]
            if dt_b <= cutoff_dt and dt_b in ohlcv_series:
                vals = ohlcv_series[dt_b]
                if len(vals) >= 3 and vals[0] > 0:
                    recent_bars.append((dt_b, vals))
        if len(recent_bars) >= 10:
            trs: list[float] = []
            for j in range(1, len(recent_bars)):
                prev_c = recent_bars[j - 1][1][0]
                c, lo_b, hi_b = recent_bars[j][1][0], recent_bars[j][1][1], recent_bars[j][1][2]
                hi_eff = hi_b if hi_b > 0 else c
                lo_eff = lo_b if lo_b > 0 else c
                tr = max(hi_eff - lo_eff, abs(hi_eff - prev_c), abs(lo_eff - prev_c))
                if c > 0 and math.isfinite(tr):
                    trs.append((tr / c) * 100.0)
            if trs:
                atr14_pct = round(float(np.mean(trs[-14:])), 2)

    if atr14_pct is None and end_i - first_idx >= 15:
        w20 = arr[max(first_idx, end_i - 20) : end_i + 1]
        if not np.any(np.isnan(w20)) and np.all(w20 > 0):
            abs_r = np.abs(np.diff(w20) / w20[:-1]) * 100.0
            atr14_pct = round(float(np.mean(abs_r)) * 1.45, 2)

    if atr14_pct is not None:
        atr14_pct = round(_clamp(atr14_pct, 0.8, 12.0), 2)

    # Trend stage classification
    if dist200 is not None and dist200 < -8.0 and (rs3m is None or rs3m < -5.0):
        stage = "Structural Breakdown"
    elif dist50 is not None and dist50 > 22.0 and (rs3m is not None and rs3m > 25.0):
        stage = "Extended Breakout"
    elif (dist200 is None or dist200 >= 0.0) and (dist50 is not None and dist50 >= -2.0) and (rs3m is not None and rs3m >= 0.0):
        stage = "Leading Uptrend"
    elif (dist200 is None or dist200 >= -6.0) and (dist50 is not None and -12.0 <= dist50 < 0.0) and (rs6m is None or rs6m >= -8.0):
        stage = "Constructive Pullback"
    else:
        stage = "Base / Consolidating"

    # Composite Technical Score (0-100)
    rs3_pts = _lin(rs3m, -25.0, 5.0, 30.0, 40.0) if rs3m is not None else 20.0
    rs6_pts = _lin(rs6m, -35.0, 3.0, 45.0, 25.0) if rs6m is not None else 12.5
    if dist200 is not None:
        t200_pts = _lin(dist200, -25.0, 0.0, 15.0, 20.0)
        if dist200 > 45.0:
            t200_pts = max(10.0, 20.0 - (dist200 - 45.0) * 0.25)
    else:
        t200_pts = 10.0
    if dist50 is not None:
        # Humped around -4%..+12% above 50-DMA (constructive trend without parabolic overextension)
        if dist50 < -15.0:
            t50_pts = 2.0
        elif dist50 < 0.0:
            t50_pts = _lin(dist50, -15.0, 2.0, 0.0, 13.0)
        elif dist50 <= 12.0:
            t50_pts = 15.0
        else:
            t50_pts = max(5.0, _lin(dist50, 12.0, 15.0, 35.0, 5.0))
    else:
        t50_pts = 7.5
    cross_bonus = 4.0 if sma50_above_200 is True else (-4.0 if sma50_above_200 is False else 0.0)
    tech_score = round(_clamp(rs3_pts + rs6_pts + t200_pts + t50_pts + cross_bonus, 0.0, 100.0), 1)

    return {
        "rs1mVsQqqPct": rs1m,
        "rs3mVsQqqPct": rs3m,
        "rs6mVsQqqPct": rs6m,
        "distSma50Pct": dist50,
        "distSma200Pct": dist200,
        "sma50Above200": sma50_above_200,
        "pctFrom52wHigh": pct_from_52h,
        "high52wUsd": _clean(high52, 2),
        "low52wUsd": _clean(low52, 2),
        "sma50Usd": _clean(sma50, 2),
        "sma200Usd": _clean(sma200, 2),
        "atr14Pct": atr14_pct,
        "trendStage": stage,
        "technicalScore": tech_score,
    }


def compute_catalyst_adjustment(
    form4_summary: dict[str, Any] | None,
    alerts: list[dict[str, Any]] | None,
) -> tuple[float, list[str], bool]:
    """
    Convert real-time SEC Form 4 open-market insider trades and Schedule 13D/13G
    filings into a bounded score overlay (-11..+12 pts), human-readable catalyst
    tags, and a boolean `has_heavy_insider_selling` guardrail flag.
    """
    adj = 0.0
    notes: list[str] = []
    heavy_sell = False

    f4 = form4_summary or {}
    label = str(f4.get("insiderSignalLabel") or "NONE")
    buy_val = float(f4.get("totalBuyValueUsd") or 0.0)
    sell_val = float(f4.get("discretionarySellValueUsd") or 0.0)
    buyers_cnt = int(f4.get("distinctBuyersCount") or 0)
    sellers_cnt = int(f4.get("distinctSellersCount") or 0)
    csuite_cnt = int(f4.get("cSuiteBuyersCount") or 0)

    if label == "CLUSTER_BUY" and buy_val > 0:
        boost = 7.0 + min(3.0, max(0, buyers_cnt - 2) * 1.0 + (1.5 if buy_val >= 1_000_000 else 0.5) + (1.0 if csuite_cnt >= 1 else 0.0))
        adj += boost
        notes.append(f"Form 4 Cluster Buy ({buyers_cnt} insiders)")
    elif label == "C_SUITE_BUY" and buy_val > 0:
        boost = 5.0 + (2.0 if buy_val >= 1_000_000 else (1.0 if buy_val >= 250_000 else 0.0))
        adj += boost
        notes.append("Form 4 C-Suite Open-Market Buy")
    elif label == "DIRECTOR_BUY" and buy_val >= 100_000:
        adj += 2.5 + (1.0 if buy_val >= 500_000 else 0.0)
        notes.append("Form 4 Director Open-Market Buy")
    elif label == "SINGLE_BUY" and buy_val >= 250_000:
        adj += 1.5
        notes.append("Form 4 Open-Market Buy")
    elif label == "CLUSTER_SELL":
        heavy_sell = True
        pen = 8.0 + (3.0 if sell_val >= 25_000_000 else (2.0 if sell_val >= 5_000_000 else 0.5))
        adj -= pen
        notes.append(f"Form 4 Cluster Sell ({max(2, sellers_cnt)} insiders)")
    elif label == "DISCRETIONARY_SELL":
        heavy_sell = sell_val >= 5_000_000
        pen = 5.5 if sell_val >= 10_000_000 else 4.0
        adj -= pen
        notes.append("Form 4 Discretionary Insider Selling")
    elif label == "MIXED_SELL_HEAVY":
        heavy_sell = sell_val >= 10_000_000
        adj -= 4.5
        notes.append("Form 4 Net Insider Selling")

    active_alerts = [
        al for al in (alerts or [])
        if not str(al.get("stakeStatus") or "").startswith("Exited")
    ]
    activist = [al for al in active_alerts if al.get("isActivist")]
    if activist:
        top_13d = activist[0]
        cat = str(top_13d.get("item4Category") or "Active 13D")
        bonus = 7.0 if cat in ("Strategic Review / M&A", "Board / Governance") else 5.0
        adj += bonus
        notes.append(f"Schedule 13D Activist ({cat})")
    elif any(
        (al.get("percentOfClass") is None or float(al.get("percentOfClass") or 0.0) >= 5.0)
        for al in active_alerts
    ):
        adj += 2.0
        notes.append("Active ≥5% Schedule 13G Stake")

    return round(_clamp(adj, -11.5, 12.0), 1), notes, heavy_sell


def build_trade_setup_plan(
    *,
    side: str,
    price_usd: float | None,
    est_quarter_vwap: float | None,
    quarter_low: float | None,
    quarter_high: float | None,
    technicals: dict[str, Any] | None,
    valuation: dict[str, Any] | None,
    fundamentals: dict[str, Any] | None,
    market_cap_tier: str | None,
    buy_conviction_score: float = 50.0,
    exit_urgency_score: float = 50.0,
    exit_category: str | None = None,
) -> dict[str, Any] | None:
    """
    Construct a quantified, volatility- and structure-aware Trade Setup Plan:
      - BUY: Ideal Entry Zone, ATR/Support Invalidation Stop, Downside Risk %,
             Estimated 12M Asymmetric Upside Band %, and Risk/Reward Ratio (R:R).
      - SELL: Exit Category, Estimated Downside Vulnerability %, Support Floor,
              and Reclaim Invalidation Level.
    """
    if price_usd is None or price_usd <= 0:
        return None

    px = float(price_usd)
    tech = technicals or {}
    val = valuation or {}
    fund = fundamentals or {}

    atr_pct = float(tech.get("atr14Pct") or 3.2)
    sma50 = tech.get("sma50Usd")
    sma200 = tech.get("sma200Usd")
    high52 = tech.get("high52wUsd")
    low52 = tech.get("low52wUsd")

    if side == "BUY":
        # Entry zone: blends current price, Q-VWAP, and 50-DMA without chasing runaway extensions
        anchors = [px]
        if est_quarter_vwap and est_quarter_vwap > 0 and 0.72 * px <= est_quarter_vwap <= 1.15 * px:
            anchors.append(float(est_quarter_vwap))
        if sma50 and sma50 > 0 and 0.80 * px <= sma50 <= 1.06 * px:
            anchors.append(float(sma50))
        entry_mid = sum(anchors) / len(anchors)
        band = max(0.025, min(0.06, atr_pct * 0.012))
        entry_low = round(min(px, entry_mid * (1.0 - band)), 2)
        entry_high = round(max(entry_low * 1.02, min(px * 1.03, entry_mid * (1.0 + band))), 2)

        # Invalidation / Risk Stop: tighter of 2.4x ATR14 or structural support, bounded [-8%, -22%]
        atr_stop = px * (1.0 - _clamp(atr_pct * 2.4 / 100.0, 0.08, 0.19))
        struct_cands: list[float] = []
        if quarter_low and quarter_low > 0 and 0.72 * px <= quarter_low < px * 0.96:
            struct_cands.append(float(quarter_low) * 0.97)
        if sma200 and sma200 > 0 and 0.75 * px <= sma200 < px * 0.96:
            struct_cands.append(float(sma200) * 0.96)
        if struct_cands:
            raw_stop = max(min(struct_cands), atr_stop)
        else:
            raw_stop = atr_stop
        stop_px = round(_clamp(raw_stop, px * 0.78, px * 0.92), 2)
        downside_risk_pct = round(((stop_px / px) - 1.0) * 100.0, 1)  # negative

        # Model-estimated 12M Asymmetric Upside Potential:
        # Built from fundamental compounding, GARP re-rating headroom, recovery runway, and cap torque.
        rg = float(fund.get("revenueGrowthYoYPct")) if fund.get("revenueGrowthYoYPct") is not None else 20.0
        val_sc = float(val.get("valuationScore")) if val.get("valuationScore") is not None else 55.0
        cap_mult = (
            1.28 if market_cap_tier == "Emerging <$30B"
            else (1.12 if market_cap_tier == "Large $30B-$200B" else 0.88)
        )
        growth_driver = _lin(_clamp(rg, 0.0, 100.0), 5.0, 14.0, 80.0, 52.0)
        garp_rerate = _lin(val_sc, 25.0, -8.0, 90.0, 26.0)
        recovery_runway = 0.0
        if high52 and high52 > px:
            dd_to_high = ((high52 / px) - 1.0) * 100.0
            recovery_runway = min(28.0, dd_to_high * 0.45)
        conv_boost = _lin(buy_conviction_score, 55.0, 0.0, 95.0, 14.0)

        est_upside_mid = _clamp((growth_driver + garp_rerate + recovery_runway + conv_boost) * cap_mult, 18.0, 115.0)
        upside_lo = round(max(12.0, est_upside_mid * 0.72), 1)
        upside_hi = round(min(145.0, est_upside_mid * 1.28), 1)
        target_mid = round(px * (1.0 + est_upside_mid / 100.0), 2)
        target_lo = round(px * (1.0 + upside_lo / 100.0), 2)
        target_hi = round(px * (1.0 + upside_hi / 100.0), 2)
        rr = round(est_upside_mid / max(6.0, abs(downside_risk_pct)), 2)

        return {
            "side": "BUY",
            "entryLowUsd": entry_low,
            "entryHighUsd": entry_high,
            "invalidationStopUsd": stop_px,
            "downsideRiskPct": downside_risk_pct,
            "targetLowUsd": target_lo,
            "targetMidUsd": target_mid,
            "targetHighUsd": target_hi,
            "upsidePotentialPct": round(est_upside_mid, 1),
            "upsideRangePct": [upside_lo, upside_hi],
            "riskRewardRatio": rr,
            "atr14Pct": atr_pct,
            "setupNote": (
                f"Model-estimated 12M upside +{round(est_upside_mid)}% "
                f"({rr:.1f}x R:R vs {downside_risk_pct:.1f}% support stop)."
            ),
        }

    # SELL / EXIT setup plan
    reclaim_cands = [px * (1.0 + _clamp(atr_pct * 2.2 / 100.0, 0.07, 0.16))]
    if sma50 and sma50 > px:
        reclaim_cands.append(float(sma50) * 1.03)
    if est_quarter_vwap and est_quarter_vwap > px * 1.03:
        reclaim_cands.append(float(est_quarter_vwap) * 1.02)
    reclaim_px = round(min(max(reclaim_cands), px * 1.20), 2)
    reclaim_pct = round(((reclaim_px / px) - 1.0) * 100.0, 1)

    # Estimated downside vulnerability if distribution persists
    base_dd = _lin(exit_urgency_score, 45.0, 14.0, 95.0, 38.0)
    if val.get("valuationScore") is not None and float(val["valuationScore"]) < 35.0:
        base_dd += 8.0
    if low52 and 0 < low52 < px:
        to_52l = ((1.0 - low52 / px) * 100.0)
        base_dd = max(base_dd, min(45.0, to_52l * 0.75))
    est_downside = round(_clamp(base_dd, 12.0, 48.0), 1)
    support_floor = round(px * (1.0 - est_downside / 100.0), 2)

    return {
        "side": "SELL",
        "exitCategory": exit_category or "Institutional Distribution",
        "reclaimInvalidationUsd": reclaim_px,
        "reclaimInvalidationPct": reclaim_pct,
        "supportFloorUsd": support_floor,
        "downsideVulnerabilityPct": -est_downside,
        "atr14Pct": atr_pct,
        "setupNote": (
            f"Est. -{est_downside:.0f}% downside risk to ${support_floor:.2f} support "
            f"(bearish thesis invalidated above ${reclaim_px:.2f})."
        ),
    }


def _fmt_usd_short(val: float) -> str:
    av = abs(val)
    sign = "-" if val < 0 else ""
    if av >= 1e9:
        return f"{sign}${av / 1e9:.2f}B"
    if av >= 1e6:
        return f"{sign}${av / 1e6:.1f}M"
    if av >= 1e3:
        return f"{sign}${av / 1e3:.0f}K"
    return f"{sign}${av:.0f}"


def build_trade_ideas_desk(
    *,
    all_dossier_builders: dict[str, dict[str, Any]],
    enrichment_by_ticker: dict[str, dict[str, Any]],
    fund_skill_by_cik: dict[str, float | None],
    alerts_by_ticker: dict[str, list[dict[str, Any]]],
    as_of_date: str,
    latest_quarter_label: str,
    classify_sub_sector_fn: Any,
    max_buys: int = 35,
    max_sells: int = 25,
) -> dict[str, Any]:
    """
    Build the canonical High-Upside Buy & High-Conviction Sell Trade Ideas Desk
    directly from the unified pipeline intelligence (13F Elite flows, Form 4
    insiders, 13D activists, XBRL growth/FCF, GARP valuation, RS & trend).
    """
    buy_candidates: list[dict[str, Any]] = []
    sell_candidates: list[dict[str, Any]] = []

    for ticker, rec in all_dossier_builders.items():
        enr = enrichment_by_ticker.get(ticker)
        if not enr:
            continue
        px = enr.get("priceUsd")
        if px is None or float(px) < 3.0:
            continue

        act = enr.get("actionability") or {}
        verdict = str(act.get("verdict") or "HOLD")
        act_score = float(act.get("score") or 50.0)
        pillars = act.get("pillars") or {}
        tech = enr.get("technicals") or {}
        val = enr.get("valuation") or {}
        fund = enr.get("fundamentals") or {}
        f4 = enr.get("insiderActivity") or {}
        conv = enr.get("convergenceSignal")
        alerts = alerts_by_ticker.get(ticker, [])
        tp = act.get("thesisPersistence") or {}

        holder_cnt = len(rec.get("holders") or [])
        elite_h = int(rec.get("eliteHoldersCount") or 0)
        elite_b = int(rec.get("eliteBuyersCount") or 0)
        elite_s = int(rec.get("eliteSellersCount") or 0)
        new_c = int(rec.get("newCount") or 0)
        add_c = int(rec.get("addedCount") or 0)
        trim_c = int(rec.get("trimmedCount") or 0)
        exit_c = int(rec.get("exitedCount") or 0)
        total_buyers = new_c + add_c
        total_sellers = trim_c + exit_c
        net_flow = float(rec.get("netEstFlowUsd") or 0.0)
        total_val = float(rec.get("totalValueUsd") or 0.0)
        mcap = enr.get("marketCapUsd")
        mcap_tier = enr.get("marketCapTier")
        pct_vwap = enr.get("pctVsQuarterVwap")
        alpha_status = enr.get("alphaDecayStatus")

        weights_l = rec.get("weights") or []
        max_w = max(weights_l) if weights_l else 0.0
        avg_w = (sum(weights_l) / len(weights_l)) if weights_l else 0.0
        elite_weights = [
            float(h.get("weightPct") or 0.0)
            for h in (rec.get("holders") or [])
            if h.get("fundTier") == "Elite 50"
        ]
        max_elite_w = max(elite_weights) if elite_weights else 0.0

        f4_label = str(f4.get("insiderSignalLabel") or "NONE")
        f4_buy_val = float(f4.get("totalBuyValueUsd") or 0.0)
        f4_sell_val = float(f4.get("discretionarySellValueUsd") or 0.0)
        has_f4_buy = f4_label in ("CLUSTER_BUY", "C_SUITE_BUY", "DIRECTOR_BUY") and f4_buy_val > 0
        has_f4_cluster_buy = f4_label in ("CLUSTER_BUY", "C_SUITE_BUY") and f4_buy_val > 0
        has_f4_heavy_sell = f4_label in ("CLUSTER_SELL", "DISCRETIONARY_SELL", "MIXED_SELL_HEAVY")

        active_13d = [
            al for al in alerts
            if al.get("isActivist") and not str(al.get("stakeStatus") or "").startswith("Exited")
        ]
        has_13d = len(active_13d) > 0

        rg = fund.get("revenueGrowthYoYPct")
        om = fund.get("operatingMarginPct")
        fm = fund.get("fcfMarginPct")
        dil = fund.get("shareDilutionYoYPct")
        deep_burn = bool(
            (fm is not None and float(fm) < -20.0)
            and (om is None or float(om) < -20.0)
        )

        rs3m = tech.get("rs3mVsQqqPct")
        rs6m = tech.get("rs6mVsQqqPct")
        dist200 = tech.get("distSma200Pct")
        trend_stage = tech.get("trendStage")
        tech_sc = float(tech.get("technicalScore")) if tech.get("technicalScore") is not None else 50.0
        val_sc = float(val.get("valuationScore")) if val.get("valuationScore") is not None else 50.0

        sec = rec.get("sector") or "Other"
        ind = rec.get("industry") or ""
        is_tt = bool(rec.get("isTechTmt"))
        sub_sec = classify_sub_sector_fn(sec, ind, is_tt)

        top_holders = sorted(
            rec.get("holders") or [],
            key=lambda h: (h.get("fundTier") == "Elite 50", float(h.get("weightPct") or 0.0)),
            reverse=True,
        )[:4]
        top_sellers = sorted(
            [m for m in (rec.get("recentMoves") or []) if m.get("action") in ("EXITED", "TRIMMED")],
            key=lambda m: (m.get("fundTier") == "Elite 50", m.get("action") == "EXITED", abs(float(m.get("estFlowUsd") or m.get("valueDeltaUsd") or 0.0))),
            reverse=True,
        )[:4]

        # ------------------------------------------------------------------
        # 1. HIGH-UPSIDE BUY CANDIDATES
        # ------------------------------------------------------------------
        has_buy_backing = (
            (elite_h >= 1 and (elite_b > 0 or total_buyers > total_sellers or has_f4_cluster_buy or has_13d))
            or (holder_cnt >= 3 and (has_f4_cluster_buy or has_13d))
        )
        buy_disqualified = (
            verdict in ("EXIT SIGNAL", "DISTRIBUTION WARNING")
            or has_f4_heavy_sell
            or alpha_status == "FOMO_TRAP"
            or deep_burn
            or (elite_s > elite_b + 1 and not has_f4_cluster_buy and not has_13d)
            or (total_sellers > total_buyers + 2 and net_flow <= 0 and not has_f4_cluster_buy and not has_13d)
            or (trend_stage == "Structural Breakdown" and not has_f4_cluster_buy and elite_b < 2)
        )

        if has_buy_backing and not buy_disqualified:
            # 1a. Elite Fresh Accumulation & Specialist Conviction (0..28)
            net_buy_ratio = (1.35 * new_c + add_c - 0.85 * trim_c - 1.5 * exit_c) / max(1, total_buyers + total_sellers)
            flow_pct_mcap = (net_flow / float(mcap) * 100.0) if (mcap and float(mcap) > 0) else 0.0
            specialist_pts = _lin(max(max_elite_w, max_w * 0.75), 0.5, 2.0, 7.0, 9.0)
            elite_flow_pts = _lin(elite_b - elite_s, -1.0, 1.0, 5.0, 9.0)
            impulse_pts = _lin(net_buy_ratio, -0.2, 1.0, 0.85, 6.0)
            mcap_flow_pts = _lin(flow_pct_mcap, -0.1, 0.0, 1.5, 4.0)
            p_inst = _clamp(specialist_pts + elite_flow_pts + impulse_pts + mcap_flow_pts, 0.0, 28.0)

            # 1b. Fundamental Growth Velocity & Quality (0..24)
            if fund and (rg is not None or fm is not None or om is not None):
                g_pts = _lin(float(rg), 0.0, 2.0, 60.0, 12.0) if rg is not None else 5.0
                best_m = max([float(x) for x in (fm, om) if x is not None], default=10.0)
                m_pts = _lin(best_m, -5.0, 1.0, 35.0, 9.0)
                d_pts = 3.0 if (dil is not None and float(dil) <= 1.5) else (1.5 if (dil is None or float(dil) <= 4.0) else -2.0)
                p_fund = _clamp(g_pts + m_pts + d_pts, 0.0, 24.0)
            else:
                p_fund = 10.5  # Neutral when XBRL unavailable

            # 1c. GARP Valuation & Market-Cap Asymmetric Runway (0..20)
            val_pts = _lin(val_sc, 15.0, 2.0, 90.0, 14.0)
            cap_torque_pts = (
                6.0 if mcap_tier == "Emerging <$30B"
                else (4.5 if mcap_tier == "Large $30B-$200B" else 2.2)
            )
            p_val = _clamp(val_pts + cap_torque_pts, 0.0, 20.0)

            # 1d. Real-Time Mid-Quarter Catalysts (0..12)
            p_cat = 0.0
            if f4_label == "CLUSTER_BUY":
                p_cat += 9.5 + (1.5 if f4_buy_val >= 1_000_000 else 0.0)
            elif f4_label == "C_SUITE_BUY":
                p_cat += 7.5 + (1.5 if f4_buy_val >= 1_000_000 else 0.0)
            elif f4_label == "DIRECTOR_BUY":
                p_cat += 4.0
            if has_13d:
                p_cat += 7.5
            if int(tp.get("consecutiveNetBuyQuarters") or 0) >= 2:
                p_cat += 2.5
            p_cat = _clamp(p_cat, 0.0, 12.0)

            # 1e. Relative Strength & Constructive Trend (0..10)
            p_tech = _lin(tech_sc, 20.0, 1.0, 88.0, 10.0)

            # 1f. Entry Zone Discipline vs Q-VWAP (0..6)
            if pct_vwap is None:
                p_entry = 3.0
            elif -18.0 <= float(pct_vwap) <= 8.0:
                p_entry = 6.0
            elif -28.0 <= float(pct_vwap) < -18.0:
                p_entry = 4.2
            elif 8.0 < float(pct_vwap) <= 18.0:
                p_entry = 3.8
            else:
                p_entry = 1.5

            # Tech/TMT domain alignment bonus (subtle, keeps non-tech elite bets eligible if strong)
            tech_domain_mult = 1.0 if is_tt else 0.90
            upside_score = round(_clamp((p_inst + p_fund + p_val + p_cat + p_tech + p_entry) * tech_domain_mult, 0.0, 100.0), 1)

            setup = build_trade_setup_plan(
                side="BUY",
                price_usd=px,
                est_quarter_vwap=enr.get("estQuarterVwap"),
                quarter_low=enr.get("quarterLow"),
                quarter_high=enr.get("quarterHigh"),
                technicals=tech,
                valuation=val,
                fundamentals=fund,
                market_cap_tier=mcap_tier,
                buy_conviction_score=upside_score,
            )

            # Require minimum R:R >= 1.6x and decent score
            if setup and float(setup.get("riskRewardRatio") or 0.0) >= 1.5 and upside_score >= 54.0:
                # Slight bonus for superior R:R >= 2.5x
                rr_val = float(setup["riskRewardRatio"])
                if rr_val >= 3.0:
                    upside_score = round(min(99.0, upside_score + 3.0), 1)
                elif rr_val >= 2.2:
                    upside_score = round(min(99.0, upside_score + 1.5), 1)

                tags: list[str] = []
                if mcap_tier == "Emerging <$30B":
                    tags.append("Emerging Asymmetric")
                if has_f4_cluster_buy or (conv and conv.get("tier") in ("DUAL_CONVICTION_PRIME", "ACTIVIST_13F_CONVERGENCE")):
                    tags.append("Dual-Conviction")
                if has_13d:
                    tags.append("Activist 13D")
                if pct_vwap is not None and -25.0 <= float(pct_vwap) <= 2.0:
                    tags.append("Pullback Value")
                if val.get("valuationLabel") in ("Deep Value Growth", "Attractive GARP"):
                    tags.append("GARP Compounder")
                if trend_stage == "Leading Uptrend" and (rs3m is not None and float(rs3m) >= 5.0):
                    tags.append("RS Leader")
                if new_c >= 3 or elite_b >= 3:
                    tags.append("Elite Cluster Buy")
                if not tags:
                    tags.append("High-Conviction Core")

                reasons: list[str] = []
                if elite_b > 0 or new_c >= 2:
                    reasons.append(
                        f"Smart money accumulating: +{total_buyers} buys ({new_c} new, {elite_b} Elite) "
                        f"vs -{total_sellers} sells ({_fmt_usd_short(net_flow)} net flow)"
                    )
                if has_f4_buy:
                    reasons.append(
                        f"Form 4 {f4_label.replace('_', ' ').title()}: {_fmt_usd_short(f4_buy_val)} "
                        f"open-market insider buying"
                    )
                if has_13d:
                    reasons.append(
                        f"Live Schedule 13D activist catalyst ({active_13d[0].get('item4Category') or 'Active'})"
                    )
                if rg is not None:
                    m_txt = f", {fm:.1f}% FCFM" if fm is not None else (f", {om:.1f}% OpM" if om is not None else "")
                    ps_txt = f" @ {val['priceToSales']:.1f}x P/S" if val.get("priceToSales") else ""
                    reasons.append(f"Fundamentals: {float(rg):+.1f}% YoY rev{m_txt}{ps_txt}")
                if rs3m is not None:
                    reasons.append(f"Technicals: {trend_stage} ({float(rs3m):+.1f}% 3M RS vs QQQ)")

                buy_candidates.append({
                    "ticker": ticker,
                    "name": rec["name"],
                    "sector": sec,
                    "subSector": sub_sec,
                    "isTechTmt": is_tt,
                    "side": "BUY",
                    "tradeScore": upside_score,
                    "actionabilityScore": act_score,
                    "actionVerdict": verdict,
                    "actionPillars": pillars,
                    "priceUsd": px,
                    "stockTtmPct": enr.get("stockTtmPct"),
                    "marketCapUsd": mcap,
                    "marketCapTier": mcap_tier,
                    "estQuarterVwap": enr.get("estQuarterVwap"),
                    "pctVsQuarterVwap": pct_vwap,
                    "entryZoneStatus": enr.get("entryZoneStatus"),
                    "holderCount": holder_cnt,
                    "eliteHoldersCount": elite_h,
                    "eliteBuyersCount": elite_b,
                    "eliteSellersCount": elite_s,
                    "newCount": new_c,
                    "addedCount": add_c,
                    "trimmedCount": trim_c,
                    "exitedCount": exit_c,
                    "netEstFlowUsd": round(net_flow, 2),
                    "maxFundWeightPct": round(max_w, 2),
                    "avgFundWeightPct": round(avg_w, 2),
                    "fundamentals": fund if fund else None,
                    "valuation": val if val.get("valuationScore") is not None or val.get("ruleOf40") is not None else None,
                    "technicals": tech if tech.get("technicalScore") is not None else None,
                    "insiderSignalLabel": f4_label if f4_label != "NONE" else None,
                    "insiderBuyValueUsd": round(f4_buy_val, 2) if f4_buy_val > 0 else None,
                    "insiderSellValueUsd": round(f4_sell_val, 2) if f4_sell_val > 0 else None,
                    "convergenceTier": conv.get("tier") if conv else None,
                    "has13DActivist": has_13d,
                    "tags": tags[:4],
                    "reasons": reasons[:4],
                    "tradeSetup": setup,
                    "topFunds": [
                        {
                            "cik": h["cik"],
                            "fundName": h["fundName"],
                            "fundTier": h["fundTier"],
                            "weightPct": h["weightPct"],
                            "action": h["status"],
                        }
                        for h in top_holders
                    ],
                })

        # ------------------------------------------------------------------
        # 2. HIGH-CONVICTION SELL / EXIT CANDIDATES
        # ------------------------------------------------------------------
        dist_evidence_cnt = 0
        has_inst_dist = (
            (total_sellers >= 3 and total_sellers > total_buyers and net_flow < 0)
            or (exit_c >= 2 and total_sellers > total_buyers)
            or (elite_s >= 2 and elite_s > elite_b)
        )
        has_broken_trend = (
            trend_stage == "Structural Breakdown"
            or (dist200 is not None and float(dist200) < -10.0)
            or (rs3m is not None and float(rs3m) < -15.0)
        )
        has_fund_weakness = (
            deep_burn
            or (rg is not None and float(rg) < 0.0)
            or (dil is not None and float(dil) >= 8.0)
            or (val.get("valuationLabel") == "Extreme Multiple" and (rs3m is not None and float(rs3m) < 0.0))
        )
        has_multi_q_dist = int(tp.get("consecutiveNetSellQuarters") or 0) >= 2

        if has_inst_dist:
            dist_evidence_cnt += 1
        if has_f4_heavy_sell:
            dist_evidence_cnt += 1
        if has_broken_trend or alpha_status == "FOMO_TRAP":
            dist_evidence_cnt += 1
        if has_fund_weakness:
            dist_evidence_cnt += 1
        if has_multi_q_dist:
            dist_evidence_cnt += 1

        # Must have meaningful institutional tracking (not random micro-dust) AND >= 2 converging sell evidences
        sell_eligible = (
            (holder_cnt >= 3 or elite_h >= 1 or elite_s >= 1 or exit_c >= 2)
            and dist_evidence_cnt >= 2
            and not has_f4_cluster_buy
            and not has_13d
            and (has_inst_dist or has_f4_heavy_sell)
            and (verdict in ("EXIT SIGNAL", "DISTRIBUTION WARNING") or (has_f4_heavy_sell and (elite_s > elite_b or has_broken_trend)))
        )

        if sell_eligible:
            # 2a. Institutional Distribution & Exits (0..32)
            sell_dom = total_sellers / max(1, total_buyers + total_sellers)
            outflow_ratio = (-net_flow / max(total_val, 25_000_000.0)) if net_flow < 0 else 0.0
            s_inst = (
                _lin(exit_c, 0.0, 0.0, 8.0, 12.0)
                + _lin(elite_s - elite_b, 0.0, 0.0, 5.0, 10.0)
                + _lin(sell_dom, 0.45, 0.0, 0.90, 5.0)
                + _lin(outflow_ratio, 0.0, 0.0, 0.50, 5.0)
            )
            s_inst = _clamp(s_inst, 0.0, 32.0)

            # 2b. Insider Dumping Confirmation (0..22)
            s_ins = 0.0
            if f4_label == "CLUSTER_SELL":
                s_ins = 16.0 + _lin(f4_sell_val, 2_000_000.0, 0.0, 100_000_000.0, 6.0)
            elif f4_label == "DISCRETIONARY_SELL":
                s_ins = 11.0 + _lin(f4_sell_val, 2_000_000.0, 0.0, 80_000_000.0, 5.0)
            elif f4_label == "MIXED_SELL_HEAVY":
                s_ins = 9.0

            # 2c. Technical Breakdown or FOMO Blow-Off (0..20)
            s_tech = 0.0
            if alpha_status == "FOMO_TRAP":
                s_tech += 12.0
            if dist200 is not None and float(dist200) < 0.0:
                s_tech += _lin(-float(dist200), 0.0, 0.0, 30.0, 12.0)
            if rs3m is not None and float(rs3m) < 0.0:
                s_tech += _lin(-float(rs3m), 0.0, 0.0, 30.0, 8.0)
            s_tech = _clamp(s_tech, 0.0, 20.0)

            # 2d. Fundamental / Valuation Vulnerability (0..14)
            s_fund = 0.0
            if deep_burn:
                s_fund += 8.0
            elif rg is not None and float(rg) < 5.0:
                s_fund += _lin(float(rg), -20.0, 8.0, 5.0, 2.0)
            if dil is not None and float(dil) > 5.0:
                s_fund += min(5.0, (float(dil) - 5.0) * 0.6)
            if val.get("valuationScore") is not None and float(val["valuationScore"]) < 35.0:
                s_fund += 4.0
            s_fund = _clamp(s_fund, 0.0, 14.0)

            # 2e. Multi-Quarter Distribution Persistence (0..12)
            cs = int(tp.get("consecutiveNetSellQuarters") or 0)
            s_pers = _clamp(cs * 3.5 + (2.0 if int(tp.get("netSellQuartersLast4") or 0) >= 3 else 0.0), 0.0, 12.0)

            exit_urgency = round(_clamp(s_inst + s_ins + s_tech + s_fund + s_pers, 0.0, 100.0), 1)

            # Cleanly categorize WHY this is a sell/exit
            if has_f4_heavy_sell and has_inst_dist:
                exit_cat = "Institutional + Insider Distribution"
            elif has_fund_weakness and (has_inst_dist or has_broken_trend):
                exit_cat = "Fundamental + Smart-Money Breakdown"
            elif has_broken_trend:
                exit_cat = "Broken Trend Exit"
            elif alpha_status == "FOMO_TRAP" or (pct_vwap is not None and float(pct_vwap) > 20.0):
                exit_cat = "Extended Take-Profit Trim"
            else:
                exit_cat = "Institutional Distribution"

            setup = build_trade_setup_plan(
                side="SELL",
                price_usd=px,
                est_quarter_vwap=enr.get("estQuarterVwap"),
                quarter_low=enr.get("quarterLow"),
                quarter_high=enr.get("quarterHigh"),
                technicals=tech,
                valuation=val,
                fundamentals=fund,
                market_cap_tier=mcap_tier,
                exit_urgency_score=exit_urgency,
                exit_category=exit_cat,
            )

            if setup and exit_urgency >= 42.0:
                s_tags: list[str] = [exit_cat]
                if has_f4_heavy_sell:
                    s_tags.append("Insider Selling")
                if exit_c >= 3 or elite_s >= 3:
                    s_tags.append("Elite Exits")
                if has_broken_trend:
                    s_tags.append("Broken Trend")
                if alpha_status == "FOMO_TRAP":
                    s_tags.append("FOMO Trap")

                s_reasons: list[str] = []
                if has_inst_dist:
                    s_reasons.append(
                        f"Heavy 13F distribution: -{total_sellers} sellers ({exit_c} full exits, {elite_s} Elite) "
                        f"vs +{total_buyers} buyers ({_fmt_usd_short(net_flow)} net flow)"
                    )
                if has_f4_heavy_sell:
                    s_reasons.append(
                        f"Form 4 {f4_label.replace('_', ' ').title()}: {_fmt_usd_short(f4_sell_val)} discretionary insider sales"
                    )
                if has_broken_trend:
                    d200_txt = f"{float(dist200):+.1f}% vs 200-DMA" if dist200 is not None else ""
                    rs_txt = f", {float(rs3m):+.1f}% 3M RS vs QQQ" if rs3m is not None else ""
                    s_reasons.append(f"Technical breakdown: {d200_txt}{rs_txt}".strip(" ,"))
                elif alpha_status == "FOMO_TRAP":
                    s_reasons.append(
                        f"Extended +{float(pct_vwap or 0):.1f}% above Q-VWAP while institutions distribute"
                    )
                if has_multi_q_dist:
                    s_reasons.append(f"{cs} consecutive quarters of net institutional selling")
                if has_fund_weakness and rg is not None:
                    s_reasons.append(f"Fundamental vulnerability: {float(rg):+.1f}% YoY rev" + (f", {float(dil):+.1f}% dilution" if dil is not None and float(dil) > 5 else ""))

                sell_candidates.append({
                    "ticker": ticker,
                    "name": rec["name"],
                    "sector": sec,
                    "subSector": sub_sec,
                    "isTechTmt": is_tt,
                    "side": "SELL",
                    "tradeScore": exit_urgency,
                    "exitCategory": exit_cat,
                    "actionabilityScore": act_score,
                    "actionVerdict": verdict,
                    "actionPillars": pillars,
                    "priceUsd": px,
                    "stockTtmPct": enr.get("stockTtmPct"),
                    "marketCapUsd": mcap,
                    "marketCapTier": mcap_tier,
                    "estQuarterVwap": enr.get("estQuarterVwap"),
                    "pctVsQuarterVwap": pct_vwap,
                    "entryZoneStatus": enr.get("entryZoneStatus"),
                    "holderCount": holder_cnt,
                    "eliteHoldersCount": elite_h,
                    "eliteBuyersCount": elite_b,
                    "eliteSellersCount": elite_s,
                    "newCount": new_c,
                    "addedCount": add_c,
                    "trimmedCount": trim_c,
                    "exitedCount": exit_c,
                    "netEstFlowUsd": round(net_flow, 2),
                    "maxFundWeightPct": round(max_w, 2),
                    "avgFundWeightPct": round(avg_w, 2),
                    "fundamentals": fund if fund else None,
                    "valuation": val if val.get("valuationScore") is not None or val.get("ruleOf40") is not None else None,
                    "technicals": tech if tech.get("technicalScore") is not None else None,
                    "insiderSignalLabel": f4_label if f4_label != "NONE" else None,
                    "insiderBuyValueUsd": round(f4_buy_val, 2) if f4_buy_val > 0 else None,
                    "insiderSellValueUsd": round(f4_sell_val, 2) if f4_sell_val > 0 else None,
                    "convergenceTier": conv.get("tier") if conv else None,
                    "has13DActivist": False,
                    "tags": s_tags[:4],
                    "reasons": s_reasons[:4],
                    "tradeSetup": setup,
                    "topFunds": [
                        {
                            "cik": m["cik"],
                            "fundName": m["fundName"],
                            "fundTier": m["fundTier"],
                            "weightPct": m.get("prevBookPct") or m.get("currBookPct") or 0.0,
                            "action": m["action"],
                        }
                        for m in top_sellers
                    ],
                })

    buy_candidates.sort(
        key=lambda x: (
            x["tradeScore"],
            float((x.get("tradeSetup") or {}).get("riskRewardRatio") or 0.0),
            x["actionabilityScore"],
        ),
        reverse=True,
    )
    sell_candidates.sort(
        key=lambda x: (
            x["tradeScore"],
            x["exitedCount"] + x["eliteSellersCount"],
            -x["actionabilityScore"],
        ),
        reverse=True,
    )

    top_buys = buy_candidates[:max_buys]
    top_sells = sell_candidates[:max_sells]
    for i, item in enumerate(top_buys):
        item["rank"] = i + 1
    for i, item in enumerate(top_sells):
        item["rank"] = i + 1

    avg_upside = (
        round(sum(float(x["tradeSetup"]["upsidePotentialPct"]) for x in top_buys) / len(top_buys), 1)
        if top_buys
        else None
    )
    avg_rr = (
        round(sum(float(x["tradeSetup"]["riskRewardRatio"]) for x in top_buys) / len(top_buys), 2)
        if top_buys
        else None
    )
    emerging_buys = sum(1 for x in top_buys if x.get("marketCapTier") == "Emerging <$30B")
    dual_conv_buys = sum(1 for x in top_buys if "Dual-Conviction" in (x.get("tags") or []))
    insider_confirmed_sells = sum(1 for x in top_sells if "Insider Selling" in (x.get("tags") or []))

    return {
        "asOfDate": as_of_date,
        "quarterLabel": latest_quarter_label,
        "methodologySummary": (
            "Unified High-Upside Buy & Sell Engine fusing Elite-50 13F accumulation/exits, "
            "live Form 4 insider buying & selling, Schedule 13D activist catalysts, SEC XBRL "
            "growth/FCF quality, GARP valuation multiples (P/S, P/FCF, Rule of 40), and "
            "point-in-time Relative Strength vs. QQQ with ATR/support trade setups."
        ),
        "summaryStats": {
            "totalBuyCandidates": len(buy_candidates),
            "totalSellCandidates": len(sell_candidates),
            "topBuysCount": len(top_buys),
            "topSellsCount": len(top_sells),
            "avgEstUpsidePct": avg_upside,
            "avgRiskRewardRatio": avg_rr,
            "emergingBuysCount": emerging_buys,
            "dualConvictionBuysCount": dual_conv_buys,
            "insiderConfirmedSellsCount": insider_confirmed_sells,
        },
        "topBuys": top_buys,
        "topSells": top_sells,
    }
