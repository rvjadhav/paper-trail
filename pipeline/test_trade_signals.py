"""
Unit tests for High-Upside Trade Signals, GARP Valuation, Strictly PIT Technicals,
Form 4 / 13D Actionability Integration, Ideal Portfolio High-Upside Specialist Tilt,
and the Out-of-Sample Signal Cohort Backtester.
"""

from __future__ import annotations

import unittest
from datetime import date, timedelta

import numpy as np

from build_data import compute_actionability_matrix, compute_ideal_portfolio_weights
from signal_backtest import run_signal_cohort_backtest
from trade_signals import (
    build_trade_ideas_desk,
    build_trade_setup_plan,
    compute_catalyst_adjustment,
    compute_pit_technical_metrics,
    compute_valuation_metrics,
)


def _gen_dates(start_iso: str, n: int) -> list[str]:
    d = date.fromisoformat(start_iso)
    out: list[str] = []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


class TestTradeSignalsAndBacktest(unittest.TestCase):
    def test_valuation_garp_vs_extreme_multiple(self) -> None:
        cheap_growth = compute_valuation_metrics(
            30_000_000_000.0,
            {
                "revenueTtmUsd": 10_000_000_000.0,
                "revenueGrowthYoYPct": 62.0,
                "operatingMarginPct": 24.0,
                "fcfMarginPct": 22.0,
                "shareDilutionYoYPct": 0.5,
            },
        )
        nosebleed = compute_valuation_metrics(
            450_000_000_000.0,
            {
                "revenueTtmUsd": 7_500_000_000.0,
                "revenueGrowthYoYPct": 30.0,
                "operatingMarginPct": 15.0,
                "fcfMarginPct": 18.0,
                "shareDilutionYoYPct": 4.0,
            },
        )
        self.assertAlmostEqual(cheap_growth["priceToSales"], 3.0, places=1)
        self.assertGreater(cheap_growth["valuationScore"], 80.0)
        self.assertEqual(cheap_growth["valuationLabel"], "Deep Value Growth")
        self.assertGreater(cheap_growth["valuationAdj"], 3.0)

        self.assertAlmostEqual(nosebleed["priceToSales"], 60.0, places=1)
        self.assertLess(nosebleed["valuationScore"], 28.0)
        self.assertEqual(nosebleed["valuationLabel"], "Extreme Multiple")
        self.assertLess(nosebleed["valuationAdj"], -2.5)

    def test_pit_technicals_strict_causality_and_stages(self) -> None:
        cal = _gen_dates("2024-01-02", 300)
        qqq = np.linspace(100.0, 118.0, 300)
        # Winner trends smoothly upward (+70%), then crashes after ref_idx=220 (must NOT leak!)
        win_arr = np.linspace(50.0, 92.0, 300)
        win_arr[221:] = 20.0
        # Loser breaks down below 200-DMA
        lose_arr = np.concatenate([np.linspace(100.0, 102.0, 150), np.linspace(102.0, 62.0, 150)])

        tech_win = compute_pit_technical_metrics((win_arr, 0, 299), qqq, ref_idx=220, cal_dates=cal)
        tech_lose = compute_pit_technical_metrics((lose_arr, 0, 299), qqq, ref_idx=220, cal_dates=cal)

        self.assertEqual(tech_win["trendStage"], "Leading Uptrend")
        self.assertGreater(tech_win["rs3mVsQqqPct"], 5.0)
        self.assertGreater(tech_win["technicalScore"], 70.0)

        self.assertEqual(tech_lose["trendStage"], "Structural Breakdown")
        self.assertLess(tech_lose["distSma200Pct"], -10.0)
        self.assertLess(tech_lose["rs3mVsQqqPct"], -10.0)

    def test_actionability_form4_insider_sell_cap_and_pullback_summary_fix(self) -> None:
        # 1. APH-style contradiction: strong 13F inflows & XBRL, but $158M Form 4 CLUSTER_SELL & Elite net selling
        res_sell_cap = compute_actionability_matrix(
            new_count=11,
            added_count=26,
            trimmed_count=19,
            exited_count=6,
            elite_buyers_count=0,
            elite_sellers_count=4,
            elite_holders_count=5,
            total_value_usd=800_000_000.0,
            net_est_flow_usd=260_000_000.0,
            pct_vs_quarter_vwap=-3.1,
            fundamentals={
                "revenueGrowthYoYPct": 57.6,
                "operatingMarginPct": 27.7,
                "fcfMarginPct": 15.5,
                "shareDilutionYoYPct": 0.7,
            },
            form4_summary={
                "insiderSignalLabel": "CLUSTER_SELL",
                "discretionarySellValueUsd": 158_400_000.0,
                "distinctSellersCount": 4,
            },
        )
        self.assertNotEqual(res_sell_cap["verdict"], "STRONG ACCUMULATE")
        self.assertIn(res_sell_cap["verdict"], ("DISTRIBUTION WARNING", "HOLD"))
        self.assertLess(res_sell_cap["catalystAdj"], -8.0)

        # 2. CLS-style deep pullback (-31.7% vs Q-VWAP) must NOT falsely say "extended price"
        res_pullback = compute_actionability_matrix(
            new_count=12,
            added_count=8,
            trimmed_count=2,
            exited_count=0,
            elite_buyers_count=6,
            elite_sellers_count=0,
            elite_holders_count=8,
            total_value_usd=500_000_000.0,
            net_est_flow_usd=240_000_000.0,
            pct_vs_quarter_vwap=-31.7,
            fundamentals={
                "revenueGrowthYoYPct": 61.6,
                "operatingMarginPct": 14.0,
                "fcfMarginPct": 10.0,
                "shareDilutionYoYPct": 1.0,
            },
        )
        self.assertNotIn("extended", res_pullback["summary"].lower())
        self.assertIn("deep below", res_pullback["summary"].lower())

        # 3. Form 4 CLUSTER_BUY + 13D activist boosts score cleanly
        cat_adj, notes, heavy_sell = compute_catalyst_adjustment(
            {"insiderSignalLabel": "CLUSTER_BUY", "totalBuyValueUsd": 2_500_000.0, "distinctBuyersCount": 3, "cSuiteBuyersCount": 1},
            [{"isActivist": True, "item4Category": "Strategic Review / M&A", "stakeStatus": "Active"}],
        )
        self.assertFalse(heavy_sell)
        self.assertGreaterEqual(cat_adj, 11.0)
        self.assertGreaterEqual(len(notes), 2)

    def test_trade_ideas_desk_separates_high_upside_buys_and_sells(self) -> None:
        builders = {
            "GEM": {
                "ticker": "GEM",
                "name": "High Upside Semi Co",
                "sector": "Technology",
                "industry": "Semiconductors",
                "isTechTmt": True,
                "holders": [
                    {"cik": "0000000001", "fundName": "Alpha Tech", "fundTier": "Elite 50", "weightPct": 6.5, "status": "NEW"},
                    {"cik": "0000000002", "fundName": "Beta Growth", "fundTier": "Elite 50", "weightPct": 4.2, "status": "ADDED"},
                ],
                "recentMoves": [],
                "totalValueUsd": 420_000_000.0,
                "netEstFlowUsd": 180_000_000.0,
                "weights": [6.5, 4.2],
                "eliteHoldersCount": 2,
                "eliteBuyersCount": 2,
                "eliteSellersCount": 0,
                "newCount": 3,
                "addedCount": 4,
                "trimmedCount": 0,
                "exitedCount": 0,
            },
            "DUMP": {
                "ticker": "DUMP",
                "name": "Distributing Legacy Corp",
                "sector": "Technology",
                "industry": "Software",
                "isTechTmt": True,
                "holders": [
                    {"cik": "0000000001", "fundName": "Alpha Tech", "fundTier": "Elite 50", "weightPct": 1.2, "status": "TRIMMED"},
                ],
                "recentMoves": [
                    {"cik": "0000000002", "fundName": "Beta Growth", "fundTier": "Elite 50", "action": "EXITED", "estFlowUsd": -95_000_000.0, "prevBookPct": 3.5, "currBookPct": 0.0},
                ],
                "totalValueUsd": 120_000_000.0,
                "netEstFlowUsd": -145_000_000.0,
                "weights": [1.2],
                "eliteHoldersCount": 1,
                "eliteBuyersCount": 0,
                "eliteSellersCount": 3,
                "newCount": 0,
                "addedCount": 0,
                "trimmedCount": 4,
                "exitedCount": 4,
            },
        }
        enrichment = {
            "GEM": {
                "priceUsd": 48.50,
                "stockTtmPct": 38.0,
                "marketCapUsd": 12_000_000_000.0,
                "marketCapTier": "Emerging <$30B",
                "estQuarterVwap": 49.0,
                "quarterLow": 42.0,
                "quarterHigh": 54.0,
                "pctVsQuarterVwap": -1.0,
                "entryZoneStatus": "Near Q-Avg",
                "alphaDecayStatus": "LAG_ADVANTAGE",
                "fundamentals": {
                    "revenueTtmUsd": 3_000_000_000.0,
                    "revenueGrowthYoYPct": 58.0,
                    "operatingMarginPct": 22.0,
                    "fcfMarginPct": 20.0,
                    "shareDilutionYoYPct": 0.8,
                },
                "valuation": compute_valuation_metrics(
                    12_000_000_000.0,
                    {"revenueTtmUsd": 3_000_000_000.0, "revenueGrowthYoYPct": 58.0, "operatingMarginPct": 22.0, "fcfMarginPct": 20.0},
                ),
                "technicals": {
                    "rs3mVsQqqPct": 14.5,
                    "rs6mVsQqqPct": 22.0,
                    "distSma50Pct": 4.0,
                    "distSma200Pct": 12.0,
                    "sma50Usd": 46.6,
                    "sma200Usd": 43.3,
                    "high52wUsd": 56.0,
                    "low52wUsd": 30.0,
                    "atr14Pct": 3.4,
                    "trendStage": "Leading Uptrend",
                    "technicalScore": 84.0,
                },
                "actionability": {
                    "score": 88.5,
                    "verdict": "STRONG ACCUMULATE",
                    "pillars": {"flowImpulse": 22.0, "priceDiscipline": 22.0, "xbrlQuality": 21.5, "thesisPersistence": 18.0},
                    "thesisPersistence": {"consecutiveNetBuyQuarters": 2, "consecutiveNetSellQuarters": 0},
                },
                "insiderActivity": {"insiderSignalLabel": "CLUSTER_BUY", "totalBuyValueUsd": 3_200_000.0},
                "convergenceSignal": {"tier": "DUAL_CONVICTION_PRIME"},
            },
            "DUMP": {
                "priceUsd": 22.00,
                "stockTtmPct": -32.0,
                "marketCapUsd": 8_000_000_000.0,
                "marketCapTier": "Emerging <$30B",
                "estQuarterVwap": 29.0,
                "quarterLow": 21.0,
                "quarterHigh": 34.0,
                "pctVsQuarterVwap": -24.1,
                "entryZoneStatus": "Discount to Q-Avg",
                "alphaDecayStatus": "NEUTRAL",
                "fundamentals": {
                    "revenueTtmUsd": 1_200_000_000.0,
                    "revenueGrowthYoYPct": -6.0,
                    "operatingMarginPct": -14.0,
                    "fcfMarginPct": -18.0,
                    "shareDilutionYoYPct": 9.5,
                },
                "valuation": compute_valuation_metrics(
                    8_000_000_000.0,
                    {"revenueTtmUsd": 1_200_000_000.0, "revenueGrowthYoYPct": -6.0, "operatingMarginPct": -14.0, "fcfMarginPct": -18.0, "shareDilutionYoYPct": 9.5},
                ),
                "technicals": {
                    "rs3mVsQqqPct": -22.0,
                    "rs6mVsQqqPct": -31.0,
                    "distSma50Pct": -11.0,
                    "distSma200Pct": -21.0,
                    "sma50Usd": 24.7,
                    "sma200Usd": 27.8,
                    "high52wUsd": 38.0,
                    "low52wUsd": 19.5,
                    "atr14Pct": 4.2,
                    "trendStage": "Structural Breakdown",
                    "technicalScore": 18.0,
                },
                "actionability": {
                    "score": 26.5,
                    "verdict": "EXIT SIGNAL",
                    "pillars": {"flowImpulse": 4.5, "priceDiscipline": 10.0, "xbrlQuality": 5.0, "thesisPersistence": 7.0},
                    "thesisPersistence": {"consecutiveNetBuyQuarters": 0, "consecutiveNetSellQuarters": 3, "netSellQuartersLast4": 3},
                },
                "insiderActivity": {"insiderSignalLabel": "CLUSTER_SELL", "discretionarySellValueUsd": 28_000_000.0},
                "convergenceSignal": None,
            },
        }
        desk = build_trade_ideas_desk(
            all_dossier_builders=builders,
            enrichment_by_ticker=enrichment,
            fund_skill_by_cik={"0000000001": 90.0, "0000000002": 85.0},
            alerts_by_ticker={},
            as_of_date="2026-12-23",
            latest_quarter_label="2026 Q3",
            classify_sub_sector_fn=lambda s, i, t: i or s,
        )
        self.assertEqual([x["ticker"] for x in desk["topBuys"]], ["GEM"])
        self.assertEqual([x["ticker"] for x in desk["topSells"]], ["DUMP"])
        self.assertGreater(desk["topBuys"][0]["tradeSetup"]["riskRewardRatio"], 2.0)
        self.assertLess(desk["topBuys"][0]["tradeSetup"]["downsideRiskPct"], 0.0)
        self.assertEqual(desk["topSells"][0]["exitCategory"], "Institutional + Insider Distribution")

    def test_signal_cohort_backtest_computes_forward_alpha_and_spread(self) -> None:
        cal = _gen_dates("2022-01-03", 650)
        qqq = np.linspace(100.0, 130.0, 650)
        win_px = np.linspace(20.0, 65.0, 650)
        lose_px = np.linspace(80.0, 35.0, 650)
        flat_px = np.linspace(50.0, 58.0, 650)
        aligned_prices = {
            "WIN1": (win_px, 0, 649),
            "WIN2": (win_px * 1.1, 0, 649),
            "LOSE1": (lose_px, 0, 649),
            "LOSE2": (lose_px * 0.9, 0, 649),
            "CORE1": (flat_px, 0, 649),
            "CORE2": (flat_px * 1.05, 0, 649),
            "CORE3": (flat_px * 0.95, 0, 649),
        }
        quarters = ["2022-03-31", "2022-06-30", "2022-09-30", "2022-12-31", "2023-03-31"]
        ciks = [f"{i:010d}" for i in range(1, 11)]
        snaps_by_cik = {}
        navs_by_cik = {}
        for idx, cik in enumerate(ciks):
            navs_by_cik[cik] = np.linspace(100.0, 140.0 + idx * 3.0, 650)
            snaps_by_cik[cik] = [
                {
                    "reportDate": "2022-03-31",
                    "effDate": "2022-05-15",
                    "eqAum": 500_000_000.0,
                    "techPct": 85.0,
                    "posCount": 6,
                    "effN": 5.5,
                    "maxSingle": 25.0,
                    "weights": {"LOSE1": 0.20, "LOSE2": 0.18, "CORE1": 0.20, "CORE2": 0.22, "CORE3": 0.20},
                    "shares": {"LOSE1": 1000.0, "LOSE2": 1000.0, "CORE1": 1000.0, "CORE2": 1000.0, "CORE3": 1000.0},
                },
                {
                    "reportDate": "2022-06-30",
                    "effDate": "2022-08-14",
                    "eqAum": 520_000_000.0,
                    "techPct": 88.0,
                    "posCount": 5,
                    "effN": 5.0,
                    "maxSingle": 24.0,
                    "weights": {"WIN1": 0.24, "WIN2": 0.22, "CORE1": 0.18, "CORE2": 0.18, "CORE3": 0.18},
                    "shares": {"WIN1": 2000.0, "WIN2": 2000.0, "CORE1": 1000.0, "CORE2": 1000.0, "CORE3": 1000.0},
                },
            ]
        bt = run_signal_cohort_backtest(
            all_quarters=quarters,
            all_bt_ciks=ciks,
            snaps_by_cik=snaps_by_cik,
            navs_by_cik=navs_by_cik,
            cal_dates=cal,
            as_of_date=cal[-1],
            aligned_prices=aligned_prices,
            qqq_nav=qqq,
            ticker_is_tech={t: True for t in aligned_prices},
            min_quarter_date="2022-06-30",
        )
        self.assertEqual(bt["executionMode"], "filing_lag")
        by_id = {c["id"]: c for c in bt["cohorts"]}
        self.assertGreater(by_id["highUpsideBuys"]["horizons"]["6M"]["avgAlphaVsQqqPct"], 0.0)
        self.assertLess(by_id["highConvictionSells"]["horizons"]["6M"]["avgAlphaVsQqqPct"], 0.0)
        self.assertGreater(bt["longShortSpreadPct"]["6M"], 15.0)
        self.assertGreaterEqual(len(bt["quarterlyCurves"]), 2)

    def test_ideal_portfolio_high_upside_excludes_distribution_warning(self) -> None:
        cal = _gen_dates("2025-01-02", 260)
        qqq = np.linspace(100.0, 115.0, 260)
        aligned_prices = {
            "DIST": (np.linspace(100.0, 92.0, 260), 0, 259),
            "GROW": (np.linspace(50.0, 72.0, 260), 0, 259),
            "CORE": (np.linspace(80.0, 96.0, 260), 0, 259),
        }
        funds = [
            {
                "cik": f"{i:010d}",
                "name": f"Fund {i}",
                "metrics": {"filing_lag": {"skillScore": 85.0}},
                "holdings": [
                    {"securityType": "EQUITY", "cusip": "111", "ticker": "DIST", "name": "Dist", "sector": "Technology", "industry": "Software", "isTechTmt": True, "weightPct": 8.0, "valueUsd": 80_000_000, "status": "TRIMMED"},
                    {"securityType": "EQUITY", "cusip": "222", "ticker": "GROW", "name": "Grow", "sector": "Technology", "industry": "Semiconductors", "isTechTmt": True, "weightPct": 6.0, "valueUsd": 60_000_000, "status": "NEW"},
                    {"securityType": "EQUITY", "cusip": "333", "ticker": "CORE", "name": "Core", "sector": "Technology", "industry": "Hardware", "isTechTmt": True, "weightPct": 5.0, "valueUsd": 50_000_000, "status": "ADDED"},
                ],
            }
            for i in range(1, 5)
        ]
        fund_navs = {f["cik"]: np.linspace(100.0, 130.0, 260) for f in funds}
        cusip_meta = {
            "111": {"ticker": "DIST", "name": "Dist", "sector": "Technology", "industry": "Software", "isTechTmt": True},
            "222": {"ticker": "GROW", "name": "Grow", "sector": "Technology", "industry": "Semiconductors", "isTechTmt": True},
            "333": {"ticker": "CORE", "name": "Core", "sector": "Technology", "industry": "Hardware", "isTechTmt": True},
        }
        win_idx = {"YTD": 0, "TTM": 0, "18M": 0, "2Y": 0, "3Y": 0, "5Y": 0}
        w_hu, _, _ = compute_ideal_portfolio_weights(
            funds,
            mode="filing_lag",
            cusip_meta=cusip_meta,
            fund_navs_mode=fund_navs,
            cal_dates=cal,
            win_indices=win_idx,
            max_names=2,
            cap_pct=60.0,
            aligned_prices=aligned_prices,
            n_dates=260,
            actionability_by_ticker={
                "DIST": {"verdict": "DISTRIBUTION WARNING", "score": 45.0},
                "GROW": {"verdict": "STRONG ACCUMULATE", "score": 86.0},
                "CORE": {"verdict": "ACCUMULATE ON DIP", "score": 72.0},
            },
            risk_style="high_upside",
            qqq_nav=qqq,
        )
        self.assertNotIn("DIST", w_hu)
        self.assertIn("GROW", w_hu)


if __name__ == "__main__":
    unittest.main()
