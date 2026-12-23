# CricAsk

CricAsk is a conversational cricket statistics portal. Ask a question about a player, team or match in plain English. The Cricket Knowledge Agent looks up the evidence, combines results when necessary and replies in a few sentences. You can follow up with “What about 2024?” in the same conversation.

> **Which teams scored the most and fewest first-over runs in IPL 2025?**
>
> Punjab Kings scored the most with 159 runs across 18 innings. Kolkata Knight Riders scored the fewest with 81 across 13 innings.

Those are season totals including extras, playoffs and recorded play in unfinished matches. Super Overs are excluded. The Coverage panel shows the dates available for each competition.

## How the agent works

- **Understand the question.** Identify the competition, time period, metric and comparison. Recent turns help resolve references to a player or season.
- **Retrieve the evidence.** Common IPL over comparisons run directly against delivery records. For open-ended questions, Gemini can request up to eight read-only SQL queries in three batches. One lookup can identify a player and the next can compare that player's seasons.
- **Apply cricket definitions.** Lower-order analysis counts batters who first came in after five wickets fell. A batter who was already at the crease stays excluded. Team averages use innings in which a qualifying batter appeared.
- **Answer in context.** The portal returns a natural-language answer with relevant totals, units and sample sizes. SQL and intermediate results stay on the server during chat.

**Stack** · Python, FastAPI, SQLite, SQLAlchemy, Gemini, LangChain and a browser interface built with HTML, CSS and JavaScript.

## Deploy on Render

Use [Render Blueprints](https://render.com/docs/infrastructure-as-code) to deploy the portal and API together on a free web service.

1. In the Render dashboard, choose **New → Blueprint** and connect this GitHub repository.
2. Enter your Gemini key as `GOOGLE_API_KEY` when prompted. Keep it out of Git.
3. Apply the Blueprint. The build downloads the public Cricsheet archives and creates the SQLite snapshot. The service URL appears in the dashboard when deployment succeeds.

The free service sleeps after inactivity and may take about a minute to wake. The database is rebuilt on each deployment and used read-only. Gemini usage is subject to your API tier. Public demo mode disables diagnostic SQL endpoints and limits chat requests to 20 per minute per service instance.

## Run locally

You need Python 3.11 or later, Git, curl and a Gemini API key. Run the following in a macOS or Linux terminal.

### 1. Install the backend

```bash
git clone https://github.com/anonymousagar/cricask-backend.git
cd cricask-backend
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

### 2. Build the cricket database

Download the four public archives and import them from the repository root. Keep the ZIP files compressed. This creates a local SQLite database at `data/entries.db` with Test, ODI, T20I and IPL records. Repeating the import updates the snapshot. [Cricsheet downloads](https://cricsheet.org/downloads/) · [Data licence and attribution](https://cricsheet.org/licensing/)

```bash
mkdir -p ../cricask-archives
for format in tests odis t20s ipl; do
  curl -fL --retry 3 "https://cricsheet.org/downloads/${format}_json.zip" \
    -o "../cricask-archives/${format}_json.zip" || break
done

python build_entries.py ../cricask-archives/tests_json.zip \
  ../cricask-archives/odis_json.zip ../cricask-archives/t20s_json.zip \
  ../cricask-archives/ipl_json.zip
```

Cricsheet coverage varies by competition and season. The public import supports team scoring, over comparisons and batting entry analysis. Queries that need scorecard-only fields, such as the dismissal type used to credit a bowler with a wicket, require the additional scorecard data. For additional OpenCricket scorecard analysis, users with source access can extract `db/cricket_data.db.xz` to `data/cricket_data.db`. [OpenCricket scorecard database](https://github.com/opencricket/cricdb/tree/main/db)

### 3. Start the portal

Create a file named `.env` in the repository root and enter your key. Leave `DATABASE_URL` unset for local SQLite. You can set `GEMINI_MODEL` to a compatible model available to your key. [Google AI Studio](https://aistudio.google.com/apikey)

```dotenv
GOOGLE_API_KEY=your_gemini_api_key
```

```bash
python -m uvicorn app.main:app --port 8000
```

Open [CricAsk on localhost](http://127.0.0.1:8000/). Start with the first-over question above, then ask “Which team had the highest average instead?” A different team can lead because teams bat in different numbers of innings.

## API

The portal uses `POST /api/v1/chat`. Send a `question` and, for follow-ups, an optional `history` of up to five question-and-answer pairs. The successful response contains a single `answer` field.

```bash
curl http://127.0.0.1:8000/api/v1/chat \
  -H 'Content-Type: application/json' \
  -d '{"question":"Which teams scored the most and fewest first-over runs in IPL 2025?"}'
```

Developers can inspect dataset coverage at `GET /api/v1/coverage` or use `POST /api/v1/ask` for a diagnostic response with SQL and matching rows. [Interactive API documentation](http://127.0.0.1:8000/docs)
