"""把抓取的 marksimos_阶段N_公司A.json 整理成可读的表（所有公司单品、我方趋势、财务、细分领导者、增长指数）。
用法：python -I 工具/数据摘要.py 轮次/第N轮/marksimos_阶段N_公司A.json > 摘要.txt
字段含义和坑见 工具/数据字段说明.md。注意：单品销量是实际包装，不是标准包。
"""
import json, sys
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open(sys.argv[1], encoding='utf-8'))['data']
# company_status_X / profitability_evolution_X 的 X 是报告阶段，统一映射成 _0 这个名字供下面使用
for pre in ['report/company_status_', 'report/profitability_evolution_']:
    ks = sorted((k for k in d if k.startswith(pre)), key=lambda k: int(k[len(pre):]))
    if ks: d[pre + '0'] = d[ks[-1]]
LAST = d['report/company_status_0'][0]['SKU'][0]['data'][-1]['period']
seg = {1: '价敏', 2: '虚荣', 3: '适中', 4: '享受', 5: '极致', 6: '实用'}

print('## SKU 阶段%d（' % LAST + '量为实际包装，百万包）')
print('SKU|段|T/Q|份额%(前)|销量|零售购|经销购|产量|净价/std|价指|知名|加权分销|货架|V/期望|I/期望|缺货|厂存|经存(w)|零存(w)')
for c in d['report/company_status_0']:
    for s in c['SKU']:
        p = s['data'][-1]; p1 = s['data'][-2]
        print('%s|%s|%d/%d|%.2f(%.2f)|%.1f|%.1f|%.1f|%.1f|%.2f|%.0f|%.0f|%.0f|%.1f|%.1f/%d|%.1f/%d|%.1f|%.1f|%.1f(%.1f)|%.1f(%.1f)' % (
            s['SKUName'], seg[p['targetConsumerSegment']], p['appliedTechnologyIndex'], p['ingredientsQualityIndex'],
            p['marketShareValue'], p1['marketShareValue'], p['marketSalesVolume'], p['retailersPurchasesVolume'], p['shipmentsToWholesalers'], p['productionVolume'],
            p['averageNetMarketPriceStdPack'], p['priceRankingIndex'], p['awareness'], p['volumeWeightedDistribution'], p['shelfSpace'],
            p['valuePerception'], p['targetConsumerSegmentExpectedValuePerception'], p['imagePerception'], p['targetConsumerSegmentExpectedImagePerception'],
            p['lostSalesVolumeDueToOOS'], p['inventoryVolumeAtManufacturer'], p['inventoryVolumeAtWholesalers'], p['stocksCoverAtWholesalersWeeks'],
            p['inventoryVolumeAtRetailers'], p['stocksCoverAtRetailersWeeks']))

print('\n## 我方 SKU 各期趋势')
for s in d['report/company_status_0'][0]['SKU']:
    print(s['SKUName'])
    for p in s['data']:
        print('  P%d 份额%.2f 销量%.1f 净价%.2f 知名%.0f V%.1f/%d I%.1f/%d 缺货%.1f 产%.1f 经销购%.1f 厂存%.1f 经存%.1f 零存%.1f' % (
            p['period'], p['marketShareValue'], p['marketSalesVolume'], p['averageNetMarketPriceStdPack'], p['awareness'],
            p['valuePerception'], p['targetConsumerSegmentExpectedValuePerception'], p['imagePerception'], p['targetConsumerSegmentExpectedImagePerception'],
            p['lostSalesVolumeDueToOOS'], p['productionVolume'], p['shipmentsToWholesalers'], p['inventoryVolumeAtManufacturer'],
            p['inventoryVolumeAtWholesalers'], p['inventoryVolumeAtRetailers']))

print('\n## 公司层面')
for c in d['report/company_status_0']:
    print(c['companyName'], ' '.join('P%d:份额%.2f' % (p['period'], p['marketShareValue']) for p in c['global']))
for k in ['chart/netProfitByCompanies', 'chart/marketSalesValue', 'chart/totalInvestment']:
    v = d[k]; print(k, v['companyNames'])
    for per, row in zip(v['periods'], v['chartData']): print('  P%d' % per, [round(x, 1) for x in row])

print('\n## 财务报告（我方，阶段%d，' % LAST + '按品牌/单品）')
fr = d['report/financial_report'][0]
p0 = fr['periods'][-1]
for b in p0['brands']:
    print('#', b['brandName'])
    for r in b['data']:
        print('  ', {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})

print('\n## 盈利变化（我方 SKU，阶段%d）' % LAST)
pe = d['report/profitability_evolution_0'][0]
print(list(pe['SKU'][0].keys()))
for s in pe['SKU']:
    p = s['data'][-1]
    keys = ['manufacturerSalesValue', 'costOfGoodsSold', 'grossProfit', 'advertising', 'tradeInvestment', 'salesForceCost', 'additionalTradeMarginCost', 'operatingProfit', 'netProfit', 'averageManufacturerPrice', 'averageProductionCost', 'averageNetMarketPrice', 'grossProfitMargin']
    print(s.get('SKUName', s.get('SKUID')), {k: round(p.get(k, 0), 2) for k in keys})
for b in pe['brand']:
    p = b['data'][-1]
    print('brand', b.get('brandName'), {k: round(p.get(k, 0), 2) for k in ['manufacturerSalesValue', 'grossProfit', 'advertising', 'tradeInvestment', 'salesForceCost', 'additionalTradeMarginCost', 'operatingProfit', 'netProfit']})

print('\n## 品牌感知图 阶段%d' % LAST)
for per in d['chart/perceptionMap']['periods'][-1:]:
    print(list(per.keys()))
    for cd in per['allCompanyData']:
        for b in cd['brands']:
            print(' ', cd['companyName'], b['brandName'], 'I%.1f V%.1f' % (b['imagePerception'], b['valuePerception']), [ (s.get('SKUName'), round(s.get('imagePerception',0),1), round(s.get('valuePerception',0),1)) for s in b.get('SKUs', [])])
    print(' 细分点', json.dumps(per.get('exogenous', per.get('segments', '')), ensure_ascii=False)[:1500])

print('\n## 细分领导者')
for k in ['PriceSensitive', 'Pretenders', 'Moderate', 'GoodLife', 'Ultimate', 'Pragmatic']:
    v = d['chart/segmentsLeadersByValue' + k]
    print(k, [(x['SKUName'], round(x['valueSegmentShare'] * 100, 1)) for x in v[-1]['chartData']], 'periods:', len(v))

print('\n## 增长指数')
for k in ['chart/growthRateInVolume', 'chart/growthRateInValue', 'chart/netMarketPrice']:
    v = d[k]; print(k, v['segmentNames'])
    for per, row in zip(v['periods'], v['chartData']): print('  P%d' % per, [round(x, 1) for x in row])
