import { useMemo, useState, type FC } from 'react';
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  BarChart3,
  ChevronDown,
  ChevronUp,
  Download,
  Flame,
  Search,
  ShieldAlert,
  Sparkles,
  Target,
  TrendingDown,
  TrendingUp,
} from 'lucide-react';
import type {
  SignalBacktestData,
  TradeIdeaEntry,
  TradeIdeasData,
} from '../types/data';
import {
  actionVerdictChipClass,
  actionVerdictShortLabel,
  convergenceTierChipClass,
  convergenceTierLabel,
  downloadCsv,
  formatPct,
  formatSignedPct,
  formatSignedUsd,
  formatUsdCompact,
  insiderSignalChipClass,
  insiderSignalLabelText,
  returnClass,
} from '../utils/format';

interface TradeIdeasTabProps {
  tradeIdeas?: TradeIdeasData;
  signalBacktest?: SignalBacktestData;
  onSelectStock: (ticker: string) => void;
  onSelectFund: (cik: string) => void;
}

type DeskSide = 'BUY' | 'SELL';
type BuyFilter = 'ALL' | 'EMERGING' | 'DUAL' | 'PULLBACK' | 'GARP' | 'RS_LEADER';
type SellFilter = 'ALL' | 'INSIDER_INST' | 'BROKEN_TREND' | 'FUNDAMENTAL' | 'TAKE_PROFIT';
type IdeaSortKey = 'tradeScore' | 'upsideOrRisk' | 'rr' | 'rs3m' | 'revYoY' | 'actionScore';
type BtHorizon = '3M' | '6M' | '12M';

function valuationBadgeClass(label: string | null | undefined): string {
  if (label === 'Deep Value Growth' || label === 'Attractive GARP') return 'chip-pos';
  if (label === 'Extreme Multiple') return 'chip-neg';
  if (label === 'Rich Multiple') return 'chip-warn';
  return 'chip-neutral';
}

function trendBadgeClass(stage: string | null | undefined): string {
  if (stage === 'Leading Uptrend') return 'chip-pos';
  if (stage === 'Constructive Pullback') return 'chip-tech';
  if (stage === 'Structural Breakdown') return 'chip-neg';
  if (stage === 'Extended Breakout') return 'chip-warn';
  return 'chip-neutral';
}

export const TradeIdeasTab: FC<TradeIdeasTabProps> = ({
  tradeIdeas,
  signalBacktest,
  onSelectStock,
  onSelectFund,
}) => {
  const [side, setSide] = useState<DeskSide>('BUY');
  const [buyFilter, setBuyFilter] = useState<BuyFilter>('ALL');
  const [sellFilter, setSellFilter] = useState<SellFilter>('ALL');
  const [sortBy, setSortBy] = useState<IdeaSortKey>('tradeScore');
  const [search, setSearch] = useState('');
  const [btHorizon, setBtHorizon] = useState<BtHorizon>('12M');
  const [showBacktestTable, setShowBacktestTable] = useState(false);

  const topBuys = useMemo(() => tradeIdeas?.topBuys ?? [], [tradeIdeas?.topBuys]);
  const topSells = useMemo(() => tradeIdeas?.topSells ?? [], [tradeIdeas?.topSells]);

  const filteredItems = useMemo<TradeIdeaEntry[]>(() => {
    const base = side === 'BUY' ? topBuys : topSells;
    const q = search.trim().toLowerCase();

    const filtered = base.filter((item) => {
      if (q) {
        const matchText =
          item.ticker.toLowerCase().includes(q) ||
          item.name.toLowerCase().includes(q) ||
          item.subSector.toLowerCase().includes(q) ||
          item.tags.some((t) => t.toLowerCase().includes(q));
        if (!matchText) return false;
      }
      if (side === 'BUY') {
        if (buyFilter === 'EMERGING') return item.marketCapTier === 'Emerging <$30B';
        if (buyFilter === 'DUAL') {
          return item.tags.includes('Dual-Conviction') || item.has13DActivist || Boolean(item.insiderBuyValueUsd);
        }
        if (buyFilter === 'PULLBACK') {
          return item.tags.includes('Pullback Value') || (item.pctVsQuarterVwap != null && item.pctVsQuarterVwap <= 2);
        }
        if (buyFilter === 'GARP') {
          return (
            item.valuation?.valuationLabel === 'Deep Value Growth' ||
            item.valuation?.valuationLabel === 'Attractive GARP'
          );
        }
        if (buyFilter === 'RS_LEADER') {
          return (
            item.technicals?.trendStage === 'Leading Uptrend' ||
            (item.technicals?.rs3mVsQqqPct != null && item.technicals.rs3mVsQqqPct >= 5)
          );
        }
      } else {
        if (sellFilter === 'INSIDER_INST') {
          return item.exitCategory === 'Institutional + Insider Distribution' || item.tags.includes('Insider Selling');
        }
        if (sellFilter === 'BROKEN_TREND') {
          return item.exitCategory === 'Broken Trend Exit' || item.technicals?.trendStage === 'Structural Breakdown';
        }
        if (sellFilter === 'FUNDAMENTAL') {
          return item.exitCategory === 'Fundamental + Smart-Money Breakdown';
        }
        if (sellFilter === 'TAKE_PROFIT') {
          return item.exitCategory === 'Extended Take-Profit Trim' || item.tags.includes('FOMO Trap');
        }
      }
      return true;
    });

    return [...filtered].sort((a, b) => {
      if (sortBy === 'upsideOrRisk') {
        const av =
          side === 'BUY'
            ? (a.tradeSetup.upsidePotentialPct ?? -999)
            : Math.abs(a.tradeSetup.downsideVulnerabilityPct ?? 0);
        const bv =
          side === 'BUY'
            ? (b.tradeSetup.upsidePotentialPct ?? -999)
            : Math.abs(b.tradeSetup.downsideVulnerabilityPct ?? 0);
        return bv - av;
      }
      if (sortBy === 'rr') {
        return (b.tradeSetup.riskRewardRatio ?? -1) - (a.tradeSetup.riskRewardRatio ?? -1);
      }
      if (sortBy === 'rs3m') {
        const av = a.technicals?.rs3mVsQqqPct ?? -999;
        const bv = b.technicals?.rs3mVsQqqPct ?? -999;
        return side === 'BUY' ? bv - av : av - bv;
      }
      if (sortBy === 'revYoY') {
        return (b.fundamentals?.revenueGrowthYoYPct ?? -999) - (a.fundamentals?.revenueGrowthYoYPct ?? -999);
      }
      if (sortBy === 'actionScore') {
        return side === 'BUY'
          ? b.actionabilityScore - a.actionabilityScore
          : a.actionabilityScore - b.actionabilityScore;
      }
      return b.tradeScore - a.tradeScore;
    });
  }, [side, topBuys, topSells, search, buyFilter, sellFilter, sortBy]);

  const huCohort = useMemo(
    () => signalBacktest?.cohorts.find((c) => c.id === 'highUpsideBuys') ?? null,
    [signalBacktest]
  );
  const sellCohort = useMemo(
    () => signalBacktest?.cohorts.find((c) => c.id === 'highConvictionSells') ?? null,
    [signalBacktest]
  );
  const huStats = huCohort?.horizons[btHorizon] ?? null;
  const sellStats = sellCohort?.horizons[btHorizon] ?? null;
  const lsSpread = signalBacktest?.longShortSpreadPct?.[btHorizon] ?? null;

  const handleExport = () => {
    downloadCsv(
      `paper-trail-trade-ideas-${side.toLowerCase()}-${tradeIdeas?.asOfDate ?? 'latest'}.csv`,
      [
        'Rank',
        'Side',
        'Ticker',
        'Company',
        'Sub-Sector',
        'Market Cap Tier',
        'Trade Score (/100)',
        'Action Verdict',
        'Actionability (/100)',
        'Price (USD)',
        'Entry / Floor (USD)',
        'Stop / Invalidation (USD)',
        'Est. 12M Upside or Risk (%)',
        'R:R Ratio',
        'P/S',
        'P/FCF',
        'Rule of 40',
        'Valuation',
        'Rev YoY (%)',
        'FCF Margin (%)',
        '3M RS vs QQQ (%)',
        'Trend Stage',
        'vs Q-VWAP (%)',
        'Elite Buyers',
        'Elite Sellers',
        'Net Est Flow (USD)',
        'Form 4 Signal',
        'Catalyst Tags',
        'Reasons',
      ],
      filteredItems.map((item) => [
        item.rank,
        item.side,
        item.ticker,
        item.name,
        item.subSector,
        item.marketCapTier ?? '',
        item.tradeScore,
        item.actionVerdict,
        item.actionabilityScore,
        item.priceUsd ?? '',
        item.side === 'BUY'
          ? `${item.tradeSetup.entryLowUsd ?? ''}-${item.tradeSetup.entryHighUsd ?? ''}`
          : (item.tradeSetup.supportFloorUsd ?? ''),
        item.side === 'BUY'
          ? (item.tradeSetup.invalidationStopUsd ?? '')
          : (item.tradeSetup.reclaimInvalidationUsd ?? ''),
        item.side === 'BUY'
          ? (item.tradeSetup.upsidePotentialPct ?? '')
          : (item.tradeSetup.downsideVulnerabilityPct ?? ''),
        item.tradeSetup.riskRewardRatio ?? '',
        item.valuation?.priceToSales ?? '',
        item.valuation?.priceToFcf ?? '',
        item.valuation?.ruleOf40 ?? '',
        item.valuation?.valuationLabel ?? '',
        item.fundamentals?.revenueGrowthYoYPct ?? '',
        item.fundamentals?.fcfMarginPct ?? '',
        item.technicals?.rs3mVsQqqPct ?? '',
        item.technicals?.trendStage ?? '',
        item.pctVsQuarterVwap ?? '',
        item.eliteBuyersCount,
        item.eliteSellersCount,
        item.netEstFlowUsd,
        item.insiderSignalLabel ?? '',
        item.tags.join('; '),
        item.reasons.join(' | '),
      ])
    );
  };

  if (!tradeIdeas || (topBuys.length === 0 && topSells.length === 0)) {
    return (
      <section aria-label="High-Upside Trade Ideas Desk">
        <div className="panel" style={{ padding: '2rem', textAlign: 'center' }}>
          <h2 style={{ marginTop: 0 }}>High-Upside Buy &amp; Sell Trade Desk</h2>
          <p style={{ color: 'var(--text-secondary)', maxWidth: 620, margin: '0.5rem auto 0' }}>
            Trade Ideas data is populated automatically on the next SEC EDGAR &amp; market data build.
            Use the Holdings Screener or Ideal Portfolio tabs in the meantime.
          </p>
        </div>
      </section>
    );
  }

  const stats = tradeIdeas.summaryStats;

  return (
    <section aria-label="High-Upside Trade Ideas Desk">
      {/* Header Toolbar */}
      <div className="section-toolbar">
        <div className="section-title-group">
          <h2>High-Upside Buy &amp; Sell Trade Desk</h2>
          <p>{tradeIdeas.methodologySummary}</p>
        </div>

        <div className="controls-row">
          <div className="segmented-group" role="group" aria-label="Trade desk side">
            <button
              type="button"
              id="ideas-side-buy"
              className={`seg-btn ${side === 'BUY' ? 'active' : ''}`}
              onClick={() => setSide('BUY')}
            >
              <TrendingUp size={14} style={{ verticalAlign: '-2px', marginRight: 5 }} />
              High-Upside Buys ({topBuys.length})
            </button>
            <button
              type="button"
              id="ideas-side-sell"
              className={`seg-btn ${side === 'SELL' ? 'active' : ''}`}
              onClick={() => setSide('SELL')}
            >
              <TrendingDown size={14} style={{ verticalAlign: '-2px', marginRight: 5 }} />
              High-Conviction Sells ({topSells.length})
            </button>
          </div>

          <button type="button" className="action-btn" onClick={handleExport}>
            <Download size={14} /> Export CSV
          </button>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="kpi-grid" style={{ marginBottom: '1.1rem' }}>
        <div className="kpi-card">
          <div className="kpi-label">Avg Model 12M Upside (Top Buys)</div>
          <div className="kpi-val pos mono">
            {stats.avgEstUpsidePct != null ? `+${stats.avgEstUpsidePct.toFixed(1)}%` : '—'}
          </div>
          <div className="kpi-sub">
            {stats.emergingBuysCount} Emerging &lt;$30B · {stats.dualConvictionBuysCount} Dual-Conviction
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Avg Asymmetric Risk / Reward</div>
          <div className="kpi-val mono">
            {stats.avgRiskRewardRatio != null ? `${stats.avgRiskRewardRatio.toFixed(2)}x` : '—'}
          </div>
          <div className="kpi-sub">ATR &amp; support-anchored stops on every buy setup</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Insider-Confirmed Sell Alerts</div>
          <div className="kpi-val neg mono">{stats.insiderConfirmedSellsCount}</div>
          <div className="kpi-sub">
            Of {stats.topSellsCount} high-conviction exits ({stats.totalSellCandidates} flagged)
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Out-of-Sample Buy–Sell Spread ({btHorizon})</div>
          <div className={`kpi-val mono ${lsSpread != null ? returnClass(lsSpread) : ''}`}>
            {lsSpread != null ? formatSignedPct(lsSpread) : '—'}
          </div>
          <div className="kpi-sub">
            45-day filing-lag PIT backtest ({signalBacktest?.txCostRoundTripBps ?? 20} bps cost)
          </div>
        </div>
      </div>

      {/* Verified Out-of-Sample Signal Proof Strip */}
      {signalBacktest && huStats && (
        <div
          className="panel"
          style={{
            padding: '0.95rem 1.2rem',
            marginBottom: '1.15rem',
            borderColor: 'var(--accent-border-soft)',
          }}
        >
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: '0.75rem',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', flexWrap: 'wrap' }}>
              <BarChart3 size={16} color="var(--accent-primary)" />
              <strong style={{ fontSize: '0.92rem' }}>
                Verified 45-Day Lag Out-of-Sample Signal Proof
              </strong>
              <span className="chip chip-tech" style={{ fontSize: '0.68rem' }}>
                Zero Look-Ahead · {huStats.quartersEvaluated} Quarters · {huStats.sampleCount} Picks
              </span>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', flexWrap: 'wrap' }}>
              <div className="segmented-group" role="group" aria-label="Backtest forward horizon">
                {(['3M', '6M', '12M'] as const).map((h) => (
                  <button
                    key={h}
                    type="button"
                    className={`seg-btn ${btHorizon === h ? 'active' : ''}`}
                    onClick={() => setBtHorizon(h)}
                    style={{ padding: '0.24rem 0.6rem', fontSize: '0.74rem' }}
                  >
                    {h} Fwd
                  </button>
                ))}
              </div>
              <button
                type="button"
                id="toggle-signal-backtest-table"
                className="action-btn"
                onClick={() => setShowBacktestTable((v) => !v)}
                style={{ fontSize: '0.76rem', padding: '0.32rem 0.65rem' }}
              >
                {showBacktestTable ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                {showBacktestTable ? 'Hide Cohort Breakdown' : 'All 5 Cohorts'}
              </button>
            </div>
          </div>

          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
              gap: '0.75rem',
              marginTop: '0.8rem',
            }}
          >
            <div className="mini-stat-box">
              <div className="mini-stat-label">High-Upside Buys Avg ({btHorizon})</div>
              <div className={`mini-stat-val mono ${returnClass(huStats.avgReturnPct)}`}>
                {formatSignedPct(huStats.avgReturnPct)}
              </div>
              <div className="mini-stat-sub">
                vs QQQ {formatSignedPct(huStats.qqqAvgReturnPct)}
              </div>
            </div>
            <div className="mini-stat-box">
              <div className="mini-stat-label">Avg Alpha vs. QQQ</div>
              <div className={`mini-stat-val mono ${returnClass(huStats.avgAlphaVsQqqPct)}`}>
                {formatSignedPct(huStats.avgAlphaVsQqqPct)}
              </div>
              <div className="mini-stat-sub">
                Beat QQQ {huStats.hitRatePct != null ? `${huStats.hitRatePct.toFixed(1)}%` : '—'} of picks
              </div>
            </div>
            <div className="mini-stat-box">
              <div className="mini-stat-label">Top-Quartile Upside (75th Pct)</div>
              <div className="mini-stat-val pos mono">
                {formatSignedPct(huStats.topQuartileUpsidePct)}
              </div>
              <div className="mini-stat-sub">Asymmetric right-tail payoff</div>
            </div>
            <div className="mini-stat-box">
              <div className="mini-stat-label">Sell Alerts Avg Alpha ({btHorizon})</div>
              <div className={`mini-stat-val mono ${sellStats?.avgAlphaVsQqqPct != null && sellStats.avgAlphaVsQqqPct < 0 ? 'pos' : 'warn'}`}>
                {formatSignedPct(sellStats?.avgAlphaVsQqqPct)}
              </div>
              <div className="mini-stat-sub">
                Underperformed QQQ {sellStats?.hitRatePct != null ? `${sellStats.hitRatePct.toFixed(1)}%` : '—'}
              </div>
            </div>
          </div>

          {showBacktestTable && (
            <div className="table-wrap" style={{ marginTop: '0.9rem' }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Signal Cohort</th>
                    <th>Side</th>
                    <th className="num">Samples</th>
                    <th className="num">Avg {btHorizon} Ret</th>
                    <th className="num">Alpha vs QQQ</th>
                    <th className="num">Hit Rate</th>
                    <th className="num">75th / 25th Tail</th>
                    <th className="num">Avg Max DD</th>
                  </tr>
                </thead>
                <tbody>
                  {signalBacktest.cohorts.map((cohort) => {
                    const hs = cohort.horizons[btHorizon];
                    return (
                      <tr key={cohort.id}>
                        <td>
                          <div style={{ fontWeight: 600 }}>{cohort.label}</div>
                          <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                            {cohort.description}
                          </div>
                        </td>
                        <td>
                          <span className={`chip ${cohort.side === 'BUY' ? 'chip-pos' : 'chip-neg'}`}>
                            {cohort.side}
                          </span>
                        </td>
                        <td className="num mono">{hs.sampleCount}</td>
                        <td className={`num mono ${returnClass(hs.avgReturnPct)}`}>
                          {formatSignedPct(hs.avgReturnPct)}
                        </td>
                        <td className={`num mono ${returnClass(hs.avgAlphaVsQqqPct)}`}>
                          {formatSignedPct(hs.avgAlphaVsQqqPct)}
                        </td>
                        <td className="num mono">
                          {hs.hitRatePct != null ? `${hs.hitRatePct.toFixed(1)}%` : '—'}
                        </td>
                        <td className={`num mono ${returnClass(hs.topQuartileUpsidePct)}`}>
                          {formatSignedPct(hs.topQuartileUpsidePct)}
                        </td>
                        <td className="num mono neg">
                          {formatSignedPct(hs.avgMaxDrawdownPct)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              <p style={{ fontSize: '0.73rem', color: 'var(--text-muted)', margin: '0.55rem 0 0' }}>
                {signalBacktest.methodologyNote}
              </p>
            </div>
          )}
        </div>
      )}

      {/* Filter & Search Bar */}
      <div className="panel" style={{ padding: '0.85rem 1.1rem', marginBottom: '1rem' }}>
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            gap: '0.75rem',
          }}
        >
          <div className="segmented-group" role="group" aria-label="Trade ideas filter">
            {side === 'BUY'
              ? (
                  [
                    { id: 'ALL', label: 'All High-Upside' },
                    { id: 'EMERGING', label: 'Emerging <$30B' },
                    { id: 'DUAL', label: 'Dual-Conviction' },
                    { id: 'PULLBACK', label: 'Pullback Value' },
                    { id: 'GARP', label: 'GARP Value' },
                    { id: 'RS_LEADER', label: 'RS Leaders' },
                  ] as const
                ).map((f) => (
                  <button
                    key={f.id}
                    type="button"
                    className={`seg-btn ${buyFilter === f.id ? 'active' : ''}`}
                    onClick={() => setBuyFilter(f.id)}
                  >
                    {f.label}
                  </button>
                ))
              : (
                  [
                    { id: 'ALL', label: 'All Sells' },
                    { id: 'INSIDER_INST', label: 'Inst. + Insider' },
                    { id: 'BROKEN_TREND', label: 'Broken Trend' },
                    { id: 'FUNDAMENTAL', label: 'Fundamental' },
                    { id: 'TAKE_PROFIT', label: 'Take-Profit Trim' },
                  ] as const
                ).map((f) => (
                  <button
                    key={f.id}
                    type="button"
                    className={`seg-btn ${sellFilter === f.id ? 'active' : ''}`}
                    onClick={() => setSellFilter(f.id)}
                  >
                    {f.label}
                  </button>
                ))}
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', flexWrap: 'wrap' }}>
            <div className="search-wrap" style={{ minWidth: 200 }}>
              <Search size={14} className="search-icon" />
              <input
                type="search"
                className="search-input"
                placeholder={`Filter ${side === 'BUY' ? 'buy' : 'sell'} ticker, sector...`}
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                aria-label="Filter trade ideas"
              />
            </div>

            <select
              className="select-input"
              aria-label="Sort trade ideas"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as IdeaSortKey)}
            >
              <option value="tradeScore">Sort: {side === 'BUY' ? 'Upside Score' : 'Exit Urgency'}</option>
              <option value="upsideOrRisk">
                Sort: {side === 'BUY' ? 'Est. 12M Upside %' : 'Downside Risk %'}
              </option>
              {side === 'BUY' && <option value="rr">Sort: Risk / Reward (R:R)</option>}
              <option value="rs3m">Sort: 3M RS vs QQQ</option>
              <option value="revYoY">Sort: Revenue Growth YoY</option>
              <option value="actionScore">Sort: Actionability (/100)</option>
            </select>
          </div>
        </div>
      </div>

      {/* Trade Setup Cards Grid */}
      {filteredItems.length === 0 ? (
        <div className="panel" style={{ padding: '2rem', textAlign: 'center', color: 'var(--text-secondary)' }}>
          No {side === 'BUY' ? 'buy' : 'sell'} setups match the active filter. Try resetting your filter or search query.
        </div>
      ) : (
        <div className="trade-ideas-grid">
          {filteredItems.map((item) => {
            const isBuy = item.side === 'BUY';
            const setup = item.tradeSetup;
            const val = item.valuation;
            const tech = item.technicals;
            const fund = item.fundamentals;

            return (
              <article
                key={`${item.side}-${item.ticker}`}
                className={`panel trade-idea-card ${isBuy ? 'trade-idea-buy' : 'trade-idea-sell'}`}
              >
                {/* Card Header */}
                <div className="trade-idea-head">
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
                    <span className="rank-pill mono">#{item.rank}</span>
                    <button
                      type="button"
                      className="ticker-link-btn"
                      onClick={() => onSelectStock(item.ticker)}
                      title={`Open full stock dossier for ${item.ticker}`}
                    >
                      <span className="ticker-badge">{item.ticker}</span>
                      <span className="trade-idea-company">{item.name}</span>
                      <ArrowUpRight size={13} />
                    </button>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
                    <span className={`chip ${actionVerdictChipClass(item.actionVerdict)}`}>
                      {actionVerdictShortLabel(item.actionVerdict)}
                    </span>
                    <div
                      className={`trade-score-pill mono ${isBuy ? 'pos' : 'neg'}`}
                      title={isBuy ? 'Asymmetric Upside Conviction Score (/100)' : 'Exit Urgency Score (/100)'}
                    >
                      {item.tradeScore.toFixed(1)}
                    </div>
                  </div>
                </div>

                {/* Metadata & Catalyst Tags Row */}
                <div className="trade-idea-meta-row">
                  <span>{item.subSector}</span>
                  {item.marketCapTier && <span>· {item.marketCapTier}</span>}
                  {item.priceUsd != null && (
                    <span className="mono" style={{ color: 'var(--text-primary)', fontWeight: 600 }}>
                      · ${item.priceUsd.toFixed(2)}
                    </span>
                  )}
                  {item.pctVsQuarterVwap != null && (
                    <span className={`mono ${item.pctVsQuarterVwap <= 5 ? 'pos' : 'warn'}`}>
                      ({formatSignedPct(item.pctVsQuarterVwap)} vs Q-VWAP)
                    </span>
                  )}
                </div>

                <div style={{ display: 'flex', gap: '0.3rem', flexWrap: 'wrap', marginTop: '0.45rem' }}>
                  {item.tags.map((tag) => (
                    <span
                      key={tag}
                      className={`chip ${isBuy ? 'chip-tech' : 'chip-neg'}`}
                      style={{ fontSize: '0.66rem' }}
                    >
                      {isBuy ? <Sparkles size={10} style={{ marginRight: 3 }} /> : <ShieldAlert size={10} style={{ marginRight: 3 }} />}
                      {tag}
                    </span>
                  ))}
                  {item.convergenceTier && (
                    <span className={`chip ${convergenceTierChipClass(item.convergenceTier)}`} style={{ fontSize: '0.66rem' }}>
                      <Flame size={10} style={{ marginRight: 2 }} />
                      {convergenceTierLabel(item.convergenceTier)}
                    </span>
                  )}
                  {item.insiderSignalLabel && item.insiderSignalLabel !== 'NONE' && (
                    <span className={`chip ${insiderSignalChipClass(item.insiderSignalLabel)}`} style={{ fontSize: '0.66rem' }}>
                      {insiderSignalLabelText(item.insiderSignalLabel)}
                      {item.insiderBuyValueUsd
                        ? ` · ${formatUsdCompact(item.insiderBuyValueUsd)}`
                        : item.insiderSellValueUsd
                          ? ` · ${formatUsdCompact(item.insiderSellValueUsd)}`
                          : ''}
                    </span>
                  )}
                </div>

                {/* Quantified Trade Setup Box */}
                <div className="trade-setup-strip">
                  {isBuy ? (
                    <>
                      <div className="setup-metric">
                        <span className="setup-lbl">
                          <Target size={11} /> Est. 12M Upside
                        </span>
                        <span className="setup-val pos mono">
                          {setup.upsidePotentialPct != null ? `+${setup.upsidePotentialPct.toFixed(0)}%` : '—'}
                          {setup.targetMidUsd != null ? ` ($${setup.targetMidUsd.toFixed(0)})` : ''}
                        </span>
                      </div>
                      <div className="setup-metric">
                        <span className="setup-lbl">Risk / Reward</span>
                        <span className="setup-val mono" style={{ fontWeight: 700 }}>
                          {setup.riskRewardRatio != null ? `${setup.riskRewardRatio.toFixed(1)}x` : '—'}
                        </span>
                      </div>
                      <div className="setup-metric">
                        <span className="setup-lbl">Ideal Entry Zone</span>
                        <span className="setup-val mono">
                          {setup.entryLowUsd != null && setup.entryHighUsd != null
                            ? `$${setup.entryLowUsd.toFixed(2)}–$${setup.entryHighUsd.toFixed(2)}`
                            : '—'}
                        </span>
                      </div>
                      <div className="setup-metric">
                        <span className="setup-lbl">Invalidation Stop</span>
                        <span className="setup-val neg mono">
                          {setup.invalidationStopUsd != null ? `$${setup.invalidationStopUsd.toFixed(2)}` : '—'}
                          {setup.downsideRiskPct != null ? ` (${setup.downsideRiskPct.toFixed(1)}%)` : ''}
                        </span>
                      </div>
                    </>
                  ) : (
                    <>
                      <div className="setup-metric">
                        <span className="setup-lbl">
                          <AlertTriangle size={11} /> Downside Risk
                        </span>
                        <span className="setup-val neg mono">
                          {setup.downsideVulnerabilityPct != null
                            ? `${setup.downsideVulnerabilityPct.toFixed(0)}%`
                            : '—'}
                          {setup.supportFloorUsd != null ? ` ($${setup.supportFloorUsd.toFixed(0)})` : ''}
                        </span>
                      </div>
                      <div className="setup-metric">
                        <span className="setup-lbl">Reclaim Invalidation</span>
                        <span className="setup-val mono">
                          {setup.reclaimInvalidationUsd != null ? `$${setup.reclaimInvalidationUsd.toFixed(2)}` : '—'}
                          {setup.reclaimInvalidationPct != null ? ` (+${setup.reclaimInvalidationPct.toFixed(1)}%)` : ''}
                        </span>
                      </div>
                      <div className="setup-metric">
                        <span className="setup-lbl">Elite Selling</span>
                        <span className="setup-val neg mono">
                          -{item.exitedCount} exits · -{item.eliteSellersCount} Elite
                        </span>
                      </div>
                      <div className="setup-metric">
                        <span className="setup-lbl">Net Est. 13F Flow</span>
                        <span className="setup-val neg mono">
                          {formatSignedUsd(item.netEstFlowUsd)}
                        </span>
                      </div>
                    </>
                  )}
                </div>

                {/* Valuation, Fundamentals & Technicals Row */}
                <div className="trade-idea-metrics-row">
                  <div>
                    <span className="metric-k">Valuation:</span>{' '}
                    {val?.priceToSales != null ? (
                      <span className="mono">{val.priceToSales.toFixed(1)}x P/S</span>
                    ) : (
                      <span className="mono">—</span>
                    )}
                    {val?.priceToFcf != null && (
                      <span className="mono"> · {val.priceToFcf.toFixed(0)}x P/FCF</span>
                    )}
                    {val?.valuationLabel && (
                      <span
                        className={`chip ${valuationBadgeClass(val.valuationLabel)}`}
                        style={{ fontSize: '0.62rem', marginLeft: 5 }}
                      >
                        {val.valuationLabel}
                      </span>
                    )}
                  </div>
                  <div>
                    <span className="metric-k">XBRL:</span>{' '}
                    <span className="mono">
                      Rev {fund?.revenueGrowthYoYPct != null ? formatSignedPct(fund.revenueGrowthYoYPct) : '—'}
                      {fund?.fcfMarginPct != null ? ` · FCF ${formatPct(fund.fcfMarginPct)}` : ''}
                      {val?.ruleOf40 != null ? ` · R40 ${val.ruleOf40.toFixed(0)}` : ''}
                    </span>
                  </div>
                  <div>
                    <span className="metric-k">3M RS vs QQQ:</span>{' '}
                    <span className={`mono ${returnClass(tech?.rs3mVsQqqPct)}`}>
                      {formatSignedPct(tech?.rs3mVsQqqPct)}
                    </span>
                    {tech?.trendStage && (
                      <span
                        className={`chip ${trendBadgeClass(tech.trendStage)}`}
                        style={{ fontSize: '0.62rem', marginLeft: 5 }}
                      >
                        {tech.trendStage}
                      </span>
                    )}
                  </div>
                </div>

                {/* Why Now Reasons */}
                {item.reasons.length > 0 && (
                  <ul className="trade-idea-reasons">
                    {item.reasons.map((reason, idx) => (
                      <li key={idx}>
                        {isBuy ? (
                          <ArrowUpRight size={12} color="var(--pos-text)" style={{ flexShrink: 0, marginTop: 2 }} />
                        ) : (
                          <ArrowDownRight size={12} color="var(--neg-text)" style={{ flexShrink: 0, marginTop: 2 }} />
                        )}
                        <span>{reason}</span>
                      </li>
                    ))}
                  </ul>
                )}

                {/* Top Backing / Exiting Funds */}
                {item.topFunds.length > 0 && (
                  <div className="trade-idea-funds">
                    <span className="metric-k">{isBuy ? 'Top Elite Backers:' : 'Notable Sellers:'}</span>
                    {item.topFunds.slice(0, 3).map((f) => (
                      <button
                        key={f.cik}
                        type="button"
                        className="fund-pill-btn"
                        onClick={() => onSelectFund(f.cik)}
                      >
                        {f.fundName.split(',')[0]} ({f.action} · {f.weightPct.toFixed(1)}%)
                      </button>
                    ))}
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}

      <p style={{ fontSize: '0.73rem', color: 'var(--text-muted)', marginTop: '0.9rem' }}>
        Model-estimated 12M upside bands, entry zones, and ATR/support invalidation stops are quantitative research outputs
        derived from public SEC Form 13F, Form 4, Schedule 13D/13G, XBRL, and historical OHLCV data — not personalized investment advice.
      </p>
    </section>
  );
};
