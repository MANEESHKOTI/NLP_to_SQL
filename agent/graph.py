from langgraph.graph import StateGraph, END
from typing import Literal
from .state import AgentState
from .nodes import (
    ambiguity_checker_node,
    clarification_node,
    sql_generator_node,
    sql_executor_node,
    self_correction_node,
    alternative_suggester_node,
    interpreter_node,
    chart_generator_node,
    response_composer_node,
    memory_node
)

def route_after_ambiguity(state: AgentState) -> Literal["clarification_node", "sql_generator_node"]:
    # If we already have a clarified answer from the user, go straight to SQL
    if state.get("clarified_question"):
        return "sql_generator_node"
    if state.get("is_ambiguous"):
        return "clarification_node"
    return "sql_generator_node"

def route_after_sql_execution(state: AgentState) -> Literal["self_correction_node", "alternative_suggester_node", "interpreter_node"]:
    if state.get("error_message"):
        return "self_correction_node"
    if state.get("is_empty_result"):
        return "alternative_suggester_node"
    return "interpreter_node"

def route_after_self_correction(state: AgentState) -> Literal["sql_executor_node", "response_composer_node"]:
    if state.get("retry_count", 0) >= 3:
        state["interpretation"] = "I'm sorry, but I was unable to generate a valid SQL query for your question after multiple attempts."
        return "response_composer_node"
    return "sql_executor_node"

def build_graph():
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("ambiguity_checker_node", ambiguity_checker_node)
    workflow.add_node("clarification_node", clarification_node)
    workflow.add_node("sql_generator_node", sql_generator_node)
    workflow.add_node("sql_executor_node", sql_executor_node)
    workflow.add_node("self_correction_node", self_correction_node)
    workflow.add_node("alternative_suggester_node", alternative_suggester_node)
    workflow.add_node("interpreter_node", interpreter_node)
    workflow.add_node("chart_generator_node", chart_generator_node)
    workflow.add_node("response_composer_node", response_composer_node)
    workflow.add_node("memory_node", memory_node)

    # Add edges
    workflow.set_entry_point("ambiguity_checker_node")

    workflow.add_conditional_edges(
        "ambiguity_checker_node",
        route_after_ambiguity
    )
    
    # In a real app, clarification_node would pause. For now, it goes to memory to end the turn.
    workflow.add_edge("clarification_node", "memory_node")

    workflow.add_edge("sql_generator_node", "sql_executor_node")

    workflow.add_conditional_edges(
        "sql_executor_node",
        route_after_sql_execution
    )

    workflow.add_conditional_edges(
        "self_correction_node",
        route_after_self_correction
    )

    workflow.add_edge("alternative_suggester_node", "response_composer_node")
    
    workflow.add_edge("interpreter_node", "chart_generator_node")
    workflow.add_edge("chart_generator_node", "response_composer_node")
    
    workflow.add_edge("response_composer_node", "memory_node")
    
    workflow.add_edge("memory_node", END)

    # Compile the graph
    app = workflow.compile()
    
    return app
