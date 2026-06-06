# World Bank Data Assistant — Text-to-SQL Agent

A stateful conversational agent built with **LangChain** and **LangGraph** that translates plain-English questions about World Bank development data into SQL, executes them against a local SQLite database, and returns clear narrative answers.

## Features

- **LangGraph State Machine** — robust multi-node graph handles the full conversation lifecycle
- **Ambiguity Detection** — detects vague questions and asks one targeted clarifying question
- **Text-to-SQL Generation** — converts natural language to SQLite using versioned prompts from LangSmith Hub
- **Self-Correction** — automatically retries failed SQL queries (up to 3 attempts)
- **Empty Result Handling** — suggests alternatives when a query returns no data
- **Chart Spec Generation** — generates a JSON chart specification alongside every answer
- **Multi-turn Memory** — tracks conversation context across turns using LangGraph state
- **LangSmith Observability** — all runs traced and prompts versioned via LangSmith

## Tech Stack

- Python 3.12, LangChain, LangGraph, LangSmith
- SQLite (via Python `sqlite3`)
- Ollama (local LLM — model aliased as `llama3`)
- World Bank Open Data API

---

## Setup Instructions

### 1. Clone and Create a Virtual Environment

```bash
git clone <your-repo-url>
cd the_sql_to_nlp
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Set Environment Variables

```bash
cp .env.example .env
```

Open `.env` and fill in:

```env
LANGCHAIN_API_KEY=your_langsmith_api_key_here
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=world_bank_agent
```

> **LLM**: This project uses a local Ollama model. Install [Ollama](https://ollama.com) and ensure a model is running and aliased as `llama3`:
> ```bash
> ollama run llama3
> ```

### 3. Push Prompts to LangSmith Hub

The agent fetches all prompts from LangSmith Hub at startup. Run the script once to upload them to your workspace:

```bash
python setup/push_prompts.py
```

### 4. Load World Bank Data

Fetches indicator data for all countries from the World Bank API and stores it in `worldbank.db`:

```bash
python setup/load_data.py
```

Verify the database was created correctly:

```bash
python setup/verify_db.py
```

### 5. Run the Agent

```bash
python -m agent.main
```

#### Example questions to try:
- `Which region had the fastest GDP growth in the last decade?`
- `What are the top 5 countries by population in 2022?`
- `Compare health expenditure between South Asia and Sub-Saharan Africa`

---

## Running Tests

```bash
pytest tests/
```

## Evaluation

The `evals/` directory contains:
- `dataset.json` — a curated set of test questions and expected SQL patterns
- `scorers.py` — custom LangSmith scorers for SQL correctness and answer quality

---

## Project Structure

```
the_sql_to_nlp/
├── agent/
│   ├── __init__.py
│   ├── graph.py        # LangGraph state machine definition
│   ├── main.py         # CLI entrypoint with conversation loop
│   ├── nodes.py        # All LangGraph node implementations
│   └── state.py        # AgentState TypedDict
├── setup/
│   ├── load_data.py    # Fetches World Bank data via REST API
│   ├── push_prompts.py # Pushes versioned prompts to LangSmith Hub
│   └── verify_db.py    # Verifies database integrity
├── evals/
│   ├── dataset.json    # Evaluation dataset
│   └── scorers.py      # Custom scoring functions
├── tests/              # Unit and integration tests
├── .env.example        # Environment variable template
├── requirements.txt
└── README.md
```
