"""Current-turn fan-in. Deterministic merging preserves specialist facts."""
from homefix.agents.prompts import SYNTHESIZER_PROMPT

def synthesizer_node(state, live=False):
    answers = [state.get(key,'') for key in ('service_response','booking_response') if state.get(key)]
    answer = '\n\n'.join(answers) or 'No matching information was found.'
    # Deterministic merging avoids an unnecessary ungrounded LLM rewrite.
    # A model-based synthesis is opt-in; its output must be independently evaluated.
    import os
    if live and os.getenv('HOMEFIX_LLM_SYNTHESIS') == '1':
        from homefix.config import get_llm
        from langchain_core.messages import SystemMessage, HumanMessage
        answer = str(get_llm().invoke([SystemMessage(content=SYNTHESIZER_PROMPT),HumanMessage(content=answer)]).content)
    import re
    scrub = lambda text: re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[email redacted]", text)
    return {'final_answer':answer,'history':[*state.get('history',[]),{'query':scrub(state['user_query']),'answer':scrub(answer)}][-6:]}
