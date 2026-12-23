"""Cricket calculations with explicit units, eligibility, and tie handling."""
from fractions import Fraction
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.database import execute_sql
from app.schemas import QueryStep


class Ranking(BaseModel):
    model_config = ConfigDict(extra="forbid")
    extremes: Literal["highest", "lowest", "both"]
    minimum_innings: int = Field(default=1, ge=1)
    metric: Literal["total", "average"]

    def score(self, row):
        if self.metric == "average":
            return Fraction(row["runs"], row["innings"])
        return row["runs"]

    def collect(self, dates):
        """Rank on exact values. Give the writer both totals and per-innings rates."""
        for label, sql in self.queries(dates):
            rows = [row for row in execute_sql(sql) if row["innings"] >= self.minimum_innings]
            rows.sort(key=self.score, reverse=self.extremes != "lowest")
            facts = {}
            if rows:
                high = max(self.score(row) for row in rows)
                low = min(self.score(row) for row in rows)
                facts["highest"] = [row["team"] for row in rows if self.score(row) == high]
                facts["lowest"] = [row["team"] for row in rows if self.score(row) == low]
            for row in rows:
                row["average_runs"] = round(row["runs"] / row["innings"], 2)
            yield QueryStep(label=label, sql=sql, rows=rows), facts


class TeamOvers(Ranking):
    action: Literal["team_overs"]
    seasons: list[int] = Field(min_length=1, max_length=8)
    first_over: int = Field(ge=1, le=20)
    last_over: int = Field(ge=1, le=20)
    include_extras: bool = True

    @model_validator(mode="after")
    def validate_range(self):
        if self.first_over > self.last_over or not all(1900 <= year <= 2100 for year in self.seasons):
            raise ValueError("Check the order of the overs and the season years.")
        return self

    def queries(self, dates):
        if "IPL" not in dates.get("deliveries", {}):
            raise ValueError("IPL over records are unavailable.")
        if self.first_over == self.last_over:
            period = "first over" if self.first_over == 1 else f"over {self.first_over}"
        else:
            period = f"overs {self.first_over}–{self.last_over}"
        unit = "totals" if self.metric == "total" else "averages per innings"
        runs = "team_runs" if self.include_extras else "batter_runs"
        for year in dict.fromkeys(self.seasons):
            label = f"IPL {year}, {period} {unit}"
            if not self.include_extras:
                label += " excluding extras"
            # Aggregate all teams once so both extremes use exactly the same population.
            yield label, f"""SELECT {year} AS season, team, COUNT(DISTINCT innings_key) AS innings,
       SUM({runs}) AS runs
FROM deliveries
WHERE format='IPL' AND start_date BETWEEN '{year}-01-01' AND '{year}-12-31'
  AND over_number BETWEEN {self.first_over} AND {self.last_over}
GROUP BY team ORDER BY team"""


class EntryRuns(Ranking):
    action: Literal["entry_runs"]
    formats: list[Literal["T20I", "Test", "ODI"]] = Field(min_length=1, max_length=3)
    years: int = Field(ge=1, le=100)
    gender: Literal["male", "female"]
    wickets: int = Field(default=5, ge=0, le=9)

    def queries(self, dates):
        end = dates.get("entries")
        if not end:
            raise ValueError("Batting entry records are unavailable.")
        group = "Men’s" if self.gender == "male" else "Women’s"
        for format_name in dict.fromkeys(self.formats):
            label = (f"{group} {format_name}, {self.metric} lower-order runs, "
                     f"{self.years} years through {end}, entry at {self.wickets}+ wickets")
            yield label, f"""WITH per_innings AS (
  SELECT team, cricsheet_id, innings_no, SUM(runs) AS contribution
  FROM batting_entries
  WHERE gender='{self.gender}' AND format='{format_name}'
    AND wickets_at_entry >= {self.wickets}
    AND start_date > date('{end}', '-{self.years} years') AND start_date <= '{end}'
  GROUP BY team, cricsheet_id, innings_no
)
SELECT '{format_name}' AS format, team, COUNT(*) AS innings, SUM(contribution) AS runs
FROM per_innings GROUP BY team ORDER BY team"""
