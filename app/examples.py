"""Reviewed scorecard queries for the SQLite demo, executed on each request."""

from app.database import execute_sql
from app.schemas import QueryResponse

EXAMPLES = [
    {
        "category": "Batting",
        "question": "Who had the highest strike rates in IPL 2024 with at least 200 balls faced?",
        "sql": """SELECT b.player_name AS batter, SUM(b.runs) AS runs, SUM(b.balls) AS balls,
       ROUND(100.0 * SUM(b.runs) / SUM(b.balls), 2) AS strike_rate
FROM v_unified_batting_stats b
JOIN matches m ON m.id = b.match_id
JOIN series s ON s.id = m.series_id
WHERE s.series_name = 'Indian Premier League 2024'
GROUP BY b.player_id, b.player_name
HAVING SUM(b.balls) >= 200
ORDER BY strike_rate DESC, balls DESC
LIMIT 5""",
        "answer": "{batter} led IPL 2024 with a strike rate of {strike_rate:.2f}, scoring {runs} runs from {balls} balls among batters who faced at least 200 deliveries.",
    },
    {
        "category": "Bowling",
        "question": "Who had the best bowling average at the 2023 ODI World Cup with 15+ wickets?",
        "sql": """SELECT b.player_name AS bowler, SUM(b.wickets) AS wickets,
       SUM(b.runs) AS runs_conceded,
       ROUND(1.0 * SUM(b.runs) / SUM(b.wickets), 2) AS bowling_average
FROM v_unified_bowling_stats b
JOIN matches m ON m.id = b.match_id
JOIN series s ON s.id = m.series_id
WHERE s.series_name = 'ICC Cricket World Cup 2023'
GROUP BY b.player_id, b.player_name
HAVING SUM(b.wickets) >= 15
ORDER BY bowling_average, wickets DESC
LIMIT 5""",
        "answer": "{bowler} had the lowest bowling average among bowlers with at least 15 wickets. He took {wickets} wickets at {bowling_average:.2f} runs apiece.",
    },
    {
        "category": "Match strategy",
        "question": "In IPL 2024, how often did teams win after choosing to bowl first?",
        "sql": """SELECT t.team_name AS team, COUNT(*) AS matches,
       SUM(m.toss_winner_id = m.winner_team_id) AS wins,
       ROUND(100.0 * AVG(m.toss_winner_id = m.winner_team_id), 1) AS win_pct
FROM matches m
JOIN series s ON s.id = m.series_id
JOIN teams t ON t.id = m.toss_winner_id
WHERE s.series_name = 'Indian Premier League 2024'
  AND m.toss_decision = 'bowling' AND m.winner_team_id IS NOT NULL
GROUP BY t.id, t.team_name
ORDER BY win_pct DESC, matches DESC""",
    },
]


def run_example(example):
    rows = execute_sql(example["sql"])
    if not rows:
        answer = "No matching records were found."
    elif "answer" in example:
        answer = example["answer"].format(**rows[0])
    else:
        wins = sum(row["wins"] for row in rows)
        matches = sum(row["matches"] for row in rows)
        answer = (
            f"Teams that chose to bowl first won {wins} of {matches} decided matches "
            f"({100 * wins / matches:.1f}%). Games without a recorded winner are excluded."
        )
    return QueryResponse(natural_language_answer=answer, sql_executed=example["sql"], raw_data=rows)
