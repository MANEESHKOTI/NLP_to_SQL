import os
from dotenv import load_dotenv
load_dotenv(override=True)

from .graph import build_graph

def main():
    print("Welcome to the World Bank Data Assistant! (Type 'quit' to exit)")
    
    app = build_graph()
    
    # Initialize persistent state across turns
    state = {
        "question": "",
        "clarified_question": "",
        "is_ambiguous": False,
        "sql_query": "",
        "sql_attempts": [],
        "retry_count": 0,
        "execution_result": [],
        "is_empty_result": False,
        "error_message": "",
        "interpretation": "",
        "chart_spec": {},
        "messages": [],
        "follow_up_context": {}
    }
    
    # Track whether we're waiting for a clarification reply
    pending_clarification = False
    
    while True:
        try:
            user_input = input("\nYou: ").strip()
            if user_input.lower() in ['quit', 'exit', 'q']:
                break
                
            if not user_input:
                continue

            # Reset per-turn fields
            state["sql_query"] = ""
            state["sql_attempts"] = []
            state["retry_count"] = 0
            state["execution_result"] = []
            state["is_empty_result"] = False
            state["error_message"] = ""
            state["interpretation"] = ""
            state["chart_spec"] = {}

            if pending_clarification:
                # User answered our clarification — skip ambiguity check by jumping
                # straight to sql_generator via clarified_question
                state["clarified_question"] = user_input
                state["question"] = user_input
                state["is_ambiguous"] = False
                pending_clarification = False
            else:
                state["question"] = user_input
                state["clarified_question"] = ""
                state["is_ambiguous"] = False
            
            # Run the graph (single invoke — no double run)
            final_state = app.invoke(state)
            state.update(final_state)
            
            # If agent asked for clarification, remember that for next turn
            if state.get("is_ambiguous"):
                pending_clarification = True
            
            response = state.get("interpretation", "")
            print(f"\nAgent: {response if response else '[No response generated. Check your database or try rephrasing.]'}")
            
            chart = state.get("chart_spec", {})
            if chart:
                print(f"Agent: [Chart generated: {chart.get('title', 'Chart')}]")
                
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"\nAn error occurred: {e}")

if __name__ == "__main__":
    main()
