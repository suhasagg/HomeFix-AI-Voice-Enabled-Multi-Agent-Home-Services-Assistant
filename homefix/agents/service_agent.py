"""Service specialist: tool-calling loop with a finite model-call budget."""
from homefix.agents.orchestrator import contextual_query, is_greeting, safety_message
from homefix.agents.prompts import SERVICE_AGENT_PROMPT
from homefix.tools.service_tools import search_service_catalog, get_service_tools

MAX_STEPS = 3

def offline_service(query, history):
    if is_greeting(query):
        return "Hello! I can help discover home repair services or check a demo booking."
    if safety_message(query): return safety_message(query)
    return search_service_catalog(contextual_query(query, history))

def service_agent_node(state, live=False):
    query = state['user_query']; history = state.get('history',[])
    if not live or is_greeting(query) or safety_message(query):
        return {'service_response':offline_service(query,history)}
    from langchain_core.messages import SystemMessage, HumanMessage
    from homefix.config import get_llm
    msgs = state.get('messages') or [SystemMessage(content=SERVICE_AGENT_PROMPT),
                                    HumanMessage(content=contextual_query(query,history))]
    steps = state.get('steps',0)
    if steps >= MAX_STEPS:
        return {'service_response':'Service search reached its execution limit; please narrow the request.'}
    # Force retrieval on the first service turn; later turns may finish naturally.
    model = get_llm().bind_tools(get_service_tools(), tool_choice='required' if steps == 0 else 'auto')
    result = model.invoke(msgs)
    update = {'messages':[*msgs,result], 'steps':steps+1}
    if not result.tool_calls: update['service_response'] = str(result.content)
    return update

def service_tools_node(state):
    from langchain_core.messages import ToolMessage
    mapping = {t.name:t for t in get_service_tools()}
    msgs = list(state['messages'])
    for call in msgs[-1].tool_calls[:]:
        try:
            # Preserve the original explicit constraints, even if rewritten by model.
            # Use the user-grounded contextual query rather than arbitrary tool arguments.
            q = contextual_query(state['user_query'],state.get('history',[]))
            result = mapping[call['name']].invoke({'query':q})
        except Exception:
            result = 'Service catalog temporarily unavailable; do not invent results.'
        msgs.append(ToolMessage(content=str(result),tool_call_id=call['id']))
    return {'messages':msgs}

def should_continue_service(state):
    return 'service_tools_node' if not state.get('service_response') and state.get('messages') and getattr(state['messages'][-1],'tool_calls',None) else 'done'
