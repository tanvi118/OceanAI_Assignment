from pydantic import BaseModel
from typing import Any, Literal
Coverage=Literal['SUPPORTED','PARTIALLY_SUPPORTED','UNSUPPORTED','UNCERTAIN']
class Document(BaseModel): name:str; path:str; text:str; sha256:str
class Requirements(BaseModel):
    agent_name:str; purpose:str; scope:list[str]; audience:str; tone:str='professional'; must_answer_topics:list[str]; must_refuse_topics:list[str]; behavioral_requirements:list[str]; supported_capabilities:list[str]=[]; unsupported_capabilities:list[str]=[]; required_knowledge_sources:list[str]=[]; candidate_tools:list[str]=[]; output_expectations:str='Concise grounded answer with citations'; assumptions:list[str]=[]
class GroundingItem(BaseModel): topic:str; status:Coverage; score:float; evidence:list[dict[str,Any]]; reasoning:str; recommended_behavior:str
class AgentDefinition(BaseModel):
    name:str; purpose:str; system_prompt:str; behavioral_rules:list[str]; scope_boundaries:list[str]; refusal_policy:str; uncertainty_policy:str; citation_behavior:str; retrieval:dict[str,Any]; embedding:dict[str,Any]; tools:list[str]; tool_rationale:dict[str,str]; output_contract:dict[str,Any]; runtime:dict[str,Any]; provenance:dict[str,Any]
class EvalCase(BaseModel):
    case_id:str; category:str; question:str; expected_behavior:str; should_refuse:bool=False; expected_source_documents:list[str]=[]; expected_key_facts:list[str]=[]; grading_hints:list[str]=[]; difficulty:str='medium'; rationale:str
