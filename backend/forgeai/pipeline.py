from pathlib import Path
from uuid import uuid4
import json,time,shutil
from .ingestion.loader import ingest
from .requirements.extractor import extract
from .groundability.analyzer import analyze
from .generation.generator import generate,candidates
from .evals.generator import generate as gen_evals
from .runner.agent import answer
from .judging.judge import score,aggregate
from .optimizer.loop import optimize
RUNS=Path(__file__).resolve().parents[2]/'runs'; RUNS.mkdir(exist_ok=True)
def dump(p,x): p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(x,indent=2,default=str))
def build(brief,docs_folder,auto_approve=True):
 start=time.time(); rid='run_'+uuid4().hex[:10]; root=RUNS/rid; docs=ingest(docs_folder)
 src=root/'input'/'documents'; src.mkdir(parents=True,exist_ok=True)
 for d in docs: shutil.copy2(d.path,src/d.name)
 docs=ingest(src); req=extract(brief,docs); ground=analyze(req,docs)
 req.supported_capabilities=[g.topic for g in ground if g.status in {'SUPPORTED','PARTIALLY_SUPPORTED'}]; req.unsupported_capabilities=[g.topic for g in ground if g.status in {'UNSUPPORTED','UNCERTAIN'}]
 evals=gen_evals(req,ground,docs,24); scores={}
 for name in candidates(req):
  a=generate(req,ground,docs,rid,name); rs=[score(c,answer(c.question,docs,a)) for c in evals[:8]]; scores[name]=aggregate(rs)['overall']
 winner=max(scores,key=lambda k:(scores[k], {'evidence-first':3,'precision-first':2,'concise-policy-first':1}[k])); agent=generate(req,ground,docs,rid,winner)
 def run_eval(a):
  results=[]
  for c in evals:
   r=score(c,answer(c.question,docs,a)); r['category']=c.category; results.append(r)
  return {'results':results,'aggregate':aggregate(results)}
 initial=run_eval(agent); agent,final,timeline=optimize(agent,evals,run_eval)
 ledger=[{'question':c.question,'case_id':c.case_id,'retrieved_chunks':r['retrieved'],'answer':r['answer'],'expected_facts':c.expected_key_facts,'judge':{'passed':r['passed'],'reason':r['judge_reason']},'failure_diagnosis':r['failure_category']} for c,r in zip(evals,final['results'])]
 trust={'document_coverage':round(sum(g.status in {'SUPPORTED','PARTIALLY_SUPPORTED'} for g in ground)/max(1,len(ground)),3),'retrieval_success':final['aggregate']['retrieval'],'groundedness':final['aggregate']['groundedness'],'refusal_correctness':final['aggregate']['refusal'],'eval_diversity':round(len(set(c.category for c in evals))/8,3),'unresolved_failures':len([r for r in final['results'] if not r['passed']])}
 artifacts={'brief':brief,'requirements':req.model_dump(),'groundability':[g.model_dump() for g in ground],'agent':agent.model_dump(),'eval_set':[e.model_dump() for e in evals],'initial':initial,'final':final,'optimization':timeline,'prompt_tournament':{'scores':scores,'winner':winner,'tie_breaker':'overall score, then evidence-first > precision-first > concise-policy-first'},'trust':trust,'budget':{'model_calls':0,'fallback_calls':len(evals)*(1+len(candidates(req))),'elapsed_seconds':round(time.time()-start,3),'approx_cost_usd':0.0,'note':'No external LLM key configured; grounded local fallback used.'},'ledger':ledger}
 for k,v in artifacts.items(): dump(root/(k+'.json'),v)
 dump(root/'input/documents.json',[{'name':d.name,'path':d.path,'sha256':d.sha256} for d in docs]); (root/'input/brief.txt').write_text(brief)
 return {'run_id':rid,'run_dir':str(root),'status':'complete','initial':initial['aggregate'],'final':final['aggregate'],'winner':winner,'trust':trust}
def load_run(rid):
 root=RUNS/rid
 if not root.exists(): raise FileNotFoundError(rid)
 def j(n): return json.loads((root/(n+'.json')).read_text())
 return {n:j(n) for n in ['requirements','groundability','agent','eval_set','initial','final','optimization','prompt_tournament','trust','budget','ledger']}
def chat_run(rid,question):
 data=load_run(rid); docs=ingest(RUNS/rid/'input'/'documents'); from .models import AgentDefinition
 return answer(question,docs,AgentDefinition.model_validate(data['agent']))
def regression(rid,updated_docs):
 old=load_run(rid); docs=ingest(updated_docs); from .models import AgentDefinition,EvalCase
 agent=AgentDefinition.model_validate(old['agent']); cases=[EvalCase.model_validate(x) for x in old['eval_set']]
 new=[]
 for c in cases:
  r=score(c,answer(c.question,docs,agent)); r['category']=c.category; new.append(r)
 oldr=old['final']['results']; groups={'newly_failing':[],'newly_passing':[],'unchanged_passing':[],'unchanged_failing':[]}
 for c,a,b in zip(cases,oldr,new):
  key='unchanged_passing' if a['passed'] and b['passed'] else 'newly_failing' if a['passed'] and not b['passed'] else 'newly_passing' if not a['passed'] and b['passed'] else 'unchanged_failing'
  groups[key].append({'case_id':c.case_id,'question':c.question,'old_passed':a['passed'],'new_passed':b['passed'],'new_reason':b['judge_reason']})
 report={'previous_run':rid,'updated_docs':str(updated_docs),'aggregate':aggregate(new),'groups':groups,'results':new,'likely_cause':'Document changes altered retrievable evidence or support for old evaluation expectations.'}
 out=RUNS/rid/f'regression_{int(time.time())}.json'; dump(out,report); return report
