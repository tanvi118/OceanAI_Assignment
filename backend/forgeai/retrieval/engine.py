from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
class Retriever:
 def __init__(self,docs,chunk_size=700,overlap=100):
  self.chunks=[]
  for d in docs:
   for i in range(0,len(d.text),max(1,chunk_size-overlap)): self.chunks.append({'document':d.name,'text':d.text[i:i+chunk_size]})
  self.v=TfidfVectorizer(stop_words='english',ngram_range=(1,2)); self.m=self.v.fit_transform([c['text'] for c in self.chunks])
 def search(self,q,k=4):
  s=cosine_similarity(self.v.transform([q]),self.m).flatten(); ids=s.argsort()[::-1][:k]; return [{**self.chunks[i],'score':round(float(s[i]),3)} for i in ids if s[i]>.01]
