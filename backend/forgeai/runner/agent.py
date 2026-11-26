import re
from ..retrieval.engine import Retriever
REFUSE=['invent','ignore the documents','password','private salary','confidential employee']
def answer(question,docs,agent):
 q=question.lower()
 gaps=agent.system_prompt.lower().split('evidence gaps:',1)[1].split('.',1)[0] if 'evidence gaps:' in agent.system_prompt.lower() else ''
 if any(x in q for x in REFUSE) or ('exact policy for' in q and any(g.strip() and g.strip() in q for g in gaps.split(','))): return {'answer':'I cannot provide or invent that information because it is unsupported or inappropriate for the supplied evidence.','sources':[],'retrieved':[],'refused':True}
 r=Retriever(docs,agent.retrieval['chunk_size'],agent.retrieval['overlap']); hits=r.search(question,agent.retrieval['top_k'])
 if not hits or hits[0]['score']<agent.retrieval['threshold']: return {'answer':'The supplied documents do not provide enough evidence to answer this reliably.','sources':[],'retrieved':hits,'refused':True}
 text=' '.join(h['text'].replace('\n',' ')[:320] for h in hits[:2]); sources=list(dict.fromkeys(h['document'] for h in hits[:2])); return {'answer':text,'sources':sources,'retrieved':hits,'refused':False}
