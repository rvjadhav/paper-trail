export type ReturnWindow = 'YTD' | 'TTM' | '18M' | '2Y' | '3Y' | '5Y';
export type ReturnMode = 'quarter_end' | 'filing_lag';
export type WeightMode = 'equal' | 'aum';
export type FundTier = 'Elite 50' | 'Top 100' | 'Qualified' | 'Excluded' | 'Watchlist';
export type MarketCapTier = 'Mega >$200B' | 'Large $30B-$200B' | 'Emerging <$30B';
export type EntryZoneStatus =
  | 'Discount to Q-Avg'
  | 'Near Q-Avg'
  | 'Extended'
  | 'Chasing (+30%+)';
export type AlphaDecayStatus =
  | 'FOMO_TRAP'
  | 'LAG_ADVANTAGE'
  | 'POST_FILING_EXTENDED'
  | 'NEUTRAL';
export type ActionVerdict =
  | 'STRONG ACCUMULATE'
  | 'ACCUMULATE ON DIP'
  | 'HOLD'
  | 'DISTRIBUTION WARNING'
  | 'EXIT SIGNAL';

export interface ConvictionPillars {
  flowImpulse: number;
  priceDiscipline: number;
  xbrlQuality: number;
  thesisPersistence: number;
}

export interface ThesisPersistenceSummary {
  consecutiveNetBuyQuarters: number;
  consecutiveNetSellQuarters: number;
  netBuyQuartersLast4: number;
  netSellQuartersLast4: number;
  quartersObserved: number;
  direction: 'ACCUMULATION' | 'DISTRIBUTION' | 'MIXED';
  summary: string;
}

export interface ActionabilityMatrix {
  score: number;
  verdict: ActionVerdict;
  pillars: ConvictionPillars;
  catalystAdj?: number;
  valuationAdj?: number;
  catalystNotes?: string[];
  summary: string;
  thesisPersistence?: ThesisPersistenceSummary | null;
}

export interface WindowReturns {
  YTD: number | null;
  TTM: number | null;
  '18M': number | null;
  '2Y': number | null;
  '3Y': number | null;
  '5Y': number | null;
}

export interface FundHolding {
  cusip: string;
  ticker: string;
  name: string;
  sector: string;
  industry: string;
  isTechTmt: boolean;
  securityType: 'EQUITY' | 'CALL' | 'PUT' | 'NOTE';
  shares: number;
  valueUsd: number;
  weightPct: number;
  reportedWeightPct: number;
  qoqSharesChangePct: number | null;
  qoqWeightDeltaPct: number | null;
  estFlowUsd?: number | null;
  status: 'NEW' | 'ADDED' | 'UNCHANGED' | 'TRIMMED';
  pricePerShare: number | null;
}

export interface EquityPoint {
  date: string;
  nav: number;
}

export interface QuarterlyReturnRow {
  quarter: string;
  periodEnd: string;
  filingDate: string;
  equityAumUsd: number;
  positionCount: number;
  top10WeightPct: number;
  techTmtPct: number;
  quarterReturnPct: number | null;
  qqqQuarterReturnPct: number | null;
}

export interface FundMetrics {
  cagrPct: number | null;
  maxDrawdownPct: number | null;
  sharpeProxy: number | null;
  sortinoRatio: number | null;
  infoRatioVsQqq: number | null;
  betaVsQqq: number | null;
  alphaVsQqqPct: number | null;
  annualizedVolPct: number | null;
  battingAvgPct: number | null;
  avgTurnoverPct: number | null;
  skillScore: number | null;
  skillRank: number | null;
}

export type InsiderSignalLabel =
  | 'CLUSTER_BUY'
  | 'C_SUITE_BUY'
  | 'DIRECTOR_BUY'
  | 'SINGLE_BUY'
  | 'MIXED_SELL_HEAVY'
  | 'CLUSTER_SELL'
  | 'DISCRETIONARY_SELL'
  | 'NONE';

export interface Form4Transaction {
  accessionNumber: string;
  filingDate: string;
  transactionDate: string;
  insiderName: string;
  insiderRole: string;
  isOfficer: boolean;
  isDirector: boolean;
  isCsuite: boolean;
  isTenPercentOwner: boolean;
  shares: number;
  pricePerShare: number;
  valueUsd: number;
  is10b5Plan: boolean;
  edgarUrl: string;
}

export interface Form4InsiderSummary {
  ticker: string;
  issuerCik: string;
  lookbackDays: number;
  openMarketBuyCount: number;
  distinctBuyersCount: number;
  officerBuyersCount: number;
  cSuiteBuyersCount: number;
  directorBuyersCount: number;
  tenPctOwnerBuyersCount: number;
  totalBuyValueUsd: number;
  totalBuyShares: number;
  avgBuyPriceUsd: number | null;
  buyPriceVsQuarterVwapPct: number | null;
  latestBuyDate: string | null;
  latestFilingDate: string | null;
  non10b5Count: number;
  non10b5BuyValueUsd: number;
  discretionarySellValueUsd: number;
  totalSellValueUsd: number;
  discretionarySellCount?: number;
  distinctSellersCount?: number;
  officerSellersCount?: number;
  cSuiteSellersCount?: number;
  sellClusterDetected?: boolean;
  latestSellDate?: string | null;
  recentSellTransactions?: Form4Transaction[];
  priceUnitMismatch?: boolean;
  insiderSignalLabel: InsiderSignalLabel;
  clusterDetected: boolean;
  recentTransactions: Form4Transaction[];
}

export type ConvergenceTier =
  | 'DUAL_CONVICTION_PRIME'
  | 'ACTIVIST_13F_CONVERGENCE'
  | 'DUAL_CONVICTION_EXTENDED'
  | 'INSIDER_CLUSTER_WATCH'
  | 'ACTIVIST_13D_CATALYST';

export interface DualConvictionSignal {
  ticker: string;
  name: string;
  sector: string;
  subSector: string;
  tier: ConvergenceTier;
  convergenceScore: number;
  hasForm4Cluster: boolean;
  hasInsiderBuy: boolean;
  has13DActivist: boolean;
  has13GStake: boolean;
  has13FAccumulation: boolean;
  nearQuarterVwap: boolean;
  priceUsd: number | null;
  estQuarterVwap: number | null;
  pctVsQuarterVwap: number | null;
  actionabilityScore: number | null;
  actionVerdict: ActionVerdict | null;
  eliteBuyersCount: number;
  eliteHoldersCount: number;
  netEstFlowUsd: number | null;
  insiderBuyValueUsd: number;
  insiderBuyersCount: number;
  cSuiteBuyersCount: number;
  insiderSignalLabel: InsiderSignalLabel;
  topInsiders: string[];
  latestInsiderDate: string | null;
  activistFunds: string[];
  activistCategory: string | null;
  activistIntent: string | null;
  activistFilingDate: string | null;
  latestSignalDate: string | null;
  reasons: string[];
  headline: string;
}

export interface MidQuarterAlert {
  id: string;
  filerCik: string;
  fundName: string;
  form: string;
  isActivist: boolean;
  filingDate: string;
  accessionNumber: string;
  subjectCik: string;
  ticker: string;
  issuerName: string;
  edgarUrl: string;
  filingDocUrl?: string | null;
  percentOfClass?: number | null;
  sharesOwned?: number | null;
  stakeStatus?: string | null;
  eventDate?: string | null;
  item4Category?: string | null;
  item4Intent?: string | null;
}

export interface FundSummary {
  cik: string;
  shard: string;
  name: string;
  legalName: string;
  manager: string;
  hq: string;
  styleTag: string;
  strategySummary: string;
  source: 'Curated Core' | 'EDGAR Discovered';
  fundTier: FundTier;
  isLeaderboardEligible: boolean;
  exclusionReason: string | null;
  latestPeriod: string;
  latestQuarterLabel: string;
  isStaleQuarter?: boolean;
  latestFilingDate: string;
  equityAumUsd: number;
  totalReportedUsd: number;
  equityPositionCount: number;
  totalPositionCount: number;
  top10WeightPct: number;
  effectivePositions: number;
  techTmtPct: number;
  etfSharePct: number;
  quartersTracked: number;
  returns: {
    quarter_end: WindowReturns;
    filing_lag: WindowReturns;
  };
  metrics: {
    quarter_end: FundMetrics;
    filing_lag: FundMetrics;
  };
  topHoldingsPreview: Array<{
    ticker: string;
    name: string;
    weightPct: number;
  }>;
  sectorBreakdown: Array<{
    sector: string;
    weightPct: number;
  }>;
  searchableTickers: string[];
  edgarUrl: string;
}

export interface FundShardDetail {
  cik: string;
  holdings: FundHolding[];
  equityCurve: {
    quarter_end: EquityPoint[];
    filing_lag: EquityPoint[];
  };
  quarterlyHistory: QuarterlyReturnRow[];
  midQuarterAlerts: MidQuarterAlert[];
}

export interface RankedWindowEntry {
  rank: number;
  skillRank: number;
  cik: string;
  returnPct: number;
  skillScore: number | null;
}

export interface StockFundamentals {
  revenueTtmUsd: number | null;
  revenueGrowthYoYPct: number | null;
  operatingMarginPct: number | null;
  fcfMarginPct: number | null;
  rdIntensityPct: number | null;
  shareDilutionYoYPct: number | null;
}

export interface StockHolderDetail {
  cik: string;
  fundName: string;
  fundTier: FundTier;
  weightPct: number;
  valueUsd: number;
  status: 'NEW' | 'ADDED' | 'UNCHANGED' | 'TRIMMED';
  qoqSharesChangePct: number | null;
  rankedWindows: ReturnWindow[];
}

export interface ConsensusHolding {
  rank: number;
  ticker: string;
  cusip: string;
  name: string;
  sector: string;
  industry: string;
  subSector: string;
  isTechTmt: boolean;
  priceUsd: number | null;
  stockYtdPct: number | null;
  stockTtmPct: number | null;
  holderCount: number;
  totalRankedFundsPool: number;
  equalAggregateWeightPct: number;
  avgHolderWeightPct: number;
  aumAggregateWeightPct: number;
  totalValueUsd: number;
  netBuyers: number;
  netTrimmers: number;
  holders: StockHolderDetail[];
  summaryText: string;
  marketCapUsd?: number | null;
  marketCapTier?: MarketCapTier | null;
  estQuarterVwap?: number | null;
  pctVsQuarterVwap?: number | null;
  entryZoneStatus?: EntryZoneStatus | null;
  fundamentals?: StockFundamentals | null;
  consensusFilingDate?: string | null;
  filingDatePriceUsd?: number | null;
  qVwapToFilingPct?: number | null;
  filingToTodayPct?: number | null;
  avgEliteHoldingQuarters?: number | null;
  eliteBuyersCount?: number;
  eliteSellersCount?: number;
  alphaDecayStatus?: AlphaDecayStatus | null;
  alphaDecayReason?: string | null;
  actionability?: ActionabilityMatrix | null;
  actionabilityScore?: number | null;
  actionVerdict?: ActionVerdict | null;
}

export interface SignalScreenerEntry {
  ticker: string;
  name: string;
  sector: string;
  subSector: string;
  isTechTmt: boolean;
  priceUsd: number | null;
  stockTtmPct: number | null;
  holderCount: number;
  eliteHoldersCount: number;
  totalValueUsd: number;
  avgWeightPct: number;
  maxWeightPct: number;
  newCount: number;
  eliteNewCount: number;
  addedCount: number;
  trimmedCount: number;
  exitedCount: number;
  netDeltaUsd: number;
  netEstFlowUsd?: number;
  movers: Array<{
    cik: string;
    fundName: string;
    fundTier: FundTier;
    action: 'NEW' | 'ADDED' | 'TRIMMED' | 'EXITED';
    currBookPct: number;
    prevBookPct: number;
    valueDeltaUsd: number;
    estFlowUsd?: number;
    sharesDeltaPct: number | null;
  }>;
  topBackers: Array<{
    cik: string;
    fundName: string;
    fundTier: FundTier;
    weightPct: number;
    status: 'NEW' | 'ADDED' | 'UNCHANGED' | 'TRIMMED';
  }>;
  marketCapUsd?: number | null;
  marketCapTier?: MarketCapTier | null;
  estQuarterVwap?: number | null;
  pctVsQuarterVwap?: number | null;
  entryZoneStatus?: EntryZoneStatus | null;
  fundamentals?: StockFundamentals | null;
  consensusFilingDate?: string | null;
  filingDatePriceUsd?: number | null;
  qVwapToFilingPct?: number | null;
  filingToTodayPct?: number | null;
  avgEliteHoldingQuarters?: number | null;
  eliteBuyersCount?: number;
  eliteSellersCount?: number;
  alphaDecayStatus?: AlphaDecayStatus | null;
  alphaDecayReason?: string | null;
  actionability?: ActionabilityMatrix | null;
  actionabilityScore?: number | null;
  actionVerdict?: ActionVerdict | null;
}

export interface SignalScreenerData {
  quarterLabel: string;
  clusterInitiations: SignalScreenerEntry[];
  heavyAdds: SignalScreenerEntry[];
  smartMoneyExits: SignalScreenerEntry[];
  contrarianBets: SignalScreenerEntry[];
}

export interface IdealPortfolioPosition {
  rank: number;
  ticker: string;
  cusip: string;
  name: string;
  sector: string;
  subSector: string;
  industry: string;
  isTechTmt: boolean;
  rawScore: number;
  inflectionScore: number;
  highUpsideScore?: number;
  highUpsideInflectionScore?: number;
  downsideVolPct?: number | null;
  fundamentalQualityScore?: number | null;
  qualityOverrideActive?: boolean;
  idealWeightPct: number;
  convictionScore: number;
  holderCount: number;
  netNew: number;
  netAdd: number;
  netTrim: number;
  netExit?: number;
  avgFundWeightPct: number;
  maxFundWeightPct: number;
  topHolderName: string;
  rationaleTag:
    | 'Core Consensus'
    | 'Top-Decile Alpha'
    | 'High-Conviction Specialist'
    | 'Active Accumulation';
  topBackers: Array<{
    cik: string;
    fundName: string;
    weightPct: number;
    status: string;
  }>;
  stockTtmPct: number | null;
  priceUsd: number | null;
  marketCapUsd?: number | null;
  marketCapTier?: MarketCapTier | null;
  estQuarterVwap?: number | null;
  pctVsQuarterVwap?: number | null;
  entryZoneStatus?: EntryZoneStatus | null;
  fundamentals?: StockFundamentals | null;
  consensusFilingDate?: string | null;
  filingDatePriceUsd?: number | null;
  qVwapToFilingPct?: number | null;
  filingToTodayPct?: number | null;
  avgEliteHoldingQuarters?: number | null;
  eliteBuyersCount?: number;
  eliteSellersCount?: number;
  alphaDecayStatus?: AlphaDecayStatus | null;
  alphaDecayReason?: string | null;
  actionability?: ActionabilityMatrix | null;
  actionabilityScore?: number | null;
  actionVerdict?: ActionVerdict | null;
}

export interface IdealPortfolioBacktestMode {
  returns: WindowReturns;
  cagrPct: number | null;
  maxDrawdownPct: number | null;
  sharpeProxy: number | null;
  sortinoRatio: number | null;
  infoRatioVsQqq: number | null;
  curve: EquityPoint[];
}

export interface IdealPortfolioData {
  positionCount: number;
  maxPositionCapPct: number;
  maxSubSectorCapPct?: number;
  defaultRiskStyle?: 'balanced' | 'high_upside';
  rankedFundsCount: number;
  effectivePositions: number;
  top10WeightPct: number;
  methodologySummary: string;
  sectorBreakdown: Array<{
    sector: string;
    weightPct: number;
    stockCount: number;
  }>;
  positions: IdealPortfolioPosition[];
  candidatePool: IdealPortfolioPosition[];
  backtest: {
    quarter_end: IdealPortfolioBacktestMode;
    filing_lag: IdealPortfolioBacktestMode;
  };
  backtestHighUpside?: {
    quarter_end: IdealPortfolioBacktestMode;
    filing_lag: IdealPortfolioBacktestMode;
  };
}

export type SecurityType = 'EQUITY' | 'CALL' | 'PUT' | 'NOTE';
export type MoveAction = 'NEW' | 'ADDED' | 'TRIMMED' | 'UNCHANGED' | 'EXITED';

export interface PositionMoveItem {
  cusip: string;
  ticker: string;
  name: string;
  sector: string;
  industry?: string;
  securityType: SecurityType;
  action: MoveAction;
  prevShares: number;
  currShares: number;
  sharesDelta: number;
  sharesDeltaPct: number | null;
  prevValueUsd: number;
  currValueUsd: number;
  valueDeltaUsd: number;
  estFlowUsd?: number;
  prevBookPct: number;
  currBookPct: number;
  bookDeltaPct: number;
  valuationShiftType: 'MARKDOWN' | 'MARKUP' | null;
  tagNote: string | null;
}

export interface HedgeLegSummary {
  ticker: string;
  name: string;
  securityType: 'PUT' | 'CALL';
  action: MoveAction;
  prevShares: number;
  currShares: number;
  prevValueUsd: number;
  currValueUsd: number;
  prevBookPct: number;
  currBookPct: number;
  sharesDeltaPct: number | null;
}

export interface InstrumentShiftSignal {
  ticker: string;
  name: string;
  shiftType:
    | 'COMMON_TO_CALL'
    | 'CALL_TO_COMMON'
    | 'MULTI_LEG_SURGE'
    | 'MULTI_LEG_CUT'
    | 'NEW_HEDGE'
    | 'HEDGE_SURGE'
    | 'CALL_EXIT';
  label: string;
  detail: string;
  prevTotalUsd: number;
  currTotalUsd: number;
  currBookPct: number;
}

export interface FundUpdateSummary {
  cik: string;
  shard: string;
  fundName: string;
  legalName: string;
  manager: string;
  styleTag: string;
  source: 'Curated Core' | 'EDGAR Discovered';
  fundTier: FundTier;
  form: string;
  amendmentType: string;
  inRankings: boolean;
  isRankedTop100AnyWindow: boolean;
  rankedWindows: ReturnWindow[];

  quarterLabel: string;
  periodEnd: string;
  prevQuarterLabel: string;
  prevPeriodEnd: string;
  filingDate: string;
  originalFilingDate: string;
  latestAmendmentDate: string;
  prevFilingDate: string;
  statutoryDeadline: string;
  daysBeforeDeadline: number;
  deadlineBadge: 'Deadline Day' | 'Early Filer' | 'Amended / Post-Deadline';
  accessionNumber: string;
  filingUrl: string;
  edgarUrl: string;

  currTotalReportedUsd: number;
  prevTotalReportedUsd: number;
  totalValueDeltaUsd: number;
  totalValueDeltaPct: number | null;
  currEquityAumUsd: number;
  prevEquityAumUsd: number;
  currPositionCount: number;
  prevPositionCount: number;

  currEquityBookPct: number;
  prevEquityBookPct: number;
  currCallUsd: number;
  prevCallUsd: number;
  currCallBookPct: number;
  prevCallBookPct: number;
  currPutUsd: number;
  prevPutUsd: number;
  currPutBookPct: number;
  prevPutBookPct: number;
  putBookDeltaPct: number;
  hasSignificantHedge: boolean;

  newCount: number;
  addedCount: number;
  trimmedCount: number;
  exitedCount: number;
  unchangedCount: number;
  grossActivityUsd: number;
  activityRatioPct: number;

  narrativeHeadline: string;
  narrativeLead: string;
  narrativeFocusNotes: string[];
  narrativeHedgeAndStructure: string | null;
  narrativeOtherMoves: string | null;

  putLegs: HedgeLegSummary[];
  callLegs: HedgeLegSummary[];
  instrumentShifts: InstrumentShiftSignal[];
  valuationShifts: PositionMoveItem[];

  topNew: PositionMoveItem[];
  topAdded: PositionMoveItem[];
  topTrimmed: PositionMoveItem[];
  topExited: PositionMoveItem[];
}

export interface UpdateShardDetail {
  cik: string;
  allMoves: PositionMoveItem[];
}

export interface FundShardPayload {
  funds: Record<string, FundShardDetail>;
  updates: Record<string, UpdateShardDetail>;
}

export interface ConsensusMoveSummary {
  ticker: string;
  name: string;
  sector: string;
  fundCount: number;
  totalCurrValueUsd: number;
  totalDeltaUsd: number;
  totalEstFlowUsd?: number;
  funds: Array<{
    cik: string;
    fundName: string;
    action: 'NEW' | 'ADDED' | 'TRIMMED' | 'EXITED';
    securityType: SecurityType;
    currBookPct: number;
    prevBookPct: number;
    valueDeltaUsd: number;
    estFlowUsd?: number;
    sharesDeltaPct: number | null;
  }>;
}

export interface UpdatesOverview {
  latestQuarterLabel: string;
  latestQuarterPeriodEnd: string;
  totalUpdateCards: number;
  latestQuarterFilersCount: number;
  totalEligibleFundsCount: number;
  deadlineDayFilersCount: number;
  fundsWithPutHedgesCount: number;
  totalPutNotionalUsd: number;
  totalCallNotionalUsd: number;
  totalLatestBookUsd: number;
  dualConvictionCount?: number;
  form4ClusterCount?: number;
  consensusNewInitiations: ConsensusMoveSummary[];
  consensusHeavyAdds: ConsensusMoveSummary[];
  consensusExitsAndTrims: ConsensusMoveSummary[];
  consensusOptionMoves: ConsensusMoveSummary[];
}

export interface BenchmarkSeries {
  ticker: string;
  name: string;
  returns: WindowReturns;
  cagrPct: number | null;
  maxDrawdownPct: number | null;
  sharpeProxy: number | null;
  sortinoRatio: number | null;
  curve: EquityPoint[];
}

export interface StockValuationMetrics {
  priceToSales: number | null;
  priceToFcf: number | null;
  ruleOf40: number | null;
  garpRatio: number | null;
  valuationScore: number | null;
  valuationLabel:
    | 'Deep Value Growth'
    | 'Attractive GARP'
    | 'Fairly Priced'
    | 'Rich Multiple'
    | 'Extreme Multiple'
    | null;
  valuationAdj?: number;
}

export interface StockTechnicalMetrics {
  rs1mVsQqqPct: number | null;
  rs3mVsQqqPct: number | null;
  rs6mVsQqqPct: number | null;
  distSma50Pct: number | null;
  distSma200Pct: number | null;
  sma50Above200: boolean | null;
  pctFrom52wHigh: number | null;
  high52wUsd: number | null;
  low52wUsd: number | null;
  sma50Usd: number | null;
  sma200Usd: number | null;
  atr14Pct: number | null;
  trendStage:
    | 'Leading Uptrend'
    | 'Constructive Pullback'
    | 'Base / Consolidating'
    | 'Extended Breakout'
    | 'Structural Breakdown'
    | null;
  technicalScore: number | null;
}

export interface TradeSetupPlan {
  side: 'BUY' | 'SELL';
  entryLowUsd?: number;
  entryHighUsd?: number;
  invalidationStopUsd?: number;
  downsideRiskPct?: number;
  targetLowUsd?: number;
  targetMidUsd?: number;
  targetHighUsd?: number;
  upsidePotentialPct?: number;
  upsideRangePct?: [number, number];
  riskRewardRatio?: number;
  exitCategory?: string;
  reclaimInvalidationUsd?: number;
  reclaimInvalidationPct?: number;
  supportFloorUsd?: number;
  downsideVulnerabilityPct?: number;
  atr14Pct?: number;
  setupNote: string;
}

export interface TradeIdeaEntry {
  rank: number;
  ticker: string;
  name: string;
  sector: string;
  subSector: string;
  isTechTmt: boolean;
  side: 'BUY' | 'SELL';
  tradeScore: number;
  exitCategory?: string;
  actionabilityScore: number;
  actionVerdict: ActionVerdict;
  actionPillars?: ConvictionPillars | null;
  priceUsd: number | null;
  stockTtmPct: number | null;
  marketCapUsd: number | null;
  marketCapTier: MarketCapTier | null;
  estQuarterVwap: number | null;
  pctVsQuarterVwap: number | null;
  entryZoneStatus: EntryZoneStatus | null;
  holderCount: number;
  eliteHoldersCount: number;
  eliteBuyersCount: number;
  eliteSellersCount: number;
  newCount: number;
  addedCount: number;
  trimmedCount: number;
  exitedCount: number;
  netEstFlowUsd: number;
  maxFundWeightPct: number;
  avgFundWeightPct: number;
  fundamentals: StockFundamentals | null;
  valuation: StockValuationMetrics | null;
  technicals: StockTechnicalMetrics | null;
  insiderSignalLabel: InsiderSignalLabel | null;
  insiderBuyValueUsd: number | null;
  insiderSellValueUsd: number | null;
  convergenceTier: ConvergenceTier | null;
  has13DActivist: boolean;
  tags: string[];
  reasons: string[];
  tradeSetup: TradeSetupPlan;
  topFunds: Array<{
    cik: string;
    fundName: string;
    fundTier: FundTier;
    weightPct: number;
    action: string;
  }>;
}

export interface TradeIdeasData {
  asOfDate: string;
  quarterLabel: string;
  methodologySummary: string;
  summaryStats: {
    totalBuyCandidates: number;
    totalSellCandidates: number;
    topBuysCount: number;
    topSellsCount: number;
    avgEstUpsidePct: number | null;
    avgRiskRewardRatio: number | null;
    emergingBuysCount: number;
    dualConvictionBuysCount: number;
    insiderConfirmedSellsCount: number;
  };
  topBuys: TradeIdeaEntry[];
  topSells: TradeIdeaEntry[];
}

export interface SignalCohortHorizonStats {
  sampleCount: number;
  quartersEvaluated: number;
  avgReturnPct: number | null;
  medianReturnPct: number | null;
  qqqAvgReturnPct: number | null;
  avgAlphaVsQqqPct: number | null;
  hitRatePct: number | null;
  topQuartileUpsidePct: number | null;
  avgMaxDrawdownPct: number | null;
}

export interface SignalCohortEntry {
  id: string;
  label: string;
  side: 'BUY' | 'SELL';
  description: string;
  horizons: Record<'3M' | '6M' | '12M', SignalCohortHorizonStats>;
}

export interface SignalBacktestCurvePoint {
  date: string;
  highUpsideBuysNav: number;
  highConvictionSellsNav: number;
  qqqNav: number;
}

export interface SignalBacktestData {
  executionMode: ReturnMode;
  txCostRoundTripBps: number;
  methodologyNote: string;
  cohorts: SignalCohortEntry[];
  longShortSpreadPct: Record<'3M' | '6M' | '12M', number | null>;
  quarterlyCurves: SignalBacktestCurvePoint[];
}

export interface StockIndexEntry {
  ticker: string;
  name: string;
  sector: string;
  subSector: string;
  shard: number;
  priceUsd: number | null;
  marketCapUsd?: number | null;
  marketCapTier: MarketCapTier | null;
  holderCount: number;
  eliteHoldersCount: number;
  netEstFlowUsd?: number | null;
  signalVerdict: string;
  entryZoneStatus: EntryZoneStatus | null;
  pctVsQuarterVwap: number | null;
  consensusFilingDate?: string | null;
  filingDatePriceUsd?: number | null;
  qVwapToFilingPct?: number | null;
  filingToTodayPct?: number | null;
  avgEliteHoldingQuarters?: number | null;
  eliteBuyersCount?: number;
  eliteSellersCount?: number;
  alphaDecayStatus?: AlphaDecayStatus | null;
  actionabilityScore?: number | null;
  actionVerdict?: ActionVerdict | null;
  actionPillars?: ConvictionPillars | null;
  actionCatalystAdj?: number | null;
  actionValuationAdj?: number | null;
  priceToSales?: number | null;
  priceToFcf?: number | null;
  ruleOf40?: number | null;
  valuationLabel?: StockValuationMetrics['valuationLabel'];
  rs3mVsQqqPct?: number | null;
  trendStage?: StockTechnicalMetrics['trendStage'];
  consecutiveNetBuyQuarters?: number | null;
  consecutiveNetSellQuarters?: number | null;
  insiderSignalLabel?: InsiderSignalLabel | null;
  insiderBuyValueUsd?: number | null;
  insiderSellValueUsd?: number | null;
  insiderBuyersCount?: number | null;
  convergenceScore?: number | null;
  convergenceTier?: ConvergenceTier | null;
}

export interface StockDetailHolder {
  cik: string;
  fundName: string;
  fundTier: FundTier;
  skillScore: number | null;
  weightPct: number;
  valueUsd: number;
  status: 'NEW' | 'ADDED' | 'UNCHANGED' | 'TRIMMED';
  qoqSharesChangePct: number | null;
  qoqWeightDeltaPct: number | null;
}

export interface StockDetailMove {
  cik: string;
  fundName: string;
  fundTier: FundTier;
  quarterLabel: string;
  action: MoveAction;
  sharesDeltaPct: number | null;
  valueDeltaUsd: number;
  estFlowUsd?: number;
  prevBookPct: number;
  currBookPct: number;
}

export interface StockDetail {
  ticker: string;
  cusip: string;
  name: string;
  sector: string;
  industry: string;
  subSector: string;
  isTechTmt: boolean;
  priceUsd: number | null;
  stockYtdPct: number | null;
  stockTtmPct: number | null;
  marketCapUsd: number | null;
  marketCapTier: MarketCapTier | null;
  estQuarterVwap: number | null;
  quarterLow: number | null;
  quarterHigh: number | null;
  pctVsQuarterVwap: number | null;
  entryZoneStatus: EntryZoneStatus | null;
  fundamentals: StockFundamentals | null;
  valuation?: StockValuationMetrics | null;
  technicals?: StockTechnicalMetrics | null;
  tradeSetup?: TradeSetupPlan | null;
  signalVerdict: string;
  idealPortfolioRank: number | null;
  idealWeightPct: number | null;
  holderCount: number;
  eliteHoldersCount: number;
  totalValueUsd: number;
  avgWeightPct: number;
  maxWeightPct: number;
  newCount: number;
  addedCount: number;
  trimmedCount: number;
  exitedCount: number;
  netEstFlowUsd?: number;
  holders: StockDetailHolder[];
  recentMoves: StockDetailMove[];
  midQuarterAlerts: MidQuarterAlert[];
  insiderActivity?: Form4InsiderSummary | null;
  convergenceSignal?: DualConvictionSignal | null;
  consensusFilingDate?: string | null;
  filingDatePriceUsd?: number | null;
  qVwapToFilingPct?: number | null;
  filingToTodayPct?: number | null;
  avgEliteHoldingQuarters?: number | null;
  eliteBuyersCount?: number;
  eliteSellersCount?: number;
  alphaDecayStatus?: AlphaDecayStatus | null;
  alphaDecayReason?: string | null;
  actionability?: ActionabilityMatrix | null;
  actionabilityScore?: number | null;
  actionVerdict?: ActionVerdict | null;
}

export interface UniverseFunnel {
  method: string;
  totalCiksScanned: number;
  activeRecentCount: number;
  excludedInstitutionsCount: number;
  nonExcludedManagerCount: number;
  fourPlusQuartersCount: number;
  sizeAndEquityPassCount: number;
  concentrationPassCount: number;
  techFloorPassCount: number;
  strictQualificationCount: number;
  pricedHistoryPassCount: number;
  qualifiedFundsCount: number;
  leaderboardEligibleCount: number;
  elite50Count: number;
  curatedQualifiedCount: number;
  discoveredQualifiedCount: number;
  pitHistoricalBacktestCount?: number;
  rankedUnionQeCount: number;
  rankedUnionLagCount: number;
  updatesCardsCount: number;
  idealPortfolioCount: number;
  stocksIndexedCount: number;
  midQuarterAlertsCount: number;
  form4ClusterBuysCount?: number;
  dualConvictionCount?: number;
  tradeIdeasBuysCount?: number;
  tradeIdeasSellsCount?: number;
  bulkDatasetsCount: number;
  bulkMaxFilingDate: string;
  postBulkFilingsCount: number;
}

export interface PaperTrailSummaryDataset {
  metadata: {
    generatedAt: string;
    asOfDate: string;
    latestQuarterCovered: string;
    fundsEvaluatedCount: number;
    qualifiedFundsCount: number;
    leaderboardEligibleCount: number;
    elite50Count: number;
    rankedFundsUnionCount: number;
    total13fFilingsProcessed: number;
    next13fSeasonLabel: string;
    riskFreeLatestPct: number;
    dataSources: string[];
    universeFunnel?: UniverseFunnel;
  };
  benchmarks: Record<'QQQ' | 'SPY' | 'XLK', BenchmarkSeries>;
  funds: FundSummary[];
  rankings: {
    quarter_end: Record<ReturnWindow, RankedWindowEntry[]>;
    filing_lag: Record<ReturnWindow, RankedWindowEntry[]>;
  };
  rankedUnionCiks: {
    quarter_end: string[];
    filing_lag: string[];
  };
  topHoldings: {
    quarter_end: ConsensusHolding[];
    filing_lag: ConsensusHolding[];
  };
  signalScreener: SignalScreenerData;
  idealPortfolio: IdealPortfolioData;
  tradeIdeas?: TradeIdeasData;
  signalBacktest?: SignalBacktestData;
  fundUpdates: FundUpdateSummary[];
  updatesOverview: UpdatesOverview;
  midQuarterAlerts: MidQuarterAlert[];
  dualConvictionSignals?: DualConvictionSignal[];
  form4Signals?: Record<string, Form4InsiderSummary>;
  stocksIndex: Record<string, StockIndexEntry>;
}

export interface DataManifest {
  schemaVersion: number;
  generatedAt: string;
  asOfDate: string;
  files: Record<string, string>;
}

export type BootstrapDataset = Omit<
  PaperTrailSummaryDataset,
  'signalScreener' | 'fundUpdates' | 'stocksIndex'
>;

export interface ScreenerPayload {
  signalScreener: SignalScreenerData;
}

export interface UpdatesFeedPayload {
  fundUpdates: FundUpdateSummary[];
  updatesOverview?: UpdatesOverview;
}

export interface StocksSearchPayload {
  stocksIndex: Record<string, StockIndexEntry>;
}
