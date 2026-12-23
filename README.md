# CricAsk

CricAsk is a conversational cricket analytics project. Ask a question in plain English about historical scorecards, players, or matches and get a short answer grounded in recorded data.

> **Project status.** This repository contains the API prototype. The browser chat and multi-step Cricket Knowledge Agent are in local development.

## How the API works

1. FastAPI accepts a question at `POST /api/v1/ask`.
2. Gemini uses the cricket schema guide to translate the question into PostgreSQL.
3. The backend runs the query and asks Gemini to summarize the returned rows. The API returns the answer, the SQL, and the underlying rows.

**Stack** · Python, FastAPI, Gemini, LangChain, SQLAlchemy, PostgreSQL

## What I'm building next

The Cricket Knowledge Agent is designed to identify the facts a question needs, check data coverage, run one or more read-only queries, and use intermediate results to decide what to look up next. The chat presents the answer in a few sentences, with an optional comparison table or chart and visible dataset coverage dates.

- **Compare seasons.** Which IPL teams scored the most and fewest first-over runs in 2024 and 2025?
- **Apply cricket-specific rules.** Which teams averaged the fewest lower-order runs across T20Is, Tests, and ODIs? Count only batters who first came in after the fifth wicket fell.

These examples use ball-by-ball records in the local prototype. The published API requires a populated PostgreSQL database. Results depend on the coverage of that database.

## Run the API locally

```bash
git clone https://github.com/anonymousagar/cricask-backend.git
cd cricask-backend
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

Create a `.env` file in the repository root with a Gemini API key and a connection URL for a PostgreSQL database populated with cricket data. See the [schema guide](data/db_schema.md) for the expected tables and fields.

```dotenv
GOOGLE_API_KEY=your_google_api_key
DATABASE_URL=postgresql://user:password@localhost:5432/cricket
```

```bash
python -m uvicorn app.main:app --port 8000
```

Open the [interactive API docs](http://127.0.0.1:8000/docs) and try **POST /api/v1/ask** with a question covered by your data.

```json
{"question":"Who scored the most ODI career runs in the dataset?"}
```
