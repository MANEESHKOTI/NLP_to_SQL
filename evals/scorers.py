def execution_accuracy(run, example):
    """
    Returns 1 if the SQL query ran without error, and 0 otherwise.
    Since we store error_message in the state, we can check the outputs.
    """
    # Assuming run.outputs contains the final state returned by the agent
    error_message = run.outputs.get("error_message", "")
    sql_query = run.outputs.get("sql_query", "")
    
    # If there's an error message or no SQL was generated (unless it was ambiguous and stopped)
    if error_message or not sql_query:
        return {"key": "execution_accuracy", "score": 0}
        
    return {"key": "execution_accuracy", "score": 1}

def result_accuracy(run, example):
    """
    Compares the agent's interpreted answer to the expected output.
    """
    interpretation = run.outputs.get("interpretation", "").lower()
    expected = example.outputs.get("expected_output", "").lower()
    
    # For a simple automated scorer without LLM-as-a-judge, 
    # we can check if expected keywords are in the interpretation.
    # In a real LangSmith project, you'd use a LangChain StringEvaluator powered by an LLM.
    
    if expected in interpretation:
        score = 1
    elif all(word in interpretation for word in expected.split()):
        score = 1
    else:
        score = 0
        
    return {"key": "result_accuracy", "score": score}
