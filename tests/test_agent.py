import pytest
from agent.graph import build_graph

def test_graph_initialization():
    app = build_graph()
    assert app is not None

def test_routing_after_ambiguity():
    from agent.graph import route_after_ambiguity
    
    state_ambiguous = {"is_ambiguous": True}
    assert route_after_ambiguity(state_ambiguous) == "clarification_node"
    
    state_clear = {"is_ambiguous": False}
    assert route_after_ambiguity(state_clear) == "sql_generator_node"

def test_routing_after_sql_execution():
    from agent.graph import route_after_sql_execution
    
    state_error = {"error_message": "near 'X': syntax error", "is_empty_result": False}
    assert route_after_sql_execution(state_error) == "self_correction_node"
    
    state_empty = {"error_message": "", "is_empty_result": True}
    assert route_after_sql_execution(state_empty) == "alternative_suggester_node"
    
    state_success = {"error_message": "", "is_empty_result": False}
    assert route_after_sql_execution(state_success) == "interpreter_node"

def test_routing_after_self_correction():
    from agent.graph import route_after_self_correction
    
    state_retry = {"retry_count": 2}
    assert route_after_self_correction(state_retry) == "sql_executor_node"
    
    state_max_retry = {"retry_count": 3}
    assert route_after_self_correction(state_max_retry) == "response_composer_node"
