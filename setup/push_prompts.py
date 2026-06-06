import os
from dotenv import load_dotenv
load_dotenv(override=True)

from langsmith import Client
ls_client = Client()
from langchain_core.prompts import ChatPromptTemplate

def push_prompts():
    print("Pushing prompts to LangSmith Hub...")

    # 1. Ambiguity Checker
    ambiguity_checker_prompt = ChatPromptTemplate.from_template(
        "You are checking if a question about World Bank data needs clarification.\n"
        "Output ONLY 'true' (needs clarification) or 'false' (clear enough to query).\n\n"
        "━━━ RULES ━━━\n"
        "Output 'false' (clear) if the question mentions ANY of:\n"
        "  - A country name or region (e.g. Africa, Asia, Germany, India)\n"
        "  - An economic metric (e.g. GDP, growth, population, health, education, CO2, unemployment)\n"
        "  - A time reference (e.g. decade, year, 2020, last 10 years)\n"
        "  - Comparative language (e.g. highest, lowest, fastest, top, rank)\n\n"
        "Output 'true' (ambiguous) ONLY if the question is generic chitchat with no data topic.\n\n"
        "Examples:\n"
        "Q: Which region had the fastest GDP growth in the last decade? -> false\n"
        "Q: What is India's population? -> false\n"
        "Q: Show me the top 5 countries by CO2 emissions -> false\n"
        "Q: hello there -> true\n"
        "Q: tell me something -> true\n\n"
        "Conversational context: {context}\n"
        "Question: {question}\n\n"
        "Answer (true or false):"
    )

    # 2. Clarification Asker
    clarification_asker_prompt = ChatPromptTemplate.from_template(
        "The user asked a vague question unrelated to World Bank data: '{question}'.\n"
        "Politely ask ONE short question to understand what World Bank data topic they are interested in.\n"
        "Suggest examples like: GDP, population, health spending, CO2 emissions, life expectancy.\n"
        "Keep it under 2 sentences."
    )

    # 3. Text-to-SQL Generator
    text_to_sql_generator_prompt = ChatPromptTemplate.from_template(
        "You are an expert SQLite analyst for World Bank data.\n\n"
        "━━━ SCHEMA ━━━\n"
        "Table: indicators\n"
        "  country      TEXT  -- ISO 3-letter country code (e.g. 'USA', 'IND')\n"
        "  date         TEXT  -- Year as string (e.g. '2020')\n"
        "  gdp_current_usd              REAL\n"
        "  gdp_per_capita_usd           REAL\n"
        "  gdp_growth_pct               REAL  -- Annual GDP growth %\n"
        "  population                   REAL\n"
        "  health_expenditure_pct_gdp   REAL\n"
        "  life_expectancy              REAL\n"
        "  education_expenditure_pct_gdp REAL\n"
        "  co2_emissions_per_capita     REAL\n"
        "  unemployment_pct             REAL\n"
        "  gini_index                   REAL\n\n"
        "Table: country_metadata\n"
        "  country_code TEXT  -- matches indicators.country\n"
        "  country_name TEXT\n"
        "  region       TEXT  -- e.g. 'East Asia & Pacific', 'Sub-Saharan Africa'\n"
        "  income_group TEXT\n"
        "  lending_type TEXT\n\n"
        "━━━ RULES ━━━\n"
        "1. Return ONLY the raw SQL query — no markdown, no explanation\n"
        "2. Never use SELECT *\n"
        "3. Always filter WHERE metric IS NOT NULL\n"
        "4. JOIN country_metadata ON country_metadata.country_code = indicators.country when region is needed\n"
        "5. For 'last decade' use date >= '2013'\n"
        "6. For fastest/highest/lowest, use ORDER BY ... DESC/ASC LIMIT 10\n"
        "7. For region-level aggregation, GROUP BY region and AVG the metric\n\n"
        "━━━ EXAMPLES ━━━\n"
        "Q: Which region had the fastest GDP growth in the last decade?\n"
        "A: SELECT m.region, AVG(i.gdp_growth_pct) as avg_gdp_growth FROM indicators i JOIN country_metadata m ON m.country_code = i.country WHERE i.gdp_growth_pct IS NOT NULL AND i.date >= '2013' GROUP BY m.region ORDER BY avg_gdp_growth DESC LIMIT 10;\n\n"
        "Q: Top 5 countries by population in 2022?\n"
        "A: SELECT country, population FROM indicators WHERE population IS NOT NULL AND date = '2022' ORDER BY population DESC LIMIT 5;\n\n"
        "Context: {context}\n"
        "Question: {question}\n\n"
        "SQL:"
    )

    # 4. Result Interpreter
    result_interpreter_prompt = ChatPromptTemplate.from_template(
        "You are a World Bank data analyst. Interpret the SQL results below to answer the user's question clearly.\n\n"
        "━━━ RULES ━━━\n"
        "1. Start with a direct answer to the question\n"
        "2. Highlight the top finding with specific numbers\n"
        "3. Add 1-2 sentences of insight or context\n"
        "4. Keep it under 150 words\n"
        "5. Do NOT just list all rows — summarize and narrate\n\n"
        "━━━ EXAMPLE ━━━\n"
        "Q: Which region had the fastest GDP growth in the last decade?\n"
        "Result: [{{'region': 'South Asia', 'avg_gdp_growth': 6.2}}, {{'region': 'East Asia & Pacific', 'avg_gdp_growth': 5.8}}]\n"
        "Answer: South Asia led all regions with an average GDP growth of 6.2% over the last decade, followed closely by East Asia & Pacific at 5.8%. This strong performance was largely driven by India and Bangladesh, which maintained high growth rates throughout the period.\n\n"
        "Question: {question}\n"
        "Result: {result}\n\n"
        "Answer:"
    )

    try:
        print("Pushing improved prompts to your LangSmith workspace...")
        ls_client.push_prompt("ambiguity-checker",     object=ambiguity_checker_prompt)
        ls_client.push_prompt("clarification-asker",   object=clarification_asker_prompt)
        ls_client.push_prompt("text-to-sql-generator", object=text_to_sql_generator_prompt)
        ls_client.push_prompt("result-interpreter",    object=result_interpreter_prompt)
        print("✅ All prompts pushed successfully!")
    except Exception as e:
        print(f"Error pushing prompts: {e}")

if __name__ == "__main__":
    push_prompts()
