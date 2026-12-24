"""
Strictly Point-in-Time Out-of-Sample Forward-Return Signal Cohort Backtester.

Replays every historical quarter (T+1 close after the SEC 45-day statutory 13F
filing deadline — zero look-ahead bias) and measures real forward performance
across 3M (63d), 6M (126d), and 12M (252d) horizons vs. QQQ for:
  - High-Upside Buys (Top 15 specialist-normalized fresh Elite buys + RS/trend)
  - Cluster Initiations (Multi-fund fresh Elite NEW positions)
  - Contrarian Specialist Bets (Concentrated 2-7 holder high-weight bets)
  - Core Accumulate (Top 25 Elite accumulation leaders)
  - High-Conviction Sells / Exits (Top 15 multi-fund Elite exits/trims + weak RS)
"""

from __future__ import annotations

import bisect
import math
import statistics
from datetime import datetime, timedelta
from typing import Any

import numpy as np

from funds_config import NON_STOCK_ETFS
from security_resolver import split_factor_between
from trade_signals import compute_pit_technical_metrics

HORIZON_DEFS: tuple[tuple[str, int], ...] = (
    ("3M", 63),
    ("6M", 126),
    ("12M", 252),
)
TX_COST_ROUNDTRIP_FRAC = 0.0020  # 10 bps each way (20 bps round-trip)


def _statutory_deadline(period_end: str) -> str:
    pe_dt = datetime.strptime(period_end, "%Y-%m-%d").date()
    dl_dt = pe_dt + timedelta(days=45)
    if dl_dt.weekday() == 5:
        dl_dt += timedelta(days=2)
    elif dl_dt.weekday() == 6:
        dl_dt += timedelta(days=1)
    return dl_dt.strftime("%Y-%m-%d")


def _idx_strictly_after(cal_dates: list[str], target_date: str) -> int | None:
    pos = bisect.bisect_right(cal_dates, target_date)
    return pos if pos < len(cal_dates) else None


def _pct_ranks_desc(pairs: list[tuple[str, float]]) -> dict[str, float]:
    n = len(pairs)
    if n <= 1:
        return {k: 1.0 for k, _ in pairs}
    ordered = sorted(pairs, key=lambda x: x[1], reverse=True)
    return {k: (n - 1 - i) / (n - 1) for i, (k, _) in enumerate(ordered)}


def _lin(val: float, x0: float, y0: float, x1: float, y1: float) -> float:
    if val <= x0:
        return y0
    if val >= x1:
        return y1
    return y0 + (y1 - y0) * ((val - x0) / (x1 - x0))


def _summarize_cohort_horizon(
    obs: list[dict[str, float]],
    is_sell_cohort: bool = False,
) -> dict[str, Any]:
    if not obs:
        return {
            "sampleCount": 0,
            "quartersEvaluated": 0,
            "avgReturnPct": None,
            "medianReturnPct": None,
            "qqqAvgReturnPct": None,
            "avgAlphaVsQqqPct": None,
            "hitRatePct": None,
            "topQuartileUpsidePct": None,
            "avgMaxDrawdownPct": None,
        }
    rets = [o["ret"] for o in obs]
    qqqs = [o["qqq"] for o in obs]
    alphas = [o["ret"] - o["qqq"] for o in obs]
    dds = [o["dd"] for o in obs]
    q_set = {o["q_idx"] for o in obs}

    if is_sell_cohort:
        # On Sell / Exit calls, a "hit" means the stock underperformed QQQ (avoided lag or fell)
        hits = sum(1 for a in alphas if a < 0.0)
        q75 = float(np.percentile(rets, 25))  # worst-quartile downside avoided
    else:
        hits = sum(1 for a in alphas if a > 0.0)
        q75 = float(np.percentile(rets, 75))  # top-quartile asymmetric upside

    return {
        "sampleCount": len(obs),
        "quartersEvaluated": len(q_set),
        "avgReturnPct": round(float(np.mean(rets)), 2),
        "medianReturnPct": round(float(np.median(rets)), 2),
        "qqqAvgReturnPct": round(float(np.mean(qqqs)), 2),
        "avgAlphaVsQqqPct": round(float(np.mean(alphas)), 2),
        "hitRatePct": round((hits / len(obs)) * 100.0, 1),
        "topQuartileUpsidePct": round(q75, 2),
        "avgMaxDrawdownPct": round(float(np.mean(dds)), 2),
    }


def run_signal_cohort_backtest(
    *,
    all_quarters: list[str],
    all_bt_ciks: list[str],
    snaps_by_cik: dict[str, list[dict[str, Any]]],
    navs_by_cik: dict[str, np.ndarray],
    cal_dates: list[str],
    as_of_date: str,
    aligned_prices: dict[str, tuple[np.ndarray, int, int]],
    qqq_nav: np.ndarray,
    ticker_is_tech: dict[str, bool],
    excluded_etfs: set[str] | frozenset[str] = NON_STOCK_ETFS,
    splits_map: dict[str, Any] | None = None,
    min_quarter_date: str = "2021-09-30",
) -> dict[str, Any]:
    """
    Replay historical 45-day filing-lag quarters and compute out-of-sample forward
    return distributions and compounded quarterly curves for every Buy & Sell cohort.
    """
    n_dates = len(cal_dates)
    cohort_meta = {
        "highUpsideBuys": {
            "id": "highUpsideBuys",
            "label": "High-Upside Buys (Top 15)",
            "side": "BUY",
            "description": "Specialist-normalized fresh Elite-50 accumulation with positive RS vs. QQQ & constructive trend.",
        },
        "clusterInitiations": {
            "id": "clusterInitiations",
            "label": "Cluster Initiations",
            "side": "BUY",
            "description": "Stocks with >=2 fresh Elite-50 NEW initiations, net buying impulse, and non-broken trend.",
        },
        "contrarianSpecialists": {
            "id": "contrarianSpecialists",
            "label": "Contrarian Specialist Bets",
            "side": "BUY",
            "description": "Concentrated 2-7 Elite holder positions (>=3% max conviction weight) with net accumulation.",
        },
        "coreAccumulate": {
            "id": "coreAccumulate",
            "label": "Core Elite Accumulate (Top 25)",
            "side": "BUY",
            "description": "Broad skill-weighted Elite-50 accumulation leaders excluding broken trends & mass exits.",
        },
        "highConvictionSells": {
            "id": "highConvictionSells",
            "label": "High-Conviction Sells / Exits",
            "side": "SELL",
            "description": "Multi-fund Elite exits & trims paired with negative net flow and weak relative strength.",
        },
    }

    obs_store: dict[str, dict[str, list[dict[str, float]]]] = {
        cid: {h: [] for h, _ in HORIZON_DEFS}
        for cid in cohort_meta
    }
    buy_curve_nav = 100.0
    sell_curve_nav = 100.0
    qqq_curve_nav = 100.0
    quarterly_curves: list[dict[str, Any]] = []
    valid_rebal_points: list[tuple[str, int, list[str], list[str]]] = []

    ortho_ranges = [(0, 252, 0.35), (252, 756, 0.40), (756, 1260, 0.25)]

    for q_idx, qd in enumerate(all_quarters):
        if qd < min_quarter_date:
            continue
        deadline_dt = _statutory_deadline(qd)
        if deadline_dt >= as_of_date:
            continue
        rebal_idx = _idx_strictly_after(cal_dates, deadline_dt)
        if rebal_idx is None or rebal_idx >= n_dates - 20:
            continue
        qd_dt = datetime.strptime(qd, "%Y-%m-%d")

        # 1. Strictly PIT Elite-50 fund selection up to deadline_dt / rebal_idx
        active_cands: list[tuple[str, dict[str, Any], dict[str, float], str, list[dict[str, Any]]]] = []
        for cik in all_bt_ciks:
            sn_list = snaps_by_cik.get(cik) or []
            avail = [s for s in sn_list if s["effDate"] <= deadline_dt]
            if not avail:
                continue
            cur_s = avail[-1]
            if (qd_dt - datetime.strptime(cur_s["reportDate"], "%Y-%m-%d")).days > 180:
                continue
            if (
                cur_s["eqAum"] < 100_000_000
                or cur_s["techPct"] < 35.0
                or cur_s["posCount"] < 5
                or cur_s["posCount"] > 250
                or cur_s["effN"] < 4.0
                or cur_s["maxSingle"] > 45.0
            ):
                continue
            recent = avail[-4:]
            if sum(s["maxSingle"] for s in recent) / len(recent) > 40.0:
                continue
            if len(avail) >= 4 and float(statistics.median(s["techPct"] for s in recent)) < 50.0:
                continue
            prev_same = [s for s in avail if s["reportDate"] < cur_s["reportDate"]]
            prev_sh = prev_same[-1]["shares"] if prev_same else {}
            prev_rd = prev_same[-1]["reportDate"] if prev_same else ""
            active_cands.append((cik, cur_s, prev_sh, prev_rd, avail))

        if len(active_cands) < 8:
            continue

        # Multi-horizon + 6M recency regime fund scoring strictly up to rebal_idx
        h_ranks: dict[int, dict[str, float]] = {}
        for h_i, (off_end, off_start, _) in enumerate(ortho_ranges):
            e_h = rebal_idx - off_end
            s_h = max(0, rebal_idx - off_start)
            if e_h <= s_h + 45:
                continue
            vals: list[tuple[str, float]] = []
            for cik, _, _, _, _ in active_cands:
                arr = navs_by_cik.get(cik)
                if arr is None or e_h >= len(arr) or math.isnan(arr[s_h]) or math.isnan(arr[e_h]) or arr[s_h] <= 0:
                    continue
                if np.any(np.isnan(arr[s_h : e_h + 1])):
                    continue
                r_h = (float(arr[e_h]) / float(arr[s_h])) - 1.0
                ann = ((1.0 + max(-0.95, r_h)) ** (252.0 / (e_h - s_h))) - 1.0
                vals.append((cik, ann))
            if vals:
                h_ranks[h_i] = _pct_ranks_desc(vals)

        scored_funds: list[tuple[str, float, dict[str, Any], dict[str, float], str, int]] = []
        s6m = max(0, rebal_idx - 126)
        q_6m_ret = (
            ((float(qqq_nav[rebal_idx]) / float(qqq_nav[s6m])) - 1.0)
            if (rebal_idx - s6m >= 60 and len(qqq_nav) > rebal_idx and qqq_nav[s6m] > 0)
            else 0.0
        )
        for cik, cur_s, prev_sh, prev_rd, avail in active_cands:
            num = 0.0
            den = 0.0
            for h_i, (_, _, hw) in enumerate(ortho_ranges):
                hr = h_ranks.get(h_i)
                if hr and cik in hr:
                    num += hw * hr[cik]
                    den += hw
            base_sc = (0.25 + 0.75 * (0.50 + min(1.0, den / 0.75) * ((num / den) - 0.50))) if den > 0 else 0.5
            # Recency regime dampener (strictly PIT trailing 6M vs QQQ)
            rec_mult = 1.0
            arr = navs_by_cik.get(cik)
            if arr is not None and rebal_idx - s6m >= 60 and len(arr) > rebal_idx:
                if not math.isnan(arr[s6m]) and not math.isnan(arr[rebal_idx]) and arr[s6m] > 0 and not np.any(np.isnan(arr[s6m : rebal_idx + 1])):
                    f_6m = (float(arr[rebal_idx]) / float(arr[s6m])) - 1.0
                    rel_6m = f_6m - q_6m_ret
                    rec_mult = _lin(rel_6m, -0.18, 0.70, 0.15, 1.15)
            scored_funds.append((cik, base_sc * rec_mult, cur_s, prev_sh, prev_rd, len({s["reportDate"] for s in avail})))

        seasoned = [x for x in scored_funds if x[5] >= 6]
        pool = seasoned if len(seasoned) >= 40 else scored_funds
        pool.sort(key=lambda x: x[1], reverse=True)
        top_elite = pool[: min(50, len(pool))]

        # 2. Aggregate PIT holdings & split-adjusted QoQ moves across Top-50 Elite funds
        stk: dict[str, dict[str, Any]] = {}
        for _, f_sc, cur_s, prev_sh, prev_rd, _ in top_elite:
            cur_sh = cur_s["shares"]
            cur_rd = cur_s["reportDate"]
            if prev_sh:
                for pt, psh in prev_sh.items():
                    if psh > 0 and cur_sh.get(pt, 0.0) <= 0 and not pt.startswith("CUSIP:") and pt not in excluded_etfs:
                        slot = stk.setdefault(pt, {"conv": 0.0, "cnt": 0, "max_w": 0.0, "new": 0, "add": 0, "trim": 0, "exit": 0})
                        slot["exit"] += 1
            for t, w_val in cur_s["weights"].items():
                if t.startswith("CUSIP:") or t in excluded_etfs or w_val <= 0:
                    continue
                pdata = aligned_prices.get(t)
                if pdata is None or pdata[1] > rebal_idx or pdata[2] <= rebal_idx + 5:
                    continue
                if math.isnan(pdata[0][rebal_idx]) or float(pdata[0][rebal_idx]) < 3.0:
                    continue
                slot = stk.setdefault(t, {"conv": 0.0, "cnt": 0, "max_w": 0.0, "new": 0, "add": 0, "trim": 0, "exit": 0})
                slot["conv"] += (f_sc ** 1.5) * math.sqrt(w_val)
                slot["cnt"] += 1
                slot["max_w"] = max(slot["max_w"], w_val * 100.0)
                if prev_sh:
                    psh = prev_sh.get(t, 0.0)
                    csh = cur_sh.get(t, 0.0)
                    if psh <= 0:
                        slot["new"] += 1
                    else:
                        sp_f, _ = split_factor_between(t, prev_rd, cur_rd, splits_map)
                        psh_adj = psh * sp_f
                        if csh >= psh_adj * 1.05:
                            slot["add"] += 1
                        elif csh <= psh_adj * 0.95:
                            slot["trim"] += 1

        # 3. Score stocks strictly at rebal_idx for each cohort
        hu_buys_scored: list[tuple[str, float]] = []
        cluster_scored: list[tuple[str, float]] = []
        contrarian_scored: list[tuple[str, float]] = []
        core_scored: list[tuple[str, float]] = []
        sells_scored: list[tuple[str, float]] = []

        for t, s in stk.items():
            pdata = aligned_prices.get(t)
            if pdata is None or pdata[1] > rebal_idx or pdata[2] <= rebal_idx + 10:
                continue
            cnt = s["cnt"]
            buys = s["new"] + s["add"]
            sells = s["trim"] + s["exit"]
            buy_imp = (1.4 * s["new"] + 1.0 * s["add"] - 0.85 * s["trim"] - 1.5 * s["exit"]) / max(1, cnt + s["exit"])
            tech = compute_pit_technical_metrics(pdata, qqq_nav, rebal_idx)
            rs3 = tech.get("rs3mVsQqqPct")
            rs6 = tech.get("rs6mVsQqqPct")
            dist200 = tech.get("distSma200Pct")
            stage = tech.get("trendStage")
            is_tech = bool(ticker_is_tech.get(t, False))

            rs_mult = _lin(rs3, -20.0, 0.72, 25.0, 1.32) if rs3 is not None else 1.0
            if dist200 is not None and dist200 < -10.0 and buy_imp <= 0.15:
                rs_mult *= 0.72

            # High-Upside Buys: specialist-normalized (reduces Mega-Cap ubiquity), fresh accumulation + RS + tech bias
            if cnt >= 2 and buy_imp > 0.05 and buys > sells and stage != "Structural Breakdown":
                spec_norm = s["conv"] / (max(1, cnt) ** 0.30)
                max_w_boost = _lin(s["max_w"], 1.0, 0.90, 7.0, 1.35)
                imp_boost = 1.0 + 0.55 * min(1.3, buy_imp)
                tech_boost = 1.0 if is_tech else 0.72
                hu_sc = spec_norm * max_w_boost * imp_boost * rs_mult * tech_boost
                hu_buys_scored.append((t, hu_sc))

            # Cluster Initiations
            if s["new"] >= 2 and buys > sells and stage != "Structural Breakdown":
                cl_sc = (s["new"] * 2.0 + s["add"] - s["trim"] - 1.5 * s["exit"]) * rs_mult * (1.0 if is_tech else 0.8)
                if cl_sc > 0:
                    cluster_scored.append((t, cl_sc))

            # Contrarian Specialist Bets
            if 2 <= cnt <= 7 and s["max_w"] >= 3.0 and buys >= sells and stage != "Structural Breakdown":
                co_sc = s["max_w"] * (1.0 + 0.4 * max(0.0, buy_imp)) * rs_mult
                contrarian_scored.append((t, co_sc))

            # Core Accumulate
            if (cnt >= 3 or s["max_w"] >= 4.5) and buy_imp >= -0.05 and s["exit"] <= max(2, cnt // 3):
                core_sc = s["conv"] * (1.0 + 0.3 * max(-0.2, min(1.0, buy_imp))) * rs_mult * (1.0 if is_tech else 0.80)
                core_scored.append((t, core_sc))

            # High-Conviction Sells / Exits
            if (s["exit"] + s["trim"]) >= 2 and sells > buys and buy_imp <= -0.15:
                weak_rs = (rs3 is not None and rs3 < -3.0) or (dist200 is not None and dist200 < -3.0)
                if weak_rs or s["exit"] >= 2:
                    rs_pen = _lin(-(rs3 or 0.0), -10.0, 0.80, 25.0, 1.35)
                    sell_sc = (1.6 * s["exit"] + 1.0 * s["trim"] - 0.8 * buys) * rs_pen * (1.2 if (dist200 is not None and dist200 < -5.0) else 1.0)
                    sells_scored.append((t, sell_sc))

        hu_buys_scored.sort(key=lambda x: x[1], reverse=True)
        cluster_scored.sort(key=lambda x: x[1], reverse=True)
        contrarian_scored.sort(key=lambda x: x[1], reverse=True)
        core_scored.sort(key=lambda x: x[1], reverse=True)
        sells_scored.sort(key=lambda x: x[1], reverse=True)

        selected_map = {
            "highUpsideBuys": [t for t, _ in hu_buys_scored[:15]],
            "clusterInitiations": [t for t, _ in cluster_scored[:15]],
            "contrarianSpecialists": [t for t, _ in contrarian_scored[:15]],
            "coreAccumulate": [t for t, _ in core_scored[:25]],
            "highConvictionSells": [t for t, _ in sells_scored[:15]],
        }
        valid_rebal_points.append((cal_dates[rebal_idx], rebal_idx, selected_map["highUpsideBuys"], selected_map["highConvictionSells"]))

        # 4. Evaluate realized forward returns across 3M / 6M / 12M
        for cid, tickers in selected_map.items():
            if not tickers:
                continue
            for h_name, h_days in HORIZON_DEFS:
                end_idx = rebal_idx + h_days
                if end_idx >= n_dates:
                    continue
                q0 = float(qqq_nav[rebal_idx])
                q1 = float(qqq_nav[end_idx])
                if math.isnan(q0) or math.isnan(q1) or q0 <= 0:
                    continue
                qqq_r_pct = ((q1 / q0) - 1.0) * 100.0
                for t in tickers:
                    pdata = aligned_prices.get(t)
                    if pdata is None:
                        continue
                    arr, fi, li = pdata
                    if rebal_idx < fi or rebal_idx > li:
                        continue
                    p0 = float(arr[rebal_idx])
                    p1 = float(arr[min(end_idx, li)])
                    if math.isnan(p0) or math.isnan(p1) or p0 <= 0:
                        continue
                    sub = arr[rebal_idx : min(end_idx, li) + 1]
                    if np.any(np.isnan(sub)):
                        continue
                    raw_ret = (p1 / p0) - 1.0
                    net_ret_pct = (raw_ret - TX_COST_ROUNDTRIP_FRAC) * 100.0
                    run_max = np.maximum.accumulate(sub)
                    max_dd_pct = float(np.min((sub / run_max) - 1.0) * 100.0)
                    obs_store[cid][h_name].append({
                        "ret": net_ret_pct,
                        "qqq": qqq_r_pct,
                        "dd": max_dd_pct,
                        "q_idx": float(q_idx),
                    })

    # 5. Compounded quarterly curve for High-Upside Buys vs High-Conviction Sells vs QQQ
    if valid_rebal_points:
        quarterly_curves.append({
            "date": valid_rebal_points[0][0],
            "highUpsideBuysNav": 100.0,
            "highConvictionSellsNav": 100.0,
            "qqqNav": 100.0,
        })
        for i_r, (_, s_idx, b_tks, s_tks) in enumerate(valid_rebal_points):
            e_idx = valid_rebal_points[i_r + 1][1] if i_r + 1 < len(valid_rebal_points) else (n_dates - 1)
            if e_idx <= s_idx + 5:
                continue

            def _basket_ret(tks: list[str]) -> float | None:
                rs: list[float] = []
                for t in tks:
                    pd = aligned_prices.get(t)
                    if pd is None:
                        continue
                    arr, fi, li = pd
                    if s_idx < fi or s_idx > li:
                        continue
                    p0 = float(arr[s_idx])
                    p1 = float(arr[min(e_idx, li)])
                    if p0 > 0 and not math.isnan(p0) and not math.isnan(p1):
                        rs.append((p1 / p0) - 1.0 - TX_COST_ROUNDTRIP_FRAC)
                return float(np.mean(rs)) if rs else None

            b_r = _basket_ret(b_tks)
            s_r = _basket_ret(s_tks)
            q_r = ((float(qqq_nav[e_idx]) / float(qqq_nav[s_idx])) - 1.0) if qqq_nav[s_idx] > 0 else 0.0
            if b_r is not None:
                buy_curve_nav *= (1.0 + b_r)
            if s_r is not None:
                sell_curve_nav *= (1.0 + s_r)
            qqq_curve_nav *= (1.0 + q_r)
            quarterly_curves.append({
                "date": cal_dates[e_idx],
                "highUpsideBuysNav": round(buy_curve_nav, 2),
                "highConvictionSellsNav": round(sell_curve_nav, 2),
                "qqqNav": round(qqq_curve_nav, 2),
            })

    cohorts_out: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    for cid, meta in cohort_meta.items():
        is_sell = meta["side"] == "SELL"
        horizons = {
            h_name: _summarize_cohort_horizon(obs_store[cid][h_name], is_sell_cohort=is_sell)
            for h_name, _ in HORIZON_DEFS
        }
        entry = {
            **meta,
            "horizons": horizons,
        }
        cohorts_out.append(entry)
        by_id[cid] = entry

    long_short_spread: dict[str, float | None] = {}
    for h_name, _ in HORIZON_DEFS:
        b_avg = by_id["highUpsideBuys"]["horizons"][h_name]["avgReturnPct"]
        s_avg = by_id["highConvictionSells"]["horizons"][h_name]["avgReturnPct"]
        long_short_spread[h_name] = round(b_avg - s_avg, 2) if (b_avg is not None and s_avg is not None) else None

    return {
        "executionMode": "filing_lag",
        "txCostRoundTripBps": round(TX_COST_ROUNDTRIP_FRAC * 10_000, 1),
        "methodologyNote": (
            "Strictly point-in-time out-of-sample simulation executed at T+1 close after each "
            "quarter's SEC 45-day 13F statutory deadline (20 bps round-trip cost, zero look-ahead)."
        ),
        "cohorts": cohorts_out,
        "longShortSpreadPct": long_short_spread,
        "quarterlyCurves": quarterly_curves,
    }
