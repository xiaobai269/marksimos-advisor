// MarkSimos 一键抓取：在已登录的 https://www.marksimos.hcdlearning.com/home 页面里执行（Claude in Chrome 的 javascript_tool）。
// 只发 GET 请求，不改任何决策。执行后会下载 marksimos_阶段{P-1}_公司{X}.json，再移到 轮次/第{P-1}轮/。
// company_status_X / profitability_evolution_X 的 X 是报告所属阶段（= PERIOD-1），写死 _0 会拿到旧数据。
// 每轮要改的只有 PERIOD：= 顶部导航「决策(阶段N)」里的 N（拿到的是截至阶段 N-1 的报告）。
const SEMINAR = 17404, COMPANY_ID = 1, COMPANY = 'A', PERIOD = 4;

const base = `companyId=${COMPANY_ID}&decisionPeriod=${PERIOD}&period=${PERIOD}&seminarId=${SEMINAR}&updateAt=${Date.now()}`;
const cached = [
  `report/company_status_${PERIOD - 1}`, 'report/financial_report', `report/profitability_evolution_${PERIOD - 1}`,
  'report/competitor_intelligence', 'report/segment_distribution', 'report/market_trends', 'report/market_indicators',
  'chart/inventoryReport', 'chart/marketShareInValue', 'chart/marketShareInVolume', 'chart/mindSpaceShare',
  'chart/shelfSpaceShare', 'chart/totalInvestment', 'chart/netProfitByCompanies', 'chart/returnOnInvestment',
  'chart/investmentsVersusBudget', 'chart/marketSalesValue', 'chart/marketSalesVolume',
  'chart/totalInventoryAtFactory', 'chart/totalInventoryAtTrade',
  'chart/segmentsLeadersByValuePriceSensitive', 'chart/segmentsLeadersByValuePretenders',
  'chart/segmentsLeadersByValueModerate', 'chart/segmentsLeadersByValueGoodLife',
  'chart/segmentsLeadersByValueUltimate', 'chart/segmentsLeadersByValuePragmatic',
  'chart/perceptionMap', 'chart/growthRateInVolume', 'chart/growthRateInValue', 'chart/netMarketPrice',
  'chart/segmentValueShareTotalMarket', 'chart/segmentVolumeShareTotalMarket', 'finalscore',
];
const plain = ['company', 'company/otherinfo', 'product_portfolio', 'future_projection_calculator/111'];

const out = { meta: { seminarId: SEMINAR, companyId: COMPANY_ID, period: PERIOD, fetchedAt: new Date().toISOString() }, data: {} };
const status = [];
for (const [list, q] of [[cached, base + '&gl_cache=1'], [plain, base]]) {
  for (const e of list) {
    const r = await fetch(`/marksimos/api/${e}?${q}`);
    const t = await r.text();
    try { out.data[e] = JSON.parse(t); } catch { out.data[e] = t; }
    if (r.status !== 200) status.push(`${e} ${r.status}`);
  }
}
const blob = new Blob([JSON.stringify(out)], { type: 'application/json' });
const a = document.createElement('a');
a.href = URL.createObjectURL(blob);
a.download = `marksimos_阶段${PERIOD - 1}_公司${COMPANY}.json`;
document.body.appendChild(a); a.click(); a.remove();
({ size: blob.size, endpoints: Object.keys(out.data).length, failed: status });
