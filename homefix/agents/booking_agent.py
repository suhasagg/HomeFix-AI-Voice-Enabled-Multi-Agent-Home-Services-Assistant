"""Booking specialist: explicit clarification, exact lookup and bounded tool loop."""
from homefix.agents.orchestrator import policy_only
from homefix.agents.prompts import BOOKING_AGENT_PROMPT
from homefix.tools.booking_tools import extract_identifier, get_booking_status, get_service_policy, get_booking_tools

CLARIFY = "Please provide a demo booking ID (BKG-201), tracking ID (HF201TRK), or demo email (maya@example.com)."
MAX_STEPS = 3

def offline_booking(query, key):
    if policy_only(query): return get_service_policy()
    return get_booking_status(key) if key else CLARIFY

def booking_agent_node(state, live=False):
    query = state['user_query']
    key = state.get('lookup_key') or extract_identifier(query)
    if not key and not policy_only(query):
        from langgraph.types import interrupt
        response = interrupt(CLARIFY)
        key = extract_identifier(str(response))
        if not key: return {'booking_response':'Invalid identifier. Please start a fresh booking query.'}
    if not live: return {'booking_response':offline_booking(query,key)}
    from langchain_core.messages import SystemMessage, HumanMessage
    from homefix.config import get_llm
    msgs = state.get('messages') or [SystemMessage(content=BOOKING_AGENT_PROMPT),
             HumanMessage(content=f"Request: {query}\nLookup key: {key or 'none; policy only'}")]
    steps = state.get('steps',0)
    if steps >= MAX_STEPS:
        return {'booking_response':'Booking lookup reached its execution limit; please try again.'}
    model = get_llm().bind_tools(get_booking_tools(key),tool_choice='required' if steps==0 else 'auto')
    answer = model.invoke(msgs)
    update = {'messages':[*msgs,answer],'steps':steps+1,'lookup_key':key}
    if not answer.tool_calls: update['booking_response'] = str(answer.content)
    return update

def booking_tools_node(state):
    from langchain_core.messages import ToolMessage
    tools = {t.name:t for t in get_booking_tools(state.get('lookup_key'))}
    msgs = list(state['messages'])
    for call in msgs[-1].tool_calls:
        try: result = tools[call['name']].invoke(call['args'])
        except Exception: result = 'Booking lookup unavailable; do not invent a status.'
        msgs.append(ToolMessage(content=str(result),tool_call_id=call['id']))
    return {'messages':msgs}

def should_continue_booking(state):
    return 'booking_tools_node' if not state.get('booking_response') and state.get('messages') and getattr(state['messages'][-1],'tool_calls',None) else 'done'
