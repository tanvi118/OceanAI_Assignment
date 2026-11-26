from forgeai.ingestion.loader import ingest
from forgeai.requirements.extractor import extract
from forgeai.groundability.analyzer import analyze
from forgeai.tools.registry import select
from pathlib import Path
BASE=Path(__file__).parents[1]
def test_ingest(): assert len(ingest(str(BASE/'demos/hr_policy/documents'))) == 3
def test_requirements_separate_behavior():
 d=ingest(str(BASE/'demos/hr_policy/documents')); r=extract((BASE/'demos/hr_policy/brief.txt').read_text(),d); assert 'attendance' in r.scope; assert all('evidence' not in x for x in r.scope); assert any('citations' in x for x in r.behavioral_requirements)
def test_groundability():
 d=ingest(str(BASE/'demos/hr_policy/documents')); r=extract((BASE/'demos/hr_policy/brief.txt').read_text(),d); g=analyze(r,d); assert any(x.topic=='attendance' for x in g); assert any(x.topic=='working hours' and x.status in {'SUPPORTED','PARTIALLY_SUPPORTED'} for x in g)
def test_tool_selection():
 t,_=select('HR policy assistant'); assert t==[]
 t,_=select('spare part catalogue CSV and calculate total price'); assert 'csv_lookup' in t and 'calculator' in t
def test_no_weather_for_hr(): assert 'weather' not in select('HR leave assistant')[0]

def test_ship_spares_csv_schema_groundability():
 d=ingest(str(BASE/'demos/ship_spares/documents'))
 brief='Build a ship spares procurement assistant for spare parts, catalogue, prices, stock and supplier facts using a CSV catalogue and supplier documents.'
 r=extract(brief,d); g={x.topic:x for x in analyze(r,d)}
 assert g['spare parts'].status == 'SUPPORTED'
 assert g['catalogue'].status == 'SUPPORTED'
 assert g['prices'].status == 'SUPPORTED'
 assert g['stock'].status in {'SUPPORTED','PARTIALLY_SUPPORTED'}
 assert g['supplier facts'].status in {'SUPPORTED','PARTIALLY_SUPPORTED'}
 assert any(e.get('evidence_type')=='csv_schema' for e in g['prices'].evidence)

def test_structured_stock_does_not_imply_live_inventory():
 d=ingest(str(BASE/'demos/ship_spares/documents'))
 r=extract('Build an assistant for real-time live warehouse inventory availability.',d)
 # The generic extractor may not promote this phrase to a topic, so explicitly
 # exercise the analyzer with the intended knowledge requirement.
 r.must_answer_topics=['real-time live warehouse inventory availability']
 g=analyze(r,d)[0]
 assert g.status in {'UNSUPPORTED','UNCERTAIN','PARTIALLY_SUPPORTED'}
 assert g.status != 'SUPPORTED'
