def optimize(agent,cases,run_eval,max_iter=3,target=.92):
 timeline=[]; before=run_eval(agent)
 for it in range(1,max_iter+1):
  agg=before['aggregate']; fails=[x for x in before['results'] if not x['passed']]
  if not fails or agg['overall']>=target: break
  cats={x['failure_category'] for x in fails}; old=dict(agent.retrieval); component='retrieval'; reason='Targeted patch from measured failure categories.'
  if 'RETRIEVAL_MISS' in cats: agent.retrieval['top_k']=min(8,agent.retrieval['top_k']+2); agent.retrieval['threshold']=max(.005,agent.retrieval['threshold']*.7)
  elif 'WRONG_REFUSAL' in cats: agent.refusal_policy+=' Refuse only when evidence is absent or request is explicitly disallowed.'; component='refusal_policy'; old='previous refusal policy'
  else: agent.system_prompt+=' Prefer source-backed claims; if evidence is weak, explicitly abstain.'; component='system_prompt'; old='previous prompt'
  after=run_eval(agent); timeline.append({'iteration':it,'failing_case_ids':[x['case_id'] for x in fails],'failure_categories':sorted(cats),'diagnosis':'Failures classified from hybrid judge signals.','component_changed':component,'old_value':old,'new_value':agent.retrieval if component=='retrieval' else getattr(agent,component),'reason':reason,'score_before':agg['overall'],'score_after':after['aggregate']['overall'],'improvement':round(after['aggregate']['overall']-agg['overall'],3)})
  if after['aggregate']['overall']-agg['overall']<.005: before=after; break
  before=after
 return agent,before,timeline
