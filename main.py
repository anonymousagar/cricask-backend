import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, text
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv

load_dotenv()

# Database connection setup
DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL) if DATABASE_URL else None

app = FastAPI(title="CricAsk Direct Text-to-SQL API")

class QueryRequest(BaseModel):
    question: str

class QueryResponse(BaseModel):
    natural_language_answer: str
    sql_executed: str
    raw_data: list

# Initialize Gemini 1.5 Flash
llm = ChatGoogleGenerativeAI(
    model="gemini-3.6-flash",
    google_api_key=os.getenv("GOOGLE_API_KEY"),
    temperature=0
)

# Context prompt explaining the database schema to Gemini
CRICKET_DB_SCHEMA = """
You are an expert cricket statistician and PostgreSQL database administrator.
Generate a valid PostgreSQL query to answer the user's question based on the schema below.

TABLE teams (team_id SERIAL PRIMARY KEY, name VARCHAR(100));
TABLE players (player_id SERIAL PRIMARY KEY, name VARCHAR(150), batting_style VARCHAR(50), bowling_style VARCHAR(50));
TABLE matches (match_id SERIAL PRIMARY KEY, format VARCHAR(10), match_date DATE);
TABLE deliveries (
    delivery_id BIGSERIAL PRIMARY KEY, match_id INT, over_no INT, ball_no INT,
    batter_id INT, bowler_id INT, batting_position INT, runs_batter INT, is_wicket BOOLEAN
);

RULES:
1. Return ONLY the raw SQL query. Do NOT use markdown code fences (no ```sql).
2. Overs are 0-indexed (over_no >= 40 means last 10 overs of ODI).
3. For top/bottom results, use ORDER BY and LIMIT 1.
"""

@app.get("/")
def read_root():
    return {"status": "CricAsk Backend is Live!"}

@app.post("/ask", response_model=QueryResponse)
def ask_cricket_question(request: QueryRequest):
    try:
        # 1. Generate SQL with Gemini
        prompt = ChatPromptTemplate.from_messages([
            ("system", CRICKET_DB_SCHEMA),
            ("human", "{question}")
        ])
        chain = prompt | llm
        raw_llm_output = chain.invoke({"question": request.question})
        sql_query = raw_llm_output.content.strip()

        # Clean markdown code formatting if generated
        if sql_query.startswith("```sql"):
            sql_query = sql_query[6:-3].strip()
        elif sql_query.startswith("```"):
            sql_query = sql_query[3:-3].strip()

        raw_data = []
            
        # 2. Execute SQL against database if engine is configured and reachable
        if engine:
            try:
                with engine.connect() as connection:
                    result_proxy = connection.execute(text(sql_query))
                    columns = result_proxy.keys()
                    raw_data = [dict(zip(columns, row)) for row in result_proxy.fetchall()]
            except Exception as db_err:
                # Log the connection warning without crashing the API
                print(f"Notice: Database not reachable yet ({db_err})")
                raw_data = []

        # 3. Formulate Natural Language Answer
        answer_prompt = ChatPromptTemplate.from_messages([
            ("system", "Answer the user question concisely using the query data provided. If data is empty because DB is unconnected, mention that the SQL query was generated."),
            ("human", "Question: {question}\nGenerated SQL: {sql}\nData: {data}\nAnswer:")
        ])
        answer_chain = answer_prompt | llm
        final_answer = answer_chain.invoke({
            "question": request.question,
            "sql": sql_query,
            "data": str(raw_data)
        }).content

        return QueryResponse(
            natural_language_answer=final_answer,
            sql_executed=sql_query,
            raw_data=raw_data
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))