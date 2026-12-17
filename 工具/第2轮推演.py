"""第 2 轮方案推演：以阶段 1 各细分实际销量份额为起点，按价格/价值/形象/知名度的变化推算阶段 2 销量、份额和净利。
用法：python -I 工具/第2轮推演.py 轮次/第1轮/marksimos_阶段1_公司A.json
弹性系数来自 5 期 x 30 个单品的对数回归（合并估计与仅阶段 1 估计之间取折中），感知和知名度的变化是假设值，结果只能用来比较方案。
"""
import json,sys,math
sys.stdout.reconfigure(encoding='utf-8')
d=json.load(open(sys.argv[1],encoding='utf-8'))['data']
mt=d['report/market_trends']['SKU']; pk={s['SKUName']:{0:.5,1:1,2:2}[s['PackSize']] for s in mt['averageDisplayPriceStdPack']}
S=['PriceSensitive','Pretenders','Moderate','GoodLife','Ultimate','Pragmatic']
B={'PriceSensitive':(-8,0,.3,.5,.9),'Pretenders':(-6,0,.5,1.2,.8),'Moderate':(-5,.1,.2,1.1,.7),'GoodLife':(-.9,.35,.25,.6,.6),'Ultimate':(-.2,.2,.35,1,.6),'Pragmatic':(-.5,.45,.1,1,.6)}
G={'PriceSensitive':1.03,'Pretenders':1.01,'Moderate':1.02,'GoodLife':1.0,'Ultimate':1.01,'Pragmatic':1.01}
vol=dict(zip(['PriceSensitive','Pretenders','Moderate','GoodLife','Ultimate','Pragmatic'],[d['report/segment_distribution']['marketSaleVolume'][-1][k] for k in ['priceSensitive','pretenders','moderate','goodLife','ultimate','pragmatic']]))
vs={g:{s['SKUName']:s['data'][-1]['value']/100 for s in mt['volumeShareIn%sSegment'%g]} for g in S}
cur={s['SKUName']:s['data'][-1] for c in d['report/company_status_1'] for s in c['SKU']}
comp={s['SKUName']:c['companyName'] for c in d['report/company_status_1'] for s in c['SKU']}
MU=1.418
def sim(our,comps):
    """our: {sku:(出厂价,ΔV,ΔI,知名度,成本std,可供std)}；comps: {sku:(价格倍数,ΔV,ΔI,知名度倍数)}；均按标准包"""
    net={};dem={n:0 for n in cur};A={g:{} for g in S}
    for n,p in cur.items():
        p0=p['averageNetMarketPriceStdPack']
        if n in our: f,dv,di,aw,_,_=our[n]; net[n]=f*MU*.99; aw/=p['awareness']
        else: m,dv,di,aw=comps.get(n,(1,0,0,1)); net[n]=p0*m
        sold=p['marketSalesVolumeStdPack']; up=(sold+p['lostSalesVolumeDueToOOSStdPack'])/sold
        for g in S:
            b=B[g]; A[g][n]=vs[g][n]*up*math.exp(b[0]*math.log(net[n]/p0)+(b[1]*dv+b[2]*di)/10+b[3]*math.log(aw))
    for g in S:
        t=sum(A[g].values())
        for n in cur: dem[n]+=vol[g]*G[g]*A[g][n]/t
    sold={n:(min(q,our[n][5]) if n in our else q) for n,q in dem.items()}
    tot=sum(sold[n]*net[n] for n in sold)
    share={n:sold[n]*net[n]/tot*100 for n in sold}
    cs={}
    for n in share: cs[comp[n]]=cs.get(comp[n],0)+share[n]
    return dem,sold,net,share,cs
CALM={'BSOFE_1':(1.02,6,4,1.05),'DOYAL_1':(1.04,4,3,1.03),'DOYAL_2':(1.04,4,3,1.03),'EASHA_1':(1.04,4,3,1.03)}
HOT={**CALM,'BSOFE_1':(1.0,9,7,1.12),'EOSAK_1':(.95,0,0,1),'BJUNE_1':(.97,0,0,1),'DOREX_1':(.94,0,0,1),'DOREX_2':(.9,0,0,1),'EOSAK_2':(.88,0,0,1),'CASAH_3':(.8,0,0,1),'BOBOB_2':(.85,-3,-3,1),'BOBOB_3':(.85,-3,-3,1),'CEEKE_1':(.92,0,0,1),'EOPPO_2':(.92,0,0,1),'CCHIN_1':(1,2,2,1.05)}
MID={k:tuple((a+b)/2 for a,b in zip(CALM.get(k,(1,0,0,1)),HOT[k])) for k in HOT}
if __name__=='__main__':
    base={'APONE_2':(6.14,0,0,50,2.97,52),'APONE_3':(5.08,0,0,51,2.74,130),'ACOOP_1':(8.81,0,0,52,4.6,115),'AOLIV_1':(7.2,0,0,50,4.35,72),'AOLIV_2':(7.7,0,0,48,4.65,52)}
    print('Aa_1 单独调价（其余不动）：出厂价 成本 | 需求 毛利 公司份额 [对手小动/对手大动]')
    for f,c,dv in [(4.83,2.47,0),(4.2,2.47,0),(3.9,1.4,-5),(3.7,1.4,-5),(3.5,1.4,-5),(3.3,1.4,-5),(3.1,1.4,-5)]:
        o=[]
        for C in (CALM,HOT):
            r=sim({**base,'APONE_1':(f,dv,-9 if dv else 0,52,c,9999)},C); o.append('%4.0f GP%4.0f 单品份额%.1f 公司%.1f'%(r[0]['APONE_1'],r[0]['APONE_1']*(f-c),r[3]['APONE_1'],r[4]['A']))
        print(f,c,'|',' || '.join(o))
    print('\n三套方案')
    SK=['APONE_1','APONE_2','APONE_3','ACOOP_1','AOLIV_1','AOLIV_2']; F=[1,.5,1,2,1,1]
    COST=[1.35,2.98,2.73,6.35,6.16,6.77]          # 新配方每标准包成本（2026-12-14 决策页实际显示；Ac_2 为 Q11）
    OLD=[2.43,2.92,2.69,4.53,4.3,4.5]             # 工厂旧库存每标准包成本
    FS=[77.4,12.5,51.6,15.8,0,0]; TS=[47.7,17.6,27.0,21.6,.4,4.9]  # 工厂库存 / 渠道库存（标准包）
    P={
     '稳健':dict(tc=30,sf=[48,26,32],prod=[200,30,20,30,54,34],pr=[3.8,3.07,4.8,18.8,8.0,8.6],ad=[16,5,10,42,28,22],tr=[20,8,14,24,20,18],disc=[2,0,0,1,1,1],dv=[-5,0,0,5,4,4],di=[-8,0,0,3,3,3],aw=[52,49,51,56,52,50]),
     '均衡':dict(tc=66,sf=[48,28,32],prod=[260,30,20,36,60,38],pr=[3.6,3.07,4.7,20.5,8.8,9.2],ad=[18,5,10,60,35,27],tr=[24,8,14,28,23,20],disc=[2,0,0,2,2,2],dv=[-5,0,0,6,5,4],di=[-8,0,0,5,4,3.5],aw=[53,49,51,62,55,52]),
     '进攻':dict(tc=110,sf=[56,34,36],prod=[330,30,20,44,66,42],pr=[3.3,3.07,4.6,19.6,8.2,8.8],ad=[22,5,10,90,40,32],tr=[30,8,14,34,26,23],disc=[3,0,0,3,3,3],dv=[-5,0,0,7,5.5,5.5],di=[-8,0,0,8,5,5],aw=[54,49,51,69,57,54]),
    }
    # 经销商对 Aa_1 的接货上限 = 上轮 166.8 x 倍数。对手上轮降价单品的实际增幅是 +50%（EOSAK_1）到 +102%（EOSAK_2），2.0 倍视为上限
    CASES=(('偏差',HOT,1.2),('中等',MID,1.6),('偏好',CALM,2.0))
    for nm,p in P.items():
        COST[5]=6.45 if nm=='均衡' else 6.77   # 最终版 Ac_2 用 Q10
        std=[x*f for x,f in zip(p['prod'],F)]; cap=sum(std); ot=max(0,cap-510)
        for cn,C,k1 in CASES:
            lim=[166.8*k1]+[1e9]*5
            our={k:(p['pr'][i]/F[i],p['dv'][i],p['di'][i],p['aw'][i],COST[i],(min(FS[i]+std[i],lim[i])+TS[i])*.93) for i,k in enumerate(SK)}
            dem,sold,net,sh,cs=sim(our,C); rev=cogs=disc=inv=0; ships=[]
            for i,k in enumerate(SK):
                tgt=dem[k]*2.2/13+sold[k]*2/13
                q=max(0,min(FS[i]+std[i],lim[i],sold[k]+tgt-TS[i])); ships.append(q)
                old=min(q,FS[i]); r=q*p['pr'][i]/F[i]; rev+=r; cogs+=old*OLD[i]+(q-old)*COST[i]; disc+=r*p['disc'][i]/100; inv+=(FS[i]+std[i]-q)*COST[i]
            reb=sum(sold[k]*net[k] for k in SK)*.02
            fixed=p['tc']+sum(p['sf'])+sum(p['ad'])+sum(p['tr']); cogs+=ot*.27*2.5
            op=rev-cogs-inv*.06-fixed-reb-disc-97-60.6; ni=op*1.03*.8
            print(nm,cn,'产能%.0f 固定%.0f 返利%.0f 折扣%.0f 花费%.0f 收入%.0f 净利%.0f 我方份额%.1f'%(cap,fixed,reb,disc,fixed+reb+disc,rev,ni,cs['A']),{a:round(b,1) for a,b in sorted(cs.items())})
            print('    需求/卖出/单品份额/出货:',['%s %.0f/%.0f/%.1f/%.0f'%(k[:2]+k[-2:],dem[k],sold[k],sh[k],ships[i]) for i,k in enumerate(SK)])
