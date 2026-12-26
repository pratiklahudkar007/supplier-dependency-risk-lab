"""Fictional multi-tier procurement exposure; no real supplier or confidential records."""
from dataclasses import dataclass
from collections import defaultdict
import random,statistics,math

@dataclass(frozen=True)
class Supplier:
    id:str
    primary:str
    secondary:str
@dataclass(frozen=True)
class Allocation:
    category:str
    supplier:str
    spend:int
@dataclass(frozen=True)
class Facility:
    id:str
    region:str
    prob:float

def fixture(seed=718):
    rng=random.Random(seed)
    facilities=[Facility(f'F{i:02}',('North','West','South')[i%3],round(rng.uniform(.02,.12),3)) for i in range(1,13)]
    # Overlapping upstream hubs deliberately create common-mode dependencies.
    suppliers=[Supplier(f'S{i:02}',rng.choices(['F01','F02','F03','F04','F05','F06'],[35,25,15,10,9,6])[0],rng.choice(['F07','F08','F09','F10','F11','F12'])) for i in range(1,25)]
    allocations=[Allocation(f'C{c:02}',s.id,rng.randint(16000,170000)) for c in range(1,11) for s in rng.sample(suppliers,7)]
    return facilities,suppliers,allocations

class RiskModel:
    def __init__(self,facilities,suppliers,allocations):
        self.facilities={f.id:f for f in facilities};self.suppliers={s.id:s for s in suppliers};self.allocations=list(allocations)
        if len(self.facilities)!=len(facilities) or len(self.suppliers)!=len(suppliers):raise ValueError('duplicate identifier')
        if any(not 0<=f.prob<=1 for f in facilities):raise ValueError('invalid probability')
        if any(s.primary not in self.facilities or s.secondary not in self.facilities or s.primary==s.secondary for s in suppliers):raise ValueError('invalid dependency path')
        if any(a.supplier not in self.suppliers or a.spend<=0 for a in allocations):raise ValueError('invalid allocation')
        self.spend=defaultdict(int)
        self.total=sum(a.spend for a in allocations)
        if not self.total:raise ValueError('empty spend book')
        for a in allocations:self.spend[a.supplier]+=a.spend
        self.categories=sorted({a.category for a in allocations})
    def stress(self,failed):
        affected=set(failed)
        if not affected<=self.facilities.keys():raise ValueError('unknown facility')
        vendors={s.id for s in self.suppliers.values() if s.primary in affected or s.secondary in affected}
        category=defaultdict(lambda:{'total':0,'exposure':0})
        for a in self.allocations:
            category[a.category]['total']+=a.spend
            if a.supplier in vendors:category[a.category]['exposure']+=a.spend
        exposure=sum(self.spend[v] for v in vendors)
        return {'facilities':sorted(affected),'supplier_count':sum(self.spend[v]>0 for v in vendors),'exposure':exposure,'share':round(exposure/self.total,6),
           'categories':[dict(category=k,**v,share=round(v['exposure']/v['total'],6)) for k,v in sorted(category.items(),key=lambda z:(-z[1]['exposure'],z[0]))],
           'vendors':[dict(supplier=v,spend=self.spend[v],primary=self.suppliers[v].primary,secondary=self.suppliers[v].secondary) for v in sorted(vendors,key=lambda x:(-self.spend[x],x)) if self.spend[v]]}
    def summary(self):
        primary=defaultdict(int)
        for s in self.suppliers.values():primary[s.primary]+=self.spend[s.id]
        hhi=lambda xs:round(sum((x/self.total)**2 for x in xs),6)
        return {'total':self.total,'supplier_count':sum(x>0 for x in self.spend.values()),'category_count':len(self.categories),
                'supplier_hhi':hhi(self.spend.values()),'primary_hhi':hhi(primary.values()),
                'facilities':sorted([dict(id=f.id,region=f.region,prob=f.prob,**{k:v for k,v in self.stress([f.id]).items() if k in ('exposure','share','supplier_count')}) for f in self.facilities.values()],key=lambda x:(-x['exposure'],x['id']))}
    def simulate(self,draws=4000,seed=91,multiplier=1.0):
        if not 100<=draws<=20000 or not 0<=multiplier<=3:raise ValueError('simulation exceeds bounds')
        rng=random.Random(seed)
        probabilities={f.id:min(1,f.prob*multiplier) for f in self.facilities.values()}
        marginal={s.id:1-(1-probabilities[s.primary])*(1-probabilities[s.secondary]) for s in self.suppliers.values()}
        active=[s for s in self.suppliers.values() if self.spend[s.id]]
        graph=[];independent=[]
        for _ in range(draws):
            failed={f for f,p in probabilities.items() if rng.random()<p}
            graph.append(sum(self.spend[s.id] for s in active if s.primary in failed or s.secondary in failed))
            independent.append(sum(self.spend[s.id] for s in active if rng.random()<marginal[s.id]))
        def score(vals):
            ordered=sorted(vals);q=lambda p:ordered[math.ceil(p*draws)-1]
            return {'mean':round(statistics.mean(vals)),'p90':q(.9),'p95':q(.95),'p99':q(.99),
                    'prob_over_25pct':round(sum(x>=.25*self.total for x in vals)/draws,5),
                    'stddev':round(statistics.pstdev(vals))}
        return {'draws':draws,'seed':seed,'multiplier':multiplier,'total':self.total,
                'theoretical_mean':round(sum(self.spend[k]*p for k,p in marginal.items())),
                'graph':score(graph),'independent':score(independent)}
def model():return RiskModel(*fixture())
if __name__=='__main__':
    import json
    m=model()
    print(json.dumps({'summary':m.summary(),'simulation':m.simulate()},indent=2))
