from typing import TypedDict, List, Dict, Any, Optional
from langchain_core.messages import BaseMessage

class AgentState(TypedDict):
    question: str                  # original user question
    clarified_question: str        # question after clarification (if needed)
    is_ambiguous: bool             # set by Ambiguity Checker
    sql_query: str                 # generated SQL
    sql_attempts: List[str]        # all SQL attempts including failed ones
    retry_count: int               # current retry count (max 3)
    execution_result: List[Any]    # raw rows returned from SQLite
    is_empty_result: bool          # true if query returned no rows
    error_message: str             # SQL error if execution failed
    interpretation: str            # plain-English answer
    chart_spec: Dict[str, Any]     # chart type, axes, title
    messages: List[BaseMessage]    # full conversation history
    follow_up_context: Dict[str, Any] # last country/indicator/year discussed
