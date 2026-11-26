from fastapi import FastAPI,HTTPException,UploadFile,File,Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pathlib import Path
from tempfile import TemporaryDirectory
from forgeai.pipeline import build,load_run,RUNS,chat_run,regression

app=FastAPI(title="ForgeAI V4 API")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

class Build(BaseModel):
    brief:str
    docs_path:str
    auto_approve:bool=True
class Chat(BaseModel):
    run_id:str
    question:str

@app.get("/health")
def health(): return {"ok":True,"version":"4.0","regression_upload":True}

@app.post("/api/build")
def do_build(x:Build):
    try:return build(x.brief,x.docs_path,x.auto_approve)
    except Exception as e: raise HTTPException(400,str(e))

@app.get("/api/runs")
def runs():
    out=[]
    for p in sorted(RUNS.glob("run_*"),reverse=True):
        try:
            d=load_run(p.name)
            out.append({"run_id":p.name,"agent_name":d["requirements"]["agent_name"],"quality":d["final"]["aggregate"]["overall"],"passed":d["final"]["aggregate"]["passed"],"total":d["final"]["aggregate"]["total"]})
        except Exception: out.append({"run_id":p.name})
    return out

@app.get("/api/runs/{rid}")
def run(rid:str):
    try:return load_run(rid)
    except Exception as e: raise HTTPException(404,str(e))

@app.post("/api/chat")
def chat(x:Chat):
    try:return chat_run(x.run_id,x.question)
    except Exception as e: raise HTTPException(400,str(e))

@app.post("/api/regression/upload")
async def regress_upload(run_id:str=Form(...), files:list[UploadFile]=File(...)):
    if not files: raise HTTPException(400,"Upload at least one updated document")
    try:
        with TemporaryDirectory(prefix="forgeai_regression_") as td:
            root=Path(td)
            for f in files:
                name=Path(f.filename or "document").name
                if not name or name.startswith("."): continue
                (root/name).write_bytes(await f.read())
            return regression(run_id,root)
    except Exception as e: raise HTTPException(400,str(e))
