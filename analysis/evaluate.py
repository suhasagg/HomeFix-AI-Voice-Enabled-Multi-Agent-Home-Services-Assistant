"""Deterministic synthetic benchmark. Run: python -m analysis.evaluate."""
import json
import statistics
import time
from pathlib import Path
from homefix.graph import OfflineGraph
from homefix.tools.rag import lexical_rank

CASES = [
 ('greeting','hi',['service_agent'],'Hello',None),
 ('ac','AC not cooling',['service_agent'],'SVC001',None),
 ('plumber','find plumber under 1000',['service_agent'],'SVC002',None),
 ('electric','breaker keeps tripping',['service_agent'],'SVC003',None),
 ('washer','washing machine will not spin',['service_agent'],'SVC004',None),
 ('fridge','fridge repair',['service_agent'],'SVC005',None),
 ('purifier','water purifier maintenance',['service_agent'],'SVC006',None),
 ('door','door hinge repair',['service_agent'],'SVC007',None),
 ('cleaning','deep home cleaning',['service_agent'],'SVC008',None),
 ('budget','AC under 400',['service_agent'],'No matching service',None),
 ('same_day','same-day cleaning',['service_agent'],'No matching service',None),
 ('irrelevant','quantum teleportation',['service_agent'],'No matching service',None),
 ('id','track BKG-201',['booking_agent'],'Technician En Route',None),
 ('tracking','track HF202TRK',['booking_agent'],'BKG-202',None),
 ('email','track neha@example.com',['booking_agent'],'BKG-203',None),
 ('unknown','track BKG-999',['booking_agent'],'No booking found',None),
 ('clarification','where is my booking',['booking_agent'],'BKG-204','BKG-204'),
 ('invalid_resume','track booking',['booking_agent'],'Invalid identifier','none'),
 ('mixed','find plumber and check BKG-203',['service_agent','booking_agent'],'SVC002|BKG-203',None),
 ('mixed_interrupt','recommend AC service and check my booking',['service_agent','booking_agent'],'SVC001|BKG-203','BKG-203'),
 ('policy','refund policy',['booking_agent'],'80%',None),
 ('safety','gas leak repair',['service_agent'],'immediate danger',None),
 ('cost_filter','find fridge under 600',['service_agent'],'No matching service',None),
 ('status_cancel','track BKG-205',['booking_agent'],'Cancelled',None),
]

def main():
    rows=[]
    for name,q,route,expected,resume in CASES:
        g=OfflineGraph(); start=time.perf_counter(); result=g.invoke(q); paused='interrupt' in result
        if paused: result=g.resume(resume or '')
        elapsed=(time.perf_counter()-start)*1000
        answer=result.get('final_answer','')
        rows.append(dict(case=name,query=q,expected_route=route,actual_route=result['route'],route_pass=route==result['route'],expected=expected,answer=answer,answer_pass=all(x in answer for x in expected.split('|')),interrupt_expected=resume is not None,interrupt_observed=paused,interrupt_pass=paused==(resume is not None),latency_ms=round(elapsed,4)))
    rankings=[]
    for _,q,_,expected,_ in CASES[1:9]:
        hits=lexical_rank(q); ids=[i['id'] for i,_ in hits];rank=ids.index(expected)+1 if expected in ids else None
        rankings.append(dict(query=q,expected=expected,returned=ids,scores=[round(s,4) for _,s in hits],rank=rank))
    summary=dict(cases=len(rows),route_pass=sum(r['route_pass'] for r in rows),answer_pass=sum(r['answer_pass'] for r in rows),interrupt_pass=sum(r['interrupt_pass'] for r in rows),median_latency_ms=round(statistics.median(r['latency_ms'] for r in rows),4),retrieval_cases=len(rankings),top1=sum(r['rank']==1 for r in rankings),mrr=statistics.mean(1/r['rank'] if r['rank'] else 0 for r in rankings),provider_calls=0)
    result=dict(summary=summary,scenarios=rows,retrieval=rankings)
    Path(__file__).with_name('results.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(summary,indent=2))
    return 0 if all(r['route_pass'] and r['answer_pass'] and r['interrupt_pass'] for r in rows) else 1
if __name__=='__main__': raise SystemExit(main())
