import sqlite3
import os
import json
from typing import Dict, Any, List
from dotenv import load_dotenv
load_dotenv(override=True)

from langchain_ollama import ChatOllama
from langsmith import Client
ls_client = Client()
from langchain_core.messages import AIMessage, HumanMessage
from .state import AgentState

# ── Pull all prompts ONCE at startup ──────────────────────────────────────────
_PULL = dict(dangerously_pull_public_prompt=True)
PROMPT_AMBIGUITY   = ls_client.pull_prompt("ambiguity-checker",      **_PULL)
PROMPT_CLARIFY     = ls_client.pull_prompt("clarification-asker",    **_PULL)
PROMPT_SQL         = ls_client.pull_prompt("text-to-sql-generator",  **_PULL)
PROMPT_INTERPRET   = ls_client.pull_prompt("result-interpreter",     **_PULL)
# ──────────────────────────────────────────────────────────────────────────────

def get_llm():
    return ChatOllama(model="llama3", temperature=0)

def get_db_path():
    return os.path.join(os.path.dirname(os.path.dirname(__file__)), "worldbank.db")

def ambiguity_checker_node(state: AgentState) -> Dict[str, Any]:
    question = state.get("question", "").strip().lower()

    # Data-related keywords — if any are present, the question is specific enough
    DATA_KEYWORDS = {
        "gdp", "growth", "population", "life expectancy", "health", "education",
        "co2", "emissions", "unemployment", "gini", "income", "region", "country",
        "countries", "world", "global", "africa", "europe", "asia", "america",
        "decade", "year", "annual", "average", "highest", "lowest", "top", "rank",
        "compare", "trend", "indicator", "metric", "data", "rate", "percent",
        "capita", "total", "billion", "million", "spending", "expenditure",
        "economy", "economic", "development", "bank", "poverty", "wealth"
    }

    words = set(question.split())
    has_data_keyword = bool(words & DATA_KEYWORDS)

    # Only mark ambiguous if the question is very short AND has no data keywords
    is_ambiguous = not has_data_keyword and len(question.split()) < 6

    return {"is_ambiguous": is_ambiguous}

def clarification_node(state: AgentState) -> Dict[str, Any]:
    llm = get_llm()
    chain = PROMPT_CLARIFY | llm
    
    question = state.get("question", "")
    response = chain.invoke({"question": question})
    clarification_question = response.content.strip()
    
    return {
        "interpretation": clarification_question,
        "is_ambiguous": True,
    }

def sql_generator_node(state: AgentState) -> Dict[str, Any]:
    llm = get_llm()
    chain = PROMPT_SQL | llm
    
    question = state.get("clarified_question") or state.get("question")
    follow_up_context = state.get("follow_up_context", {})
    context_str = json.dumps(follow_up_context) if follow_up_context else "None"
    
    response = chain.invoke({"question": question, "context": context_str})
    sql_query = response.content.strip()
    
    # Clean up markdown code blocks if any
    if sql_query.startswith("```sql"):
        sql_query = sql_query[6:]
    elif sql_query.startswith("```"):
        sql_query = sql_query[3:]
    if sql_query.endswith("```"):
        sql_query = sql_query[:-3]
        
    sql_query = sql_query.strip()
    
    attempts = state.get("sql_attempts", [])
    attempts.append(sql_query)
    
    return {
        "sql_query": sql_query,
        "sql_attempts": attempts,
        "retry_count": state.get("retry_count", 0),
        "error_message": "",
        "execution_result": []
    }

def sql_executor_node(state: AgentState) -> Dict[str, Any]:
    query = state.get("sql_query", "")
    db_path = get_db_path()
    
    try:
        conn = sqlite3.connect(db_path)
        # return rows as dicts for easier interpretation
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()
        conn.close()
        
        result = [dict(row) for row in rows]
        is_empty = len(result) == 0
        
        return {
            "execution_result": result,
            "is_empty_result": is_empty,
            "error_message": ""
        }
    except Exception as e:
        return {
            "error_message": str(e),
            "execution_result": [],
            "is_empty_result": False
        }

def self_correction_node(state: AgentState) -> Dict[str, Any]:
    llm = get_llm()
    # Can reuse text-to-sql-generator or a specific correction prompt.
    chain = PROMPT_SQL | llm
    
    question = state.get("clarified_question") or state.get("question")
    error = state.get("error_message")
    failed_sql = state.get("sql_query")
    
    context_str = f"PREVIOUS SQL FAILED: {failed_sql}\nERROR: {error}\nPlease correct the SQL."
    
    response = chain.invoke({"question": question, "context": context_str})
    sql_query = response.content.strip()
    
    if sql_query.startswith("```sql"):
        sql_query = sql_query[6:]
    elif sql_query.startswith("```"):
        sql_query = sql_query[3:]
    if sql_query.endswith("```"):
        sql_query = sql_query[:-3]
        
    sql_query = sql_query.strip()
    
    attempts = state.get("sql_attempts", [])
    attempts.append(sql_query)
    
    return {
        "sql_query": sql_query,
        "sql_attempts": attempts,
        "retry_count": state.get("retry_count", 0) + 1
    }

def alternative_suggester_node(state: AgentState) -> Dict[str, Any]:
    llm = get_llm()
    question = state.get("clarified_question") or state.get("question")
    query = state.get("sql_query")
    
    prompt = f"The user asked: '{question}'. The generated SQL query '{query}' returned no results. Generate a helpful message suggesting a concrete alternative, like checking a nearby year or another region."
    response = llm.invoke([HumanMessage(content=prompt)])
    
    return {
        "interpretation": response.content.strip()
    }

def interpreter_node(state: AgentState) -> Dict[str, Any]:
    llm = get_llm()
    chain = PROMPT_INTERPRET | llm
    
    question = state.get("clarified_question") or state.get("question")
    result_str = json.dumps(state.get("execution_result", []))
    
    response = chain.invoke({"question": question, "result": result_str})
    
    return {
        "interpretation": response.content.strip()
    }

def chart_generator_node(state: AgentState) -> Dict[str, Any]:
    llm = get_llm()
    # Simple prompt to decide on chart
    question = state.get("clarified_question") or state.get("question")
    result_str = json.dumps(state.get("execution_result", []))
    
    prompt = f"""
    Analyze the user's question and data to determine if a visualization is appropriate.
    If yes, create a JSON chart_spec object with keys 'chart_type' (e.g. bar, line, scatter), 'x_axis', 'y_axis', and 'title'.
    If no, output strictly 'NONE'.
    Question: {question}
    Data: {result_str[:1000]}
    """
    response = llm.invoke([HumanMessage(content=prompt)])
    content = response.content.strip()
    
    if "NONE" in content:
        return {"chart_spec": {}}
        
    try:
        # try to extract JSON
        start = content.find("{")
        end = content.rfind("}") + 1
        if start != -1 and end != -1:
            chart_spec = json.loads(content[start:end])
            return {"chart_spec": chart_spec}
    except:
        pass
        
    return {"chart_spec": {}}

def response_composer_node(state: AgentState) -> Dict[str, Any]:
    interpretation = state.get("interpretation", "")
    chart_spec = state.get("chart_spec", {})
    
    # Just passing through since we already built the pieces
    return {}

def memory_node(state: AgentState) -> Dict[str, Any]:
    llm = get_llm()
    question = state.get("clarified_question") or state.get("question")
    
    prompt = f"""
    Extract key entities (country, indicator, year, region) from the user's question to maintain conversational context.
    Return ONLY a JSON dictionary with these keys (use null if not present).
    Question: {question}
    """
    response = llm.invoke([HumanMessage(content=prompt)])
    content = response.content.strip()
    
    follow_up_context = state.get("follow_up_context", {})
    try:
        start = content.find("{")
        end = content.rfind("}") + 1
        if start != -1 and end != -1:
            new_context = json.loads(content[start:end])
            # merge
            for k, v in new_context.items():
                if v:
                    follow_up_context[k] = v
    except:
        pass
        
    messages = state.get("messages", [])
    messages.append(HumanMessage(content=question))
    messages.append(AIMessage(content=state.get("interpretation", "")))
    
    return {
        "follow_up_context": follow_up_context,
        "messages": messages
    }
