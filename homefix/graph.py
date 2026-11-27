"""Native graph plus a dependency-free execution path sharing the same tools.

Specialist subgraphs isolate messages and only export their respective result.
The parent fan-in runs after both dispatched subgraphs finish the same superstep.
"""
from functools import partial
from homefix.state import StackState, SpecialistState, TurnInput, ServiceOutput, BookingOutput
from homefix.agents import (orchestrator_node, dispatch, service_agent_node, service_tools_node,
    should_continue_service, booking_agent_node, booking_tools_node, should_continue_booking, synthesizer_node)
from homefix.agents.orchestrator import offline_route, policy_only
from homefix.agents.service_agent import offline_service
from homefix.agents.booking_agent import offline_booking, CLARIFY
from homefix.tools.booking_tools import extract_identifier


def build_graph(live=True):
    from langgraph.graph import StateGraph, START, END
    from langgraph.checkpoint.memory import MemorySaver
    def specialist(name, node, tool_node, choose, output):
        graph = StateGraph(SpecialistState, input_schema=TurnInput, output_schema=output)
        agent_name = name+'_agent_node'; tools_name = name+'_tools_node'
        graph.add_node(agent_name,partial(node,live=live))
        graph.add_node(tools_name,tool_node)
        graph.add_edge(START,agent_name)
        graph.add_conditional_edges(agent_name,choose,{tools_name:tools_name,'done':END})
        graph.add_edge(tools_name,agent_name)
        return graph.compile()
    graph = StateGraph(StackState)
    graph.add_node('orchestrator',partial(orchestrator_node,live=live))
    graph.add_node('service_agent_node',specialist('service',service_agent_node,service_tools_node,should_continue_service,ServiceOutput))
    graph.add_node('booking_agent_node',specialist('booking',booking_agent_node,booking_tools_node,should_continue_booking,BookingOutput))
    graph.add_node('synthesizer',partial(synthesizer_node,live=live))
    graph.add_edge(START,'orchestrator')
    graph.add_conditional_edges('orchestrator',dispatch,['service_agent_node','booking_agent_node'])
    graph.add_edge('service_agent_node','synthesizer')
    graph.add_edge('booking_agent_node','synthesizer')
    graph.add_edge('synthesizer',END)
    return graph.compile(checkpointer=MemorySaver())


class OfflineGraph:
    """Deterministic local path, not a claim of native LangGraph execution.

    Holds a pending turn and bounded history. No model calls, no audio, no writes.
    """
    def __init__(self): self.reset()
    def reset(self): self.history=[]; self.pending=None
    def invoke(self,query):
        if self.pending: raise RuntimeError('Resume or reset the pending turn first')
        route=offline_route(query,self.history)
        state={'user_query':query,'history':self.history,'route':route,'service_response':'','booking_response':''}
        if 'service_agent' in route: state['service_response']=offline_service(query,self.history)
        if 'booking_agent' in route:
            key=extract_identifier(query)
            if not key and not policy_only(query):
                self.pending=state
                return {'interrupt':CLARIFY,'route':route}
            state['booking_response']=offline_booking(query,key)
        return self.finish(state)
    def resume(self,response):
        if self.pending is None: raise RuntimeError('No pending turn')
        state=self.pending;self.pending=None
        key=extract_identifier(response)
        state['booking_response']=offline_booking(state['user_query'],key) if key else 'Invalid identifier. Please start a fresh booking query.'
        return self.finish(state)
    def finish(self,state):
        update=synthesizer_node(state); self.history=update['history']
        return {**state,**update}
