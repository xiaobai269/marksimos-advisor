"""第 3 轮方案推演：以阶段 2 各细分份额（缺货单品还原成真实需求）为起点，按价格、价值、形象、知名度变化推算。
用法：python -I 工具/第3轮推演.py 轮次/第2轮/marksimos_阶段2_公司A.json
低端弹性取水平回归和近期实际降价效果的折中；高端感知用阶段 0→2 的 16 个高端差分样本回归。T11 配方成本、对手动作、知名度都是假设；销售团队、终端、折扣只算花钱、不算效果。只能比较方案，不能当预测。
2026-12-15 按 Neon 评审修正（已用原始数据核实）：缺货归一化校准到阶段 2 实际、Aa_1 货架价比例、感知公式、补库周数。
"""
import json,sys,math
sys.stdout.reconfigure(encoding='utf-8')
d=json.load(open(sys.argv[1],encoding='utf-8'))['data']; mt=d['report/market_trends']['SKU']
G=['PriceSensitive','Pretenders','Moderate','GoodLife','Ultimate','Pragmatic'];K=['priceSensitive','pretenders','moderate','goodLife','ultimate','pragmatic']
# lnP, 价值/10, 形象/10, ln知名度
B=[(-5.5,.1,.2,.8),(-4.5,.1,.3,.9),(-3.5,.3,.2,.9),(-1.2,.45,.28,.7),(-.3,.25,.45,.8),(-.8,.55,.05,.8)]
VOL=[d['report/segment_distribution']['marketSaleVolume'][-1][k] for k in K]
S={s['SKUName']:s['data'] for c in d['report/company_status_2'] for s in c['SKU']}
CO={s['SKUName']:c['companyName'] for c in d['report/company_status_2'] for s in c['SKU']}
vs={n:[[q['value'] for q in [x for x in mt['volumeShareIn%sSegment'%g] if x['SKUName']==n][0]['data']] for g in G] for n in S}
BASE={}
for n,p in S.items():
    a,b=p[-2],p[-1]; up=1+b['lostSalesVolumeDueToOOSStdPack']/b['marketSalesVolumeStdPack']; r=[]
    for i in range(6):
        v=vs[n][i][-1]*up
        if n in('AOLIV_1','AOLIV_2','BSOFE_1') and i>=3:   # 缺货把极致/实用型挤到接近 0：用阶段 1 份额按变化外推
            c=B[i]; v=vs[n][i][-2]*math.exp(c[0]*math.log(b['averageNetMarketPriceStdPack']/a['averageNetMarketPriceStdPack'])+c[1]*(b['valuePerception']-a['valuePerception'])/10+c[2]*(b['imagePerception']-a['imagePerception'])/10+c[3]*math.log(b['awareness']/a['awareness']))
        r.append(v)
    if n in('AOLIV_1','AOLIV_2','BSOFE_1'):                # 缩放到 销量+缺货
        vv=[d['report/segment_distribution']['marketSaleVolume'][-1][k] for k in K]; t=sum(x*y/100 for x,y in zip(r,vv)); f=(b['marketSalesVolumeStdPack']*up)/t; r=[x*f for x in r]
    BASE[n]=r
GR=[1.04,1.04,1.01,.98,1,1]                              # 各细分自然增长（假设）
V2=[d['report/segment_distribution']['marketSaleVolume'][-1][k] for k in K]
OOS={n:p[-1]['lostSalesVolumeDueToOOSStdPack'] for n,p in S.items()}
for n in S:                                                # 各细分总需求 = 实际销量 + 流失的 40% 缺货
    w=[BASE[n][i]*V2[i] for i in range(6)]; t=sum(w)
    for i in range(6): VOL[i]+=.4*OOS[n]*w[i]/t
def ration(A,VOL,sup):
    sold={n:0 for n in A}; left=list(VOL); act=set(A)
    for _ in range(8):                                     # 缺货的需求 60% 转买别的，其余流失
        t=[sum(A[m][i] for m in act) or 1 for i in range(6)]; nl=[0]*6
        for n in list(act):
            w=[left[i]*A[n][i]/t[i] for i in range(6)]; q=sum(w); ok=min(q,max(0,sup.get(n,1e9)-sold[n])); sold[n]+=ok
            if ok<q-1e-6:
                act.discard(n); nl=[x+.6*y*(1-ok/q) for x,y in zip(nl,w)]
        left=nl
        if sum(left)<1: break
    return sold
ACT={n:p[-1]['marketSalesVolumeStdPack'] for n,p in S.items()}
for _ in range(60):                                        # 校准：同样供应下，模型要能重现阶段 2 的实际销量
    so=ration(BASE,VOL,{n:ACT[n] for n in S if OOS[n]>1}); de={n:sum(VOL[i]*BASE[n][i]/sum(BASE[m][i] for m in S) for i in range(6)) for n in S}
    for n in S:
        f=(ACT[n]/so[n]) if OOS[n]<=1 else (ACT[n]+OOS[n])/de[n]
        BASE[n]=[x*f**.6 for x in BASE[n]]
VOL=[v*g for v,g in zip(VOL,GR)]
MU=1.418*.98
def sim(our,comp,cap):
    net={};A={}
    for n,p in S.items():
        q=p[-1]; p0=q['averageNetMarketPriceStdPack']
        if n in our: pr,dv,di,aw,_=our[n]; net[n]=pr; la=math.log(aw/q['awareness'])
        else: m,dv,di,am=comp.get(n,(1,0,0,1)); net[n]=p0*m; la=math.log(am)
        A[n]=[BASE[n][i]*math.exp(B[i][0]*math.log(net[n]/p0)+B[i][1]*dv/10+B[i][2]*di/10+B[i][3]*la) for i in range(6)]
    sup={**cap,**{n:o[4] for n,o in our.items()}}
    dem={n:sum(VOL[i]*A[n][i]/sum(A[m][i] for m in A) for i in range(6)) for n in A}
    sold=ration(A,VOL,sup)
    T=sum(sold[n]*net[n] for n in sold); sh={n:sold[n]*net[n]/T*100 for n in sold}; cs={}
    for n in sh: cs[CO[n]]=cs.get(CO[n],0)+sh[n]
    return dem,sold,net,sh,cs
# 对手情景：价格倍数、价值、形象、知名度倍数；供应上限（标准包）
CAP={'CASAH_3':260,'EOSAK_1':230,'EOSAK_2':90,'DOREX_1':110,'DOREX_2':170,'BJUNE_1':170,'BSOFE_1':110,'DOYAL_1':95,'DOYAL_2':95,'CCHIN_1':60}
CALM={'BSOFE_1':(1.1,8,8,1),'DOYAL_1':(1.1,6,6,1.03),'DOYAL_2':(1.1,6,6,1.03),'EASHA_1':(1.25,12,10,1.05),'CCHIN_1':(1.1,6,5,1)}
HOT={'BSOFE_1':(.85,14,12,1.2),'DOYAL_1':(1,11,10,1.1),'DOYAL_2':(1,11,10,1.1),'EASHA_1':(1.1,15,14,1.15),'CCHIN_1':(1,9,8,1.05),'CASAH_3':(.92,0,0,1),'EOSAK_1':(.94,0,0,1),'DOREX_2':(.96,0,0,1),'BOBOB_2':(.88,-3,-3,1),'BOBOB_3':(.88,-3,-3,1),'DOPOL_2':(.8,0,0,1)}
MID={k:tuple((a+b)/2 for a,b in zip(CALM.get(k,(1,0,0,1)),HOT[k])) for k in HOT}
HCAP={**CAP,'CASAH_3':330,'EOSAK_1':260,'EOSAK_2':130,'DOREX_2':230,'BSOFE_1':150,'DOYAL_1':120,'DOYAL_2':120}
# 每个情景：对手、对手供应、Aa_1 货架价相对建议零售价的倍数（阶段 -3 到 1 是 0.94-0.97；阶段 2 的 1.16 是混了旧高价货）、Aa_1 经销商接货相对上轮 162 的倍数
SC=(('偏差',HOT,HCAP,1.03,1.0),('中等',MID,{k:(CAP[k]+HCAP[k])/2 for k in CAP},.98,1.2),('偏好',CALM,CAP,.95,1.4))
SK=['APONE_1','APONE_2','APONE_3','ACOOP_1','AOLIV_1','AOLIV_2'];F=[1,.5,1,2,1,1]
FS=[162.4,0,0,0,0,0];TS=[70.1,.6,9.7,0,0,0];OLD=[1.34,0,0,0,0,0]
COST={'1/1':1.37,'4/6':3.04,'4/5':2.78,'9/10':5.65,'9/11':5.92,'10/12':7.4,'11/12':8.6,'11/13':9.0}   # 每标准包；T10、T11 是估算
PQ={'9/10':(9,10),'9/11':(9,11),'10/12':(10,12),'11/12':(11,12),'11/13':(11,13)}
def run(p,names=SC,verbose=True,kc=1.0):
    out=[]
    std=[x*f for x,f in zip(p['prod'],F)]; cap=sum(std); ot=max(0,cap-510)
    for nm,C,cp,mk,kk in names:
        our={}; cst=[]
        for i,k in enumerate(SK):
            q=S[k][-1]; px=p['pr'][i]/F[i]*(1.418*mk if i==0 else MU); c=COST[p['rec'][i]]*(kc if p['rec'][i][:2] in('10','11') else 1); cst.append(c); dv=di=0
            if i>=3:
                t,g=PQ[p['rec'][i]]; dt=t-9; dq=g-q['ingredientsQualityIndex']; l=math.log(px/q['averageNetMarketPriceStdPack']); da=(p['aw'][i]-q['awareness'])/10
                dv=1.15*dq+4.34*dt-22.4*l+3.7*da; di=1.75*dq+2.29*dt-.55*l+3.7*da
            our[k]=(px,dv,di,p['aw'][i],(min(FS[i]+std[i],162*kk) if i==0 else FS[i]+std[i])+TS[i])
        dem,sold,net,sh,cs=sim(our,C,cp); rev=cogs=disc=inv=0; ship=[]
        for i,k in enumerate(SK):
            tgt=min(dem[k],sold[k]*1.2)*2.5/13; q=max(0,min(FS[i]+std[i],sold[k]+tgt-TS[i]))
            if i==0: q=min(q,162*kk)
            ship.append(q); o=min(q,FS[i]); r=q*p['pr'][i]/F[i]; rev+=r; cogs+=o*OLD[i]+(q-o)*cst[i]; disc+=r*p['disc'][i]/100; inv+=(FS[i]+std[i]-q)*cst[i]
        reb=sum(sold[k]*net[k] for k in SK)*.02; fx=p['tc']+sum(p['sf'])+sum(p['ad'])+sum(p['tr']); cogs+=ot*.27*(sum(a*b for a,b in zip(std,cst))/cap)
        op=rev-cogs-inv*.06-fx-reb-disc-157.6; ni=op*1.03*.8; out.append((cs['A'],ni,fx+reb+disc))
        if verbose:
            print(nm,'产能%.0f 固定%.0f 返利折扣%.0f 花费%.0f 收入%.0f 净利%.0f 份额%.1f'%(cap,fx,reb+disc,fx+reb+disc,rev,ni,cs['A']),{a:round(b,1) for a,b in sorted(cs.items())}); print('   需求/卖出/净价/份额/出货',['%s %.0f/%.0f/%.1f/%.1f/%.0f'%(k[:2]+k[-2:],dem[k],sold[k],net[k],sh[k],ship[i]) for i,k in enumerate(SK)])
    return out
base=dict(tc=0,sf=[40,32,36],rec=['1/1','4/6','4/5','9/11','9/10','9/10'],prod=[90,50,60,65,90,75],pr=[3.6,3.2,4.9,24,10.5,10.8],ad=[18,5,10,60,38,32],tr=[22,8,14,30,25,22],disc=[0,0,0,0,0,0],aw=[47,44,45,67,55,50])
if __name__=='__main__':
    print('基准'); run(base)
    def show(t,p,kc=1): print(t,[(round(a,1),round(b)) for a,b,_ in run(p,SC,False,kc)])
    print('\nAa_1 调价（偏差/中等/偏好：份额,净利）')
    for f in(3.0,3.3,3.45,3.6,3.8,4.0): show(f,{**base,'pr':[f]+base['pr'][1:]})
    print('\nAb_1 配方 x 出厂价（大包）')
    for rec,kc in(('9/11',1),('11/13',.9),('11/13',1),('11/13',1.15)):
        for f in(21,24,27,30,34,38): show((rec,kc,f),{**base,'rec':base['rec'][:3]+[rec,'9/10','9/10'],'pr':base['pr'][:3]+[f]+base['pr'][4:]},kc)
    print('\nAc 配方 x 出厂价')
    for rec in(['9/10','9/10'],['9/11','9/11'],['9/10','11/13'],['11/12','11/13']):
        for m in(9.5,10.5,11.5,12.5,14): show((rec,m),{**base,'rec':base['rec'][:4]+rec,'pr':base['pr'][:4]+[m,m+.3]})
