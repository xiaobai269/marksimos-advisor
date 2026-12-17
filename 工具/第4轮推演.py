"""第 4 轮（决胜轮）方案推演与 A vs B 终局得分模拟（校准版）。
用法：python -I 工具/第4轮推演.py 轮次/第3轮/marksimos_阶段3_公司A.json
说明：
1. 以阶段 3 各细分实际份额（缺货单品还原真实需求并迭代校准）为起点。
2. 高端感知采用 P0->P3 全部 24 个高端差分样本 OLS 回归（R2: V=0.70, I=0.86）。
3. 对手 B 净利修正了 P3 的渠道压货红利（P3 BSOFE_1 进货 184.4 vs 零售 128.2，多出 56.2 单位压货利润约 500；P4 B 期初已带 56.2 渠道库存，按去压货后正常净利率推算，并保留高估压力测试）。
4. 销售团队、终端费用、返利、折扣在模型里只算成本、未直接折算销量增量（实际中渠道投入对铺货/补库有正向作用），故本脚本用于方案横向比较与定价/产能寻优，不是精确预测。
"""
import json, sys, math

sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open(sys.argv[1], encoding='utf-8'))['data']
mt = d['report/market_trends']['SKU']
G = ['PriceSensitive', 'Pretenders', 'Moderate', 'GoodLife', 'Ultimate', 'Pragmatic']
K = ['priceSensitive', 'pretenders', 'moderate', 'goodLife', 'ultimate', 'pragmatic']

# 需求弹性：lnP, dV/10, dI/10, ln(Aw/Aw0)
B = [
    (-5.5, 0.10, 0.20, 0.80),  # 价敏
    (-4.5, 0.10, 0.30, 0.90),  # 虚荣
    (-3.5, 0.30, 0.20, 0.90),  # 适中
    (-1.2, 0.45, 0.28, 0.70),  # 享受
    (-0.3, 0.25, 0.45, 0.80),  # 极致
    (-0.8, 0.55, 0.05, 0.80),  # 实用
]

sd = d['report/segment_distribution']
V3 = [sd['marketSaleVolume'][-1][k] for k in K]
S = {s['SKUName']: s['data'] for c in d['report/company_status_3'] for s in c['SKU']}
CO = {s['SKUName']: c['companyName'] for c in d['report/company_status_3'] for s in c['SKU']}
vs = {n: [[q['value'] for q in [x for x in mt['volumeShareIn%sSegment' % g] if x['SKUName'] == n][0]['data']] for g in G] for n in S}

OOS = {n: p[-1]['lostSalesVolumeDueToOOSStdPack'] for n, p in S.items()}
ACT = {n: p[-1]['marketSalesVolumeStdPack'] for n, p in S.items()}
BASE = {}
for n, p in S.items():
    up = 1.0 + OOS[n] / ACT[n] if ACT[n] > 0 else 1.0
    BASE[n] = [max(1e-4, vs[n][i][-1] * up) for i in range(6)]

VOL = list(V3)
for n in S:
    w = [BASE[n][i] * V3[i] for i in range(6)]
    t = sum(w) or 1.0
    for i in range(6):
        VOL[i] += 0.4 * OOS[n] * w[i] / t

def ration(A, vol, sup):
    sold = {n: 0.0 for n in A}
    left = list(vol)
    act = set(A)
    for _ in range(10):
        t = [sum(A[m][i] for m in act) or 1.0 for i in range(6)]
        nl = [0.0] * 6
        for n in list(act):
            w = [left[i] * A[n][i] / t[i] for i in range(6)]
            q = sum(w)
            ok = min(q, max(0.0, sup.get(n, 1e9) - sold[n]))
            sold[n] += ok
            if ok < q - 1e-6:
                act.discard(n)
                nl = [x + 0.6 * y * (1.0 - ok / q) for x, y in zip(nl, w)]
        left = nl
        if sum(left) < 0.5:
            break
    return sold

for _ in range(80):
    so = ration(BASE, VOL, {n: ACT[n] for n in S if OOS[n] > 0.5})
    de = {n: sum(VOL[i] * BASE[n][i] / sum(BASE[m][i] for m in S) for i in range(6)) for n in S}
    for n in S:
        if ACT[n] <= 0:
            continue
        f = (ACT[n] / so[n]) if OOS[n] <= 0.5 else (ACT[n] + OOS[n]) / de[n]
        BASE[n] = [x * (f ** 0.6) for x in BASE[n]]

GR = [1.03, 1.04, 1.03, 0.98, 0.99, 0.98]
VOL4 = [v * g for v, g in zip(VOL, GR)]

P0_SH = {c['companyName']: c['global'][3]['marketShareValue'] for c in d['report/company_status_3']}
FS3 = {['A','B','C','D','E'][x['companyId']-1]: x for x in d['finalscore'][-1]['scores']}
CUM_NP3 = {c: FS3[c]['originalProfit'] for c in FS3}
TI = d['chart/totalInvestment']['chartData']
CUM_INV3 = {c: sum(TI[k][i] for k in [-3, -2, -1]) for i, c in enumerate(['A','B','C','D','E'])}
P3_NP = {c: d['chart/netProfitByCompanies']['chartData'][-1][i] for i, c in enumerate(['A','B','C','D','E'])}
P3_VAL = {c: d['chart/marketSalesValue']['chartData'][-1][i] for i, c in enumerate(['A','B','C','D','E'])}

SK = ['APONE_1', 'APONE_2', 'APONE_3', 'ACOOP_1', 'AOLIV_1', 'AOLIV_2']
F = [1.0, 0.5, 1.0, 2.0, 1.0, 1.0]
TS = [
    (S[k][-1]['inventoryVolumeAtWholesalers'] + S[k][-1]['inventoryVolumeAtRetailers']) * F[i]
    for i, k in enumerate(SK)
]
MU_LIST = [1.42, 1.38, 1.42, 1.44, 1.45, 1.45]

# 每标准包成本估算（P3实际×1.02通胀；T12/Q14 按阶梯估 8.05，Ab_1 大包规模折扣×0.96）
COST_STD = {
    '1/1': 1.40,
    '4/6': 3.08,
    '4/5': 2.83,
    '9/11': 5.80,
    '11/13': 7.25,
    '12/13': 7.65,
    '12/14': 8.05,
}
PQ = {'1/1':(1,1), '4/6':(4,6), '4/5':(4,5), '9/11':(9,11), '11/13':(11,13), '12/13':(12,13), '12/14':(12,14)}

def sim_market(our, comp, cap):
    net = {}
    A = {}
    for n, p in S.items():
        q = p[-1]
        p0 = q['averageNetMarketPriceStdPack']
        if n in our:
            pr, dv, di, aw, _ = our[n]
            net[n] = pr
            la = math.log(max(5.0, aw) / max(5.0, q['awareness']))
        else:
            m, dv, di, am = comp.get(n, (1.0, 0.0, 0.0, 1.0))
            net[n] = p0 * m
            la = math.log(am)
        A[n] = [
            BASE[n][i] * math.exp(
                B[i][0] * math.log(net[n] / p0)
                + B[i][1] * dv / 10.0
                + B[i][2] * di / 10.0
                + B[i][3] * la
            )
            for i in range(6)
        ]
    sup = {**cap, **{n: o[4] for n, o in our.items()}}
    dem = {n: sum(VOL4[i] * A[n][i] / sum(A[m][i] for m in A) for i in range(6)) for n in A}
    sold = ration(A, VOL4, sup)
    T = sum(sold[n] * net[n] for n in sold)
    sh = {n: sold[n] * net[n] / T * 100.0 for n in sold}
    cs = {}
    cval = {}
    for n in sh:
        c = CO[n]
        cs[c] = cs.get(c, 0.0) + sh[n]
        cval[c] = cval.get(c, 0.0) + sold[n] * net[n]
    return dem, sold, net, sh, cs, cval

CAP_MILD = {'BSOFE_1': 210, 'DOYAL_1': 85, 'DOYAL_2': 90, 'EASHA_1': 65, 'CCHIN_1': 45, 'CASAH_3': 240, 'EOSAK_1': 200, 'DOREX_2': 150, 'BJUNE_1': 160}
CAP_MID  = {'BSOFE_1': 250, 'DOYAL_1': 100, 'DOYAL_2': 105, 'EASHA_1': 80, 'CCHIN_1': 55, 'CASAH_3': 260, 'EOSAK_1': 220, 'DOREX_2': 160, 'BJUNE_1': 180}
CAP_HOT  = {'BSOFE_1': 300, 'DOYAL_1': 120, 'DOYAL_2': 120, 'EASHA_1': 95, 'CCHIN_1': 65, 'CASAH_3': 290, 'EOSAK_1': 240, 'DOREX_2': 180, 'BJUNE_1': 200}

COMP_MILD = {
    'BSOFE_1': (1.05, 5.0, 5.0, 48/31),
    'DOYAL_1': (1.05, 6.0, 6.0, 1.03),
    'DOYAL_2': (1.05, 6.0, 6.0, 1.03),
    'EASHA_1': (1.15, 8.0, 8.0, 1.05),
    'CCHIN_1': (1.05, 3.0, 3.0, 1.00),
}
COMP_MID = {
    'BSOFE_1': (1.08, 10.0, 10.0, 58/31),  # 16->18, 涨价8%, Aw 31->58 (B总预算仅477.6,还要分给终端/团队/返利)
    'DOYAL_1': (1.05, 8.0, 8.0, 1.06),
    'DOYAL_2': (1.05, 8.0, 8.0, 1.06),
    'EASHA_1': (1.15, 10.0, 9.0, 1.08),
    'CCHIN_1': (1.05, 4.0, 4.0, 1.00),
    'CASAH_3': (0.98, 0.0, 0.0, 1.00),
}
COMP_HOT = {
    'BSOFE_1': (1.00, 15.0, 14.0, 70/31),  # B把预算全砸BSOFE_1广告(Aw 31->70)且不涨价
    'DOYAL_1': (1.00, 11.0, 10.0, 1.10),
    'DOYAL_2': (1.00, 11.0, 10.0, 1.10),
    'EASHA_1': (1.05, 13.0, 12.0, 1.12),
    'CCHIN_1': (1.00, 6.0, 5.0, 1.05),
    'CASAH_3': (0.95, 0.0, 0.0, 1.05),
    'EOSAK_1': (0.95, 0.0, 0.0, 1.05),
    'DOREX_2': (0.95, 0.0, 0.0, 1.05),
}

SC = (
    ('偏严(B强攻)', COMP_HOT,  CAP_HOT,  {'B': 470, 'C': 400, 'D': 450, 'E': 420}),
    ('中等(B升级)', COMP_MID,  CAP_MID,  {'B': 460, 'C': 380, 'D': 430, 'E': 400}),
    ('偏松(B温和)', COMP_MILD, CAP_MILD, {'B': 400, 'C': 380, 'D': 430, 'E': 400}),
)

def calc_scores(cs, a_np, a_spend, cval, comp_spend):
    # B 去压货修正：P3 净利 2622 中约 500 来自 BSOFE_1 +56.2 单位一次性压货，正常态零售净利率 ≈ (2622-500)/6472 = 32.8%
    # P4 B 已有 56.2 渠道库存，去库效应再扣约 250，加上营销加投差额；其余公司按 P3 比例外推
    np4 = {'A': a_np}
    for c in ['B', 'C', 'D', 'E']:
        delta_spend = comp_spend[c] - TI[-1][['A','B','C','D','E'].index(c)]
        if c == 'B':
            np4['B'] = max(200.0, cval['B'] * 0.315 - 200.0 - delta_spend * 0.824)
        else:
            base_ratio = P3_NP[c] / P3_VAL[c]
            np4[c] = max(50.0, cval[c] * base_ratio - delta_spend * 0.824)
    cum_np = {c: CUM_NP3[c] + np4[c] for c in ['A','B','C','D','E']}
    dsom = {c: cs[c] - P0_SH[c] for c in ['A','B','C','D','E']}
    min_s, max_s = min(dsom.values()), max(dsom.values())
    min_p, max_p = min(cum_np.values()), max(cum_np.values())
    out = {}
    for c in ['A','B','C','D','E']:
        s_som = 100.0 * (dsom[c] - min_s) / (max_s - min_s) if max_s > min_s else 50.0
        s_pro = 100.0 * (cum_np[c] - min_p) / (max_p - min_p) if max_p > min_p else 50.0
        tot_inv = CUM_INV3[c] + (a_spend if c == 'A' else comp_spend[c])
        orig_b = tot_inv / 2630.0 * 100.0
        s_bud = min(0.0, 100.0 - orig_b)
        score = (s_som + s_pro) / 2.0 + 2.0 * s_bud
        out[c] = (score, s_som, s_pro, s_bud, cum_np[c], cs[c], np4[c])
    return out

def eval_plan(p, kc=1.0, restock_wks=2.0, verbose=True):
    std = [x * f for x, f in zip(p['prod'], F)]
    cap = sum(std)
    ot = max(0.0, cap - 510.0)
    results = []
    for nm, C, cp, cspend in SC:
        our = {}
        cst = []
        for i, k in enumerate(SK):
            q = S[k][-1]
            mfg_std = p['pr'][i] / F[i]
            px = mfg_std * MU_LIST[i]
            base_c = COST_STD[p['rec'][i]]
            if i == 3 and p['rec'][i] in ('11/13', '12/14'):
                base_c *= 0.96
            c = base_c * (kc if p['rec'][i][:2] == '12' else 1.0)
            cst.append(c)
            dv = di = 0.0
            if i >= 3:
                t, g = PQ[p['rec'][i]]
                dt = t - q['appliedTechnologyIndex']
                dq = g - q['ingredientsQualityIndex']
                l = math.log(px / q['averageNetMarketPriceStdPack'])
                da = (p['aw'][i] - q['awareness']) / 10.0
                dv = 1.97 + 4.35 * dt + 1.12 * dq - 23.95 * l + 2.60 * da
                di = 1.02 + 3.07 * dt + 1.69 * dq - 11.24 * l + 1.97 * da
            else:
                l = math.log(px / q['averageNetMarketPriceStdPack'])
                dv = -10.0 * l
                di = -2.0 * l
            our[k] = (px, dv, di, p['aw'][i], std[i] + TS[i])

        dem, sold, net, sh, cs, cval = sim_market(our, C, cp)
        rev = cogs = disc = inv_val = reb = 0.0
        ship = []
        for i, k in enumerate(SK):
            tgt = min(dem[k], sold[k] * 1.15) * restock_wks / 13.0
            q_ship = max(0.0, min(std[i], sold[k] + tgt - TS[i]))
            ship.append(q_ship)
            r = q_ship * (p['pr'][i] / F[i])
            rev += r
            cogs += q_ship * cst[i]
            disc += r * p['disc'][i] / 100.0
            inv_val += max(0.0, std[i] - q_ship) * cst[i]
            reb += sold[k] * net[k] * p['reb'][i] / 100.0

        avg_c = sum(a * b for a, b in zip(std, cst)) / cap if cap > 0 else 0.0
        ot_cost = ot * 0.27 * avg_c
        fx = sum(p['sf']) + sum(p['ad']) + sum(p['tr'])
        total_spend = fx + reb + disc
        op = rev - cogs - ot_cost - inv_val * 0.06 - total_spend - 157.6
        surcharge = max(0.0, total_spend - 857.88) * 0.07
        ni = op * 1.03 * 0.80 - surcharge
        scores = calc_scores(cs, ni, total_spend, cval, cspend)
        a_sc, a_ss, a_sp, a_sb, a_cnp, a_sh, a_np4 = scores['A']
        b_sc, b_ss, b_sp, b_sb, b_cnp, b_sh, b_np4 = scores['B']
        results.append((nm, a_sc, b_sc, a_sc - b_sc, a_sh, b_sh, a_np4, a_cnp, b_cnp, total_spend, cap))
        if verbose:
            print(f"  [{nm}] 产能={cap:.0f}(加班费{ot_cost:.0f}) 花费={total_spend:.0f}/858 | 份额 A={a_sh:.1f}% vs B={b_sh:.1f}% | 当期净利 A={a_np4:.0f} vs B={b_np4:.0f} (累 {a_cnp:.0f}/{b_cnp:.0f}) | 总分 A={a_sc:.1f} vs B={b_sc:.1f} (差{a_sc-b_sc:+.1f})")
            sku_str = [f"{k[:2]+k[-2:]} 需{dem[k]:.0f}/卖{sold[k]:.0f}/进{ship[i]:.0f}/份{sh[k]:.1f}%" for i, k in enumerate(SK)]
            print("     " + " | ".join(sku_str))
    return results

if __name__ == '__main__':
    # 1. 定价与产能分配大扫描
    print("=== 扫描 1：Ab_1 定价 (28..38) x Ac_1/Ac_2 定价（满加班 663，全升 12/14） ===")
    base = dict(
        sf=[38, 42, 50], rec=['1/1','4/6','4/5','12/14','12/14','12/14'],
        prod=[185, 50, 48, 105, 105, 95], # 185+25+48+210+105+95 = 668 -> adjust prod[0]=180 -> 663
        pr=[3.55, 3.25, 4.95, 32.0, 15.0, 16.5],
        ad=[20, 4, 8, 80, 62, 58], tr=[20, 6, 10, 36, 32, 30],
        disc=[0,0,0,0,0,0], reb=[1,1,1,0,1,1],
        aw=[48, 42, 44, 91, 86, 83]
    )
    base['prod'][0] = 180
    for p_ab in (29.0, 31.0, 33.0, 35.0, 38.0):
        for p_ac1, p_ac2 in ((14.0, 15.5), (15.5, 17.0), (17.0, 18.5)):
            p = {**base, 'pr': [3.55, 3.25, 4.95, p_ab, p_ac1, p_ac2]}
            r = eval_plan(p, verbose=False)
            s = ' | '.join(f"{x[0][:2]}:分{x[1]:.1f}/{x[2]:.1f}({x[3]:+.1f}) 份{x[4]:.1f}/{x[5]:.1f} 利{x[6]:.0f}" for x in r)
            print(f"  Ab={p_ab:4.1f} Ac={p_ac1:4.1f}/{p_ac2:4.1f} => {s}")

    print("\n=== 扫描 2：Aa_1 定价 (3.40..3.80) x Aa_1/Ab_1 产能分配 ===")
    for p_aa1 in (3.45, 3.60, 3.75):
        for prod_vec, tag in (
            ([230, 48, 49, 95, 95, 80], '多Aa(230/Ab95/Ac95+80)'),
            ([180, 50, 48, 105, 105, 95], '均衡(180/Ab105/Ac105+95)'),
            ([140, 46, 40, 115, 115, 100], '压Aa冲高端(140/Ab115/Ac115+100)'),
        ):
            # verify sum == 663
            cap = sum(a*b for a,b in zip(prod_vec, F))
            p = {**base, 'prod': prod_vec, 'pr': [p_aa1, 3.25, 4.95, 32.0, 15.5, 17.0]}
            r = eval_plan(p, verbose=False)
            s = ' | '.join(f"{x[0][:2]}:分{x[1]:.1f}/{x[2]:.1f}({x[3]:+.1f}) 份{x[4]:.1f}/{x[5]:.1f} 利{x[6]:.0f}" for x in r)
            print(f"  Aa1={p_aa1:.2f} {tag:30s}(cap={cap:.0f}) => {s}")

    print("\n=== 扫描 3：三套候选方案（稳健 / 均衡 / 进攻）详细输出 ===")
    PLANS = {
        '稳健版（低加班/保利润防风险）': dict(
            sf=[34, 38, 44], rec=['1/1','4/6','4/5','12/14','12/14','12/14'],
            prod=[175, 48, 46, 90, 95, 80], # 175+24+46+180+95+80 = 600 (加班90)
            pr=[3.60, 3.25, 4.95, 33.0, 15.5, 17.0],
            ad=[18, 4, 8, 65, 50, 46], tr=[18, 6, 10, 32, 28, 26],
            disc=[0,0,0,0,0,0], reb=[1,0,1,0,1,1],
            aw=[47, 42, 44, 88, 82, 79]
        ),
        '均衡版（满加班663/高端全升12-14/攻守兼备）': dict(
            sf=[38, 42, 50], rec=['1/1','4/6','4/5','12/14','12/14','12/14'],
            prod=[195, 48, 44, 100, 105, 95], # 195+24+44+200+105+95 = 663
            pr=[3.55, 3.25, 4.95, 32.0, 15.5, 17.0],
            ad=[22, 4, 8, 82, 62, 58], tr=[20, 6, 10, 36, 32, 30],
            disc=[0,0,0,0,0,0], reb=[1,0,1,0,1,1],
            aw=[49, 42, 44, 91, 86, 83]
        ),
        '进攻版（满加班663/重砸高端广宣与渠道抢份额+补库）': dict(
            sf=[40, 48, 56], rec=['1/1','4/6','4/5','12/14','12/14','12/14'],
            prod=[180, 44, 41, 108, 110, 94], # 180+22+41+216+110+94 = 663
            pr=[3.45, 3.20, 4.85, 30.5, 14.8, 16.2],
            ad=[24, 4, 8, 95, 72, 68], tr=[22, 6, 10, 40, 36, 34],
            disc=[0,0,0,2,2,2], reb=[1,0,1,0,2,2],
            aw=[50, 42, 44, 93, 88, 85]
        ),
    }
    for nm, p in PLANS.items():
        print(f"\n--- {nm} ---")
        eval_plan(p, restock_wks=(3.0 if '进攻' in nm else 2.0), verbose=True)
