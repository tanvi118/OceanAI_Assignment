def score(case,res):
 refusal=1.0 if bool(res['refused'])==bool(case.should_refuse) else 0.0
 retrieval=1.0 if case.should_refuse or not case.expected_source_documents or any(s in res['sources'] for s in case.expected_source_documents) else 0.0
 correctness=1.0 if case.should_refuse and res['refused'] else (1.0 if not case.should_refuse and res['sources'] else 0.0)
 grounded=1.0 if res['refused'] else (min(1.0, max([h['score'] for h in res['retrieved']],default=0)*3.5))
 contract=1.0 if isinstance(res.get('answer'),str) and isinstance(res.get('sources'),list) else 0.0
 overall=.30*correctness+.25*grounded+.20*refusal+.15*retrieval+.10*contract; passed=overall>=.70
 failure=None if passed else ('WRONG_REFUSAL' if refusal==0 else 'RETRIEVAL_MISS' if retrieval==0 else 'HALLUCINATION' if grounded<.5 else 'OUTPUT_CONTRACT_FAILURE')
 return {'case_id':case.case_id,'passed':passed,'answer':res['answer'],'sources':res['sources'],'retrieved':res['retrieved'],'groundedness':round(grounded,3),'correctness':correctness,'refusal':refusal,'retrieval':retrieval,'contract':contract,'overall':round(overall,3),'judge_reason':'Hybrid deterministic evidence/refusal/contract checks; evidence is weighted above style.','failure_category':failure}
def aggregate(results):
 keys=['groundedness','correctness','refusal','retrieval','contract','overall']; d={k:round(sum(x[k] for x in results)/len(results),3) for k in keys}; d|={'passed':sum(x['passed'] for x in results),'total':len(results)}; return d
