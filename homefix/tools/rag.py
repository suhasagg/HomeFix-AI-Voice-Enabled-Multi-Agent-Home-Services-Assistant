"""Catalog retrieval: deterministic lexical fallback and optional Chroma semantic RAG.

Structured budget/category constraints are hard filters; rankings are not guarantees
of suitability. In live mode Chroma is built lazily, once per process.
"""
import re
import math
from collections import Counter
from functools import lru_cache
from homefix.data.services import SERVICE_CATALOG

STOP = set("a an the is are do i me my you your please show find suggest recommend service services visit for of in to with and also check booking status track what which how much does cost price under below less than rupees rs inr same day today urgent need want can get works anything it that repair repairs diagnostic assessment technician option options get follow up".split())

def tokens(text):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP and not t.isdigit()]

def render_service(item):
    return (f"{item['name']} ({item['id']}). Category: {item['category']}. Visit fee: INR {item['price']}. "
            f"Rating: {item['rating']}/5 (synthetic). Approximate duration: {item['duration']} minutes. "
            f"Tags: {', '.join(item['tags'])}. {item['description']}")

def budget(query):
    matches = list(re.finditer(r"\b(under|below|less than|up to|max(?:imum)?|budget(?: of)?)\s*(?:₹|rs\.?\s*|inr\s*)?([\d,]+)", query, re.I))
    if not matches:
        return None
    match = matches[-1]
    value = int(match[2].replace(",", ""))
    return value - 1 if match[1].lower() in {"under", "below", "less than"} else value

SERVICE_PATTERNS = {
    'SVC001': r'\b(ac|hvac|air conditioner|cooling|warm air)\b',
    'SVC002': r'\b(plumb\w*|leak\w*|pipe\w*|tap\w*|burst pipe|blocked drain)\b',
    'SVC003': r'\b(electric\w*|breaker\w*|socket\w*|fuse\w*)\b',
    'SVC004': r'\b(washing machine|washer|laundry|spin|drum)\b',
    'SVC005': r'\b(fridge|refrigerator|freezer|frost)\b',
    'SVC006': r'\b(purifier|ro filter|water filter)\b',
    'SVC007': r'\b(door\w*|lock\w*|hinge\w*|carpent\w*)\b',
    'SVC008': r'\b(clean\w*|housekeeping)\b',
}

def eligible(item, query):
    cap = budget(query)
    matching = {sid for sid, pattern in SERVICE_PATTERNS.items() if re.search(pattern, query, re.I)}
    return (not matching or item["id"] in matching) and item["available"] and (cap is None or item["price"] <= cap) and (
        "same-day" not in query.lower() and "same day" not in query.lower() or "same-day" in item["tags"])

def lexical_rank(query, k=3):
    if k < 1: raise ValueError("k must be positive")
    q = Counter(tokens(query)); scored = []
    for item in SERVICE_CATALOG:
        if not eligible(item, query): continue
        d = Counter(tokens(item['name'] + ' ' + item['aliases'] + ' ' + item['description'] + ' ' + item['category']))
        dot = sum(q[t] * d[t] for t in q)
        norm = math.sqrt(sum(x*x for x in q.values()) * sum(x*x for x in d.values()))
        score = dot/norm if norm else 0
        if score > 0: scored.append((item, score))
    return sorted(scored, key=lambda x: (-x[1], x[0]['id']))[:k]

def build_documents():
    from langchain_core.documents import Document
    return [Document(page_content=render_service(item) + " Search terms: " + item['aliases'],
                     metadata={"id": item['id'], "category": item['category'], "price": item['price']})
            for item in SERVICE_CATALOG if item['available']]

@lru_cache(maxsize=1)
def build_vectorstore():
    from langchain_chroma import Chroma
    from homefix.config import get_embeddings
    return Chroma.from_documents(build_documents(), get_embeddings(), collection_name="homefix_services",
                                 collection_metadata={"hnsw:space": "cosine"})

def build_retriever(k=3):
    return build_vectorstore().as_retriever(search_kwargs={"k": k})

def semantic_rank(query, k=3):
    """Return eligible documents with cosine distance <= 0.6 (initial heuristic)."""
    if k < 1: raise ValueError("k must be positive")
    by_id = {i['id']: i for i in SERVICE_CATALOG}
    docs = build_vectorstore().similarity_search_with_score(query, k=len(SERVICE_CATALOG))
    return [(by_id[d.metadata['id']], 1-float(distance)) for d, distance in docs
            if distance <= .6 and eligible(by_id[d.metadata['id']], query)][:k]
