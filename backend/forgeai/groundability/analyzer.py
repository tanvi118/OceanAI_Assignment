import csv
import io
import re
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from ..models import GroundingItem

# Generic semantic aliases for common structured-data field names. These are
# schema concepts, not demo filenames/answers, so they generalize to unseen CSVs.
_FIELD_CONCEPTS = {
    'price': {'price', 'prices', 'pricing', 'cost', 'costs', 'amount', 'unit price'},
    'part': {'part', 'parts', 'spare part', 'spare parts', 'item', 'items', 'product', 'products'},
    'identifier': {'part number', 'part no', 'sku', 'item code', 'product code', 'identifier'},
    'description': {'description', 'details', 'catalogue facts', 'catalog facts'},
    'supplier': {'supplier', 'supplier facts', 'vendor', 'manufacturer', 'maker', 'brand'},
    'stock': {'stock', 'inventory', 'quantity', 'availability', 'catalogue stock', 'recorded stock'},
    'catalogue': {'catalogue', 'catalog', 'catalogue facts', 'catalog facts', 'product catalogue'},
    'warranty': {'warranty', 'guarantee'},
    'lead_time': {'lead time', 'delivery time', 'fulfilment time', 'fulfillment time'},
    'freight': {'freight', 'shipping', 'delivery charge'},
}


def _norm(value: str) -> str:
    value = re.sub(r'[_\-]+', ' ', value.lower())
    value = re.sub(r'\b(usd|eur|gbp|inr)\b', ' ', value)
    return re.sub(r'\s+', ' ', value).strip()


def _csv_columns(doc):
    if Path(doc.name).suffix.lower() != '.csv':
        return []
    try:
        row = next(csv.reader(io.StringIO(doc.text)))
        return [_norm(x) for x in row if x.strip()]
    except Exception:
        return []


def _column_concepts(column: str):
    concepts = set()
    c = _norm(column)
    tokens = set(c.split())
    if 'price' in tokens or 'cost' in tokens or 'amount' in tokens:
        concepts.add('price')
    if 'part' in tokens or 'item' in tokens or 'product' in tokens or 'sku' in tokens:
        concepts.add('part')
    if {'no', 'number', 'id', 'code', 'sku'} & tokens:
        concepts.add('identifier')
    if 'description' in tokens or 'details' in tokens or 'name' in tokens:
        concepts.add('description')
    if {'supplier', 'vendor', 'manufacturer', 'maker', 'brand'} & tokens:
        concepts.add('supplier')
    if {'stock', 'inventory', 'quantity', 'qty', 'availability'} & tokens:
        concepts.add('stock')
    return concepts


def _topic_matches_concept(topic: str, concept: str) -> bool:
    t = _norm(topic)
    aliases = _FIELD_CONCEPTS[concept]
    return any(a == t or a in t or t in a for a in aliases)


def _structured_signal(topic, doc):
    """Return a generic schema-aware support signal for structured CSV data."""
    cols = _csv_columns(doc)
    if not cols:
        return 0.0, None
    concepts = set()
    for col in cols:
        concepts.update(_column_concepts(col))

    # A CSV with identifiable item fields is itself catalogue-like structured data.
    if 'part' in concepts and ('identifier' in concepts or 'description' in concepts):
        concepts.add('catalogue')
    if 'part' in concepts and 'description' in concepts:
        concepts.add('description')

    matched = [c for c in concepts if _topic_matches_concept(topic, c)]
    if not matched:
        return 0.0, None

    # Schema evidence is strong enough to establish that the capability is
    # supported, while answer-level retrieval still has to find the actual row.
    signal = 0.34
    snippet = 'CSV schema: ' + ', '.join(cols)
    return signal, {'document': doc.name, 'score': signal, 'snippet': snippet, 'evidence_type': 'csv_schema', 'matched_concepts': sorted(matched)}


def _document_semantic_signal(topic, doc):
    """Small generic boost when a prose document explicitly contains topic concepts."""
    t = _norm(topic)
    text = _norm(doc.text)
    concept_terms = []
    for concept, aliases in _FIELD_CONCEPTS.items():
        if _topic_matches_concept(t, concept):
            concept_terms.extend(aliases)
    hits = [a for a in concept_terms if a in text]
    if not hits:
        return 0.0, None
    signal = min(0.30, 0.18 + 0.03 * len(set(hits)))
    first = min((text.find(h) for h in hits if text.find(h) >= 0), default=0)
    raw = doc.text
    snippet = raw[max(0, first - 80):first + 300].replace('\n', ' ')
    return signal, {'document': doc.name, 'score': round(signal, 3), 'snippet': snippet, 'evidence_type': 'semantic_term'}


def analyze(req, docs):
    out = []
    corpus = [d.text for d in docs]
    for topic in req.must_answer_topics:
        v = TfidfVectorizer(stop_words='english', ngram_range=(1, 2)).fit([topic] + corpus)
        m = v.transform([topic] + corpus)
        sims = cosine_similarity(m[:1], m[1:]).flatten()
        ranked = sorted(enumerate(sims), key=lambda x: x[1], reverse=True)
        lexical_best = float(ranked[0][1]) if ranked else 0.0

        evidence = []
        best = lexical_best
        for i, s in ranked[:3]:
            if s > .03:
                terms = [t for t in re.findall(r'\b\w{4,}\b', topic.lower()) if t in docs[i].text.lower()]
                pos = docs[i].text.lower().find(terms[0]) if terms else 0
                evidence.append({'document': docs[i].name, 'score': round(float(s), 3), 'snippet': docs[i].text[max(0, pos-80):pos+260].replace('\n', ' '), 'evidence_type': 'lexical'})

        # Add schema/prose semantic evidence without replacing the normal
        # retrieval score. This fixes structured fields such as unit_price_usd.
        for doc in docs:
            structured_score, structured_ev = _structured_signal(topic, doc)
            semantic_score, semantic_ev = _document_semantic_signal(topic, doc)
            for score_value, ev in ((structured_score, structured_ev), (semantic_score, semantic_ev)):
                if ev:
                    best = max(best, score_value)
                    key = (ev['document'], ev.get('evidence_type'))
                    if not any((x['document'], x.get('evidence_type')) == key for x in evidence):
                        evidence.append(ev)

        # A static document/CSV can support recorded stock, but it cannot prove
        # live/current inventory without a live source or registered API.
        live_inventory = bool(re.search(r'\b(live|real[ -]?time|current|right now)\b', topic.lower())) and any(x in _norm(topic) for x in ('stock','inventory','availability'))
        if live_inventory:
            best = min(best, 0.06)
            for ev in evidence:
                ev['score'] = min(float(ev['score']), 0.06)
                ev['limitation'] = 'Static evidence can describe recorded stock, not live inventory.'

        evidence = sorted(evidence, key=lambda x: x['score'], reverse=True)[:4]
        status = 'SUPPORTED' if best >= .20 else 'PARTIALLY_SUPPORTED' if best >= .07 else 'UNCERTAIN' if best > 0 else 'UNSUPPORTED'
        behavior = 'Answer with citations' if status == 'SUPPORTED' else 'Answer cautiously and disclose partial coverage' if status == 'PARTIALLY_SUPPORTED' else 'Refuse factual claims and request a supporting source'
        reasoning = f'Evidence score {best:.3f} (lexical {lexical_best:.3f}); classification combines text similarity with structured-schema/semantic evidence.'
        out.append(GroundingItem(topic=topic, status=status, score=round(best, 3), evidence=evidence, reasoning=reasoning, recommended_behavior=behavior))
    return out
