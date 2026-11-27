"""Route classification and dynamic fan-out; recent history is bounded."""
import re
from homefix.tools.booking_tools import extract_identifier
from homefix.agents.prompts import ORCHESTRATOR_PROMPT

SERVICE_TERMS = r"\b(ac|air conditioner|cooling|plumb\w*|leak\w*|pipe|electric\w*|breaker|socket|washer|washing machine|fridge|refrigerator|purifier|lock|door|clean\w*|repair|recommend|suggest|find|under|budget|service|services)\b"
BOOK_TERMS = r"\b(booking|appointment|track|status|where is my|technician arrival|technician assigned|refund|cancel\w*|reschedul\w*|policy|policies|arrival|arrive)\b"
POLICY_TERMS = r"\b(refund|cancellation|policy|policies|rescheduling)\b"

def policy_only(query):
    return bool(re.search(POLICY_TERMS,query,re.I)) and not extract_identifier(query) and not re.search(r"\b(my|status|track|where)\b",query,re.I)

def is_greeting(query):
    return query.strip().lower().rstrip("!.?") in {"hi","hello","hey","thanks","thank you","good morning"}

def safety_message(query):
    if re.search(r"\b(gas smell|smell gas|gas leak|electrical fire|live wire|sparking socket|sparks from|burning socket)\b",query,re.I):
        return "If there is immediate danger, leave the affected area and contact local emergency services or a qualified professional. Do not attempt gas or live electrical repairs."
    return None

def contextual_query(query, history):
    if not re.search(r"\b(it|that|anything|same|cheaper|what about|how much|what.s the price|what is the price)\b",query,re.I):
        return query
    last = next((h['query'] for h in reversed(history) if h.get('query')), '')
    # Prior booking identifiers must not silently authorize a new lookup.
    if last and not re.search(BOOK_TERMS,last,re.I) and not extract_identifier(last):
        return last + "\nFollow-up: " + query
    return query

def offline_route(query, history=()):
    text = contextual_query(query, history)
    booking = bool(extract_identifier(text) or re.search(BOOK_TERMS,text,re.I))
    service = bool(re.search(SERVICE_TERMS,text,re.I))
    # A booking mention alone does not imply a second service search.
    if booking and not re.search(r"\b(suggest|recommend|find|show|also|under|budget)\b",text,re.I):
        service = False
    return (["service_agent"] if service or not booking else []) + (["booking_agent"] if booking else [])

def classify(query, history, live=False):
    if not live: return offline_route(query, history)
    from typing import Literal
    from pydantic import BaseModel, Field
    from homefix.config import get_llm
    from langchain_core.messages import SystemMessage, HumanMessage
    class Decision(BaseModel):
        agents: list[Literal['service_agent','booking_agent']] = Field(min_length=1,max_length=2)
        rationale: str = Field(description="Short routing label, not private reasoning")
    import json
    decision = get_llm().with_structured_output(Decision).invoke([
        SystemMessage(content=ORCHESTRATOR_PROMPT),
        HumanMessage(content=json.dumps({"recent_dialogue":history[-3:],"query":query}))])
    return list(dict.fromkeys(decision.agents))

def orchestrator_node(state, live=False):
    return {"route": classify(state['user_query'],state.get('history',[]),live),
            "service_response":"", "booking_response":"", "final_answer":""}

def dispatch(state):
    from langgraph.types import Send
    payload = {k: state[k] for k in ('user_query','history') if k in state}
    return [Send(route + '_node',payload) for route in state['route']]
