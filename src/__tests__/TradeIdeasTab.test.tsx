import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import type { SignalBacktestData, StockIndexEntry, TradeIdeasData } from '../types/data';
import { TradeIdeasTab } from '../components/TradeIdeasTab';
import { resolveActionabilityMatrix } from '../utils/convictionMatrix';

function makeMockTradeIdeas(): TradeIdeasData {
  return {
    asOfDate: '2026-12-23',
    quarterLabel: '2026 Q3',
    methodologySummary: 'Unified High-Upside Buy & Sell Engine',
    summaryStats: {
      totalBuyCandidates: 48,
      totalSellCandidates: 22,
      topBuysCount: 2,
      topSellsCount: 1,
      avgEstUpsidePct: 54.5,
      avgRiskRewardRatio: 3.4,
      emergingBuysCount: 1,
      dualConvictionBuysCount: 1,
      insiderConfirmedSellsCount: 1,
    },
    topBuys: [
      {
        rank: 1,
        ticker: 'GEM',
        name: 'High Upside Semi Co',
        sector: 'Technology',
        subSector: 'Semiconductors',
        isTechTmt: true,
        side: 'BUY',
        tradeScore: 91.2,
        actionabilityScore: 86.4,
        actionVerdict: 'STRONG ACCUMULATE',
        priceUsd: 48.5,
        stockTtmPct: 44.2,
        marketCapUsd: 12_000_000_000,
        marketCapTier: 'Emerging <$30B',
        estQuarterVwap: 49.2,
        pctVsQuarterVwap: -1.4,
        entryZoneStatus: 'Near Q-Avg',
        holderCount: 14,
        eliteHoldersCount: 5,
        eliteBuyersCount: 4,
        eliteSellersCount: 0,
        newCount: 3,
        addedCount: 4,
        trimmedCount: 0,
        exitedCount: 0,
        netEstFlowUsd: 210_000_000,
        maxFundWeightPct: 6.4,
        avgFundWeightPct: 3.1,
        fundamentals: {
          revenueTtmUsd: 3_000_000_000,
          revenueGrowthYoYPct: 62.5,
          operatingMarginPct: 24.0,
          fcfMarginPct: 21.5,
          rdIntensityPct: 16.0,
          shareDilutionYoYPct: 0.6,
        },
        valuation: {
          priceToSales: 4.0,
          priceToFcf: 18.6,
          ruleOf40: 84.0,
          garpRatio: 21.0,
          valuationScore: 91.0,
          valuationLabel: 'Deep Value Growth',
        },
        technicals: {
          rs1mVsQqqPct: 6.2,
          rs3mVsQqqPct: 18.4,
          rs6mVsQqqPct: 29.1,
          distSma50Pct: 5.1,
          distSma200Pct: 14.2,
          sma50Above200: true,
          pctFrom52wHigh: -4.2,
          high52wUsd: 50.6,
          low52wUsd: 28.0,
          sma50Usd: 46.1,
          sma200Usd: 42.5,
          atr14Pct: 3.5,
          trendStage: 'Leading Uptrend',
          technicalScore: 86.0,
        },
        insiderSignalLabel: 'CLUSTER_BUY',
        insiderBuyValueUsd: 3_500_000,
        insiderSellValueUsd: null,
        convergenceTier: 'DUAL_CONVICTION_PRIME',
        has13DActivist: false,
        tags: ['Emerging Asymmetric', 'Dual-Conviction', 'GARP Compounder'],
        reasons: ['Smart money accumulating: +7 buys (3 new, 4 Elite)', 'Form 4 Cluster Buy: $3.5M'],
        tradeSetup: {
          side: 'BUY',
          entryLowUsd: 46.8,
          entryHighUsd: 49.9,
          invalidationStopUsd: 41.2,
          downsideRiskPct: -15.1,
          targetLowUsd: 68.0,
          targetMidUsd: 80.5,
          targetHighUsd: 95.0,
          upsidePotentialPct: 66.0,
          upsideRangePct: [47.5, 84.5],
          riskRewardRatio: 4.37,
          atr14Pct: 3.5,
          setupNote: 'Model-estimated 12M upside +66%',
        },
        topFunds: [
          { cik: '0000000001', fundName: 'Alpha Tech Partners', fundTier: 'Elite 50', weightPct: 6.4, action: 'NEW' },
        ],
      },
      {
        rank: 2,
        ticker: 'MEGA',
        name: 'Mega Cloud Compounder',
        sector: 'Technology',
        subSector: 'Enterprise Software',
        isTechTmt: true,
        side: 'BUY',
        tradeScore: 79.0,
        actionabilityScore: 76.0,
        actionVerdict: 'ACCUMULATE ON DIP',
        priceUsd: 210.0,
        stockTtmPct: 24.0,
        marketCapUsd: 600_000_000_000,
        marketCapTier: 'Mega >$200B',
        estQuarterVwap: 222.0,
        pctVsQuarterVwap: -5.4,
        entryZoneStatus: 'Discount to Q-Avg',
        holderCount: 60,
        eliteHoldersCount: 18,
        eliteBuyersCount: 6,
        eliteSellersCount: 1,
        newCount: 2,
        addedCount: 9,
        trimmedCount: 2,
        exitedCount: 0,
        netEstFlowUsd: 900_000_000,
        maxFundWeightPct: 7.5,
        avgFundWeightPct: 4.2,
        fundamentals: {
          revenueTtmUsd: 80_000_000_000,
          revenueGrowthYoYPct: 24.0,
          operatingMarginPct: 35.0,
          fcfMarginPct: 30.0,
          rdIntensityPct: 14.0,
          shareDilutionYoYPct: -1.1,
        },
        valuation: {
          priceToSales: 7.5,
          priceToFcf: 25.0,
          ruleOf40: 54.0,
          garpRatio: 7.2,
          valuationScore: 70.0,
          valuationLabel: 'Attractive GARP',
        },
        technicals: {
          rs1mVsQqqPct: 1.5,
          rs3mVsQqqPct: 3.1,
          rs6mVsQqqPct: 8.0,
          distSma50Pct: -2.0,
          distSma200Pct: 6.0,
          sma50Above200: true,
          pctFrom52wHigh: -8.0,
          high52wUsd: 228.0,
          low52wUsd: 165.0,
          sma50Usd: 214.0,
          sma200Usd: 198.0,
          atr14Pct: 2.1,
          trendStage: 'Constructive Pullback',
          technicalScore: 68.0,
        },
        insiderSignalLabel: null,
        insiderBuyValueUsd: null,
        insiderSellValueUsd: null,
        convergenceTier: null,
        has13DActivist: false,
        tags: ['Pullback Value', 'GARP Compounder'],
        reasons: ['Elite accumulation near Q-VWAP discount'],
        tradeSetup: {
          side: 'BUY',
          entryLowUsd: 204.0,
          entryHighUsd: 216.0,
          invalidationStopUsd: 189.0,
          downsideRiskPct: -10.0,
          targetLowUsd: 260.0,
          targetMidUsd: 299.0,
          targetHighUsd: 335.0,
          upsidePotentialPct: 43.0,
          upsideRangePct: [31.0, 55.0],
          riskRewardRatio: 4.3,
          atr14Pct: 2.1,
          setupNote: 'Model-estimated 12M upside +43%',
        },
        topFunds: [],
      },
    ],
    topSells: [
      {
        rank: 1,
        ticker: 'DUMP',
        name: 'Distributing Legacy Corp',
        sector: 'Technology',
        subSector: 'Enterprise Software',
        isTechTmt: true,
        side: 'SELL',
        tradeScore: 84.5,
        exitCategory: 'Institutional + Insider Distribution',
        actionabilityScore: 28.0,
        actionVerdict: 'EXIT SIGNAL',
        priceUsd: 22.0,
        stockTtmPct: -30.0,
        marketCapUsd: 8_000_000_000,
        marketCapTier: 'Emerging <$30B',
        estQuarterVwap: 28.5,
        pctVsQuarterVwap: -22.8,
        entryZoneStatus: 'Discount to Q-Avg',
        holderCount: 8,
        eliteHoldersCount: 1,
        eliteBuyersCount: 0,
        eliteSellersCount: 4,
        newCount: 0,
        addedCount: 0,
        trimmedCount: 5,
        exitedCount: 4,
        netEstFlowUsd: -160_000_000,
        maxFundWeightPct: 1.5,
        avgFundWeightPct: 0.9,
        fundamentals: null,
        valuation: null,
        technicals: {
          rs1mVsQqqPct: -8.0,
          rs3mVsQqqPct: -21.0,
          rs6mVsQqqPct: -34.0,
          distSma50Pct: -12.0,
          distSma200Pct: -24.0,
          sma50Above200: false,
          pctFrom52wHigh: -45.0,
          high52wUsd: 40.0,
          low52wUsd: 19.0,
          sma50Usd: 25.0,
          sma200Usd: 29.0,
          atr14Pct: 4.5,
          trendStage: 'Structural Breakdown',
          technicalScore: 16.0,
        },
        insiderSignalLabel: 'CLUSTER_SELL',
        insiderBuyValueUsd: null,
        insiderSellValueUsd: 35_000_000,
        convergenceTier: null,
        has13DActivist: false,
        tags: ['Institutional + Insider Distribution', 'Insider Selling', 'Broken Trend'],
        reasons: ['Heavy 13F distribution: -9 sellers (4 full exits)', 'Form 4 Cluster Sell: $35.0M'],
        tradeSetup: {
          side: 'SELL',
          exitCategory: 'Institutional + Insider Distribution',
          reclaimInvalidationUsd: 25.8,
          reclaimInvalidationPct: 17.3,
          supportFloorUsd: 14.5,
          downsideVulnerabilityPct: -34.0,
          atr14Pct: 4.5,
          setupNote: 'Est. -34% downside risk to $14.50 support',
        },
        topFunds: [
          { cik: '0000000002', fundName: 'Beta Growth Fund', fundTier: 'Elite 50', weightPct: 3.1, action: 'EXITED' },
        ],
      },
    ],
  };
}

function makeMockSignalBacktest(): SignalBacktestData {
  return {
    executionMode: 'filing_lag',
    txCostRoundTripBps: 20,
    methodologyNote: 'Strictly point-in-time 45-day lag replay.',
    longShortSpreadPct: { '3M': 4.8, '6M': 11.4, '12M': 24.6 },
    quarterlyCurves: [],
    cohorts: [
      {
        id: 'highUpsideBuys',
        label: 'High-Upside Buys (Top 15)',
        side: 'BUY',
        description: 'Fresh Elite accumulation + RS leaders',
        horizons: {
          '3M': { sampleCount: 150, quartersEvaluated: 14, avgReturnPct: 7.4, medianReturnPct: 6.1, qqqAvgReturnPct: 4.2, avgAlphaVsQqqPct: 3.2, hitRatePct: 58.0, topQuartileUpsidePct: 19.5, avgMaxDrawdownPct: -11.2 },
          '6M': { sampleCount: 140, quartersEvaluated: 13, avgReturnPct: 17.1, medianReturnPct: 14.2, qqqAvgReturnPct: 9.8, avgAlphaVsQqqPct: 7.3, hitRatePct: 61.4, topQuartileUpsidePct: 38.4, avgMaxDrawdownPct: -15.4 },
          '12M': { sampleCount: 120, quartersEvaluated: 11, avgReturnPct: 36.2, medianReturnPct: 29.8, qqqAvgReturnPct: 20.1, avgAlphaVsQqqPct: 16.1, hitRatePct: 64.2, topQuartileUpsidePct: 68.5, avgMaxDrawdownPct: -21.0 },
        },
      },
      {
        id: 'highConvictionSells',
        label: 'High-Conviction Sells / Exits',
        side: 'SELL',
        description: 'Multi-fund Elite exits + weak RS',
        horizons: {
          '3M': { sampleCount: 130, quartersEvaluated: 14, avgReturnPct: 2.6, medianReturnPct: 1.0, qqqAvgReturnPct: 4.2, avgAlphaVsQqqPct: -1.6, hitRatePct: 56.2, topQuartileUpsidePct: -11.4, avgMaxDrawdownPct: -15.8 },
          '6M': { sampleCount: 120, quartersEvaluated: 13, avgReturnPct: 5.7, medianReturnPct: 2.5, qqqAvgReturnPct: 9.8, avgAlphaVsQqqPct: -4.1, hitRatePct: 59.1, topQuartileUpsidePct: -18.2, avgMaxDrawdownPct: -21.5 },
          '12M': { sampleCount: 100, quartersEvaluated: 11, avgReturnPct: 11.6, medianReturnPct: 6.0, qqqAvgReturnPct: 20.1, avgAlphaVsQqqPct: -8.5, hitRatePct: 63.0, topQuartileUpsidePct: -24.0, avgMaxDrawdownPct: -29.2 },
        },
      },
    ],
  };
}

describe('TradeIdeasTab and Canonical Actionability', () => {
  it('renders High-Upside Buys, filters Emerging, switches to Sells, expands Signal Backtest cohorts, and triggers callbacks', () => {
    const onSelectStock = vi.fn();
    const onSelectFund = vi.fn();

    render(
      <TradeIdeasTab
        tradeIdeas={makeMockTradeIdeas()}
        signalBacktest={makeMockSignalBacktest()}
        onSelectStock={onSelectStock}
        onSelectFund={onSelectFund}
      />
    );

    // Verified out-of-sample proof bar renders 12M stats
    expect(screen.getByText(/Verified 45-Day Lag Out-of-Sample Signal Proof/i)).toBeInTheDocument();
    expect(screen.getByText('+24.6%')).toBeInTheDocument();
    expect(screen.getByText('GEM')).toBeInTheDocument();
    expect(screen.getByText('MEGA')).toBeInTheDocument();

    // Expand full 5-cohort backtest table
    fireEvent.click(screen.getByRole('button', { name: /All 5 Cohorts/i }));
    expect(screen.getByText('High-Upside Buys (Top 15)')).toBeInTheDocument();
    expect(screen.getByText('High-Conviction Sells / Exits')).toBeInTheDocument();

    // Filter Emerging <$30B removes MEGA
    fireEvent.click(screen.getByRole('button', { name: 'Emerging <$30B' }));
    expect(screen.getByText('GEM')).toBeInTheDocument();
    expect(screen.queryByText('MEGA')).not.toBeInTheDocument();

    // Click stock opens StockDetailDrawer
    fireEvent.click(screen.getByRole('button', { name: /GEM/i }));
    expect(onSelectStock).toHaveBeenCalledWith('GEM');

    // Click fund pill opens FundDetailDrawer
    fireEvent.click(screen.getByRole('button', { name: /Alpha Tech Partners/i }));
    expect(onSelectFund).toHaveBeenCalledWith('0000000001');

    // Switch to High-Conviction Sells
    fireEvent.click(screen.getByRole('button', { name: /High-Conviction Sells/i }));
    expect(screen.getByText('DUMP')).toBeInTheDocument();
    expect(screen.getByText('-34% ($15)')).toBeInTheDocument();
  });

  it('uses canonical Python-emitted StockIndexEntry pillars directly without client-side drift', () => {
    const entry: StockIndexEntry = {
      ticker: 'APH',
      name: 'Amphenol Corp',
      sector: 'Technology',
      subSector: 'Hardware',
      shard: 0,
      priceUsd: 78,
      marketCapTier: 'Large $30B-$200B',
      holderCount: 100,
      eliteHoldersCount: 5,
      signalVerdict: 'Held Across Funds',
      entryZoneStatus: 'Near Q-Avg',
      pctVsQuarterVwap: -3.1,
      actionabilityScore: 67.2,
      actionVerdict: 'HOLD',
      actionPillars: {
        flowImpulse: 15.8,
        priceDiscipline: 23.9,
        xbrlQuality: 20.4,
        thesisPersistence: 18.1,
      },
      actionCatalystAdj: -11.0,
      actionValuationAdj: 0,
    };
    const resolved = resolveActionabilityMatrix(entry);
    expect(resolved.score).toBe(67.2);
    expect(resolved.verdict).toBe('HOLD');
    expect(resolved.pillars.flowImpulse).toBe(15.8);
    expect(resolved.catalystAdj).toBe(-11.0);
  });
});
