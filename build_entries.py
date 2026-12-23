"""Build the read-only Cricsheet supplement from JSON zip archives."""
import json
import sqlite3
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

TARGET = Path(__file__).parent / "data" / "entries.db"
FORMATS = {"T20": "T20I", "Test": "Test", "ODI": "ODI"}
NOT_OUT = {"retired hurt", "absent hurt", "retired not out"}

SCHEMA = """
CREATE TABLE match_innings(
    innings_key INTEGER PRIMARY KEY, cricsheet_id TEXT, innings_no INTEGER,
    start_date TEXT, format TEXT, gender TEXT, team TEXT, opponent TEXT,
    event TEXT, venue TEXT, winner TEXT, result TEXT, stage TEXT,
    UNIQUE(cricsheet_id, innings_no)
);
CREATE TABLE appearances(
    innings_key INTEGER, batter TEXT, wickets_at_entry INTEGER, runs INTEGER,
    PRIMARY KEY(innings_key, batter)
) WITHOUT ROWID;
CREATE TABLE balls(
    innings_key INTEGER, over_number INTEGER, delivery_number INTEGER,
    batter TEXT, bowler TEXT, batter_runs INTEGER, extras INTEGER,
    team_runs INTEGER, legal_ball INTEGER, wides INTEGER, no_balls INTEGER,
    is_boundary INTEGER, wickets_before INTEGER, wickets_lost INTEGER,
    PRIMARY KEY(innings_key, over_number, delivery_number)
) WITHOUT ROWID;
CREATE VIEW batting_entries AS
SELECT i.*, a.batter, a.wickets_at_entry, a.runs
FROM match_innings i JOIN appearances a USING(innings_key);
CREATE VIEW deliveries AS
SELECT i.*, b.over_number, b.delivery_number, b.batter, b.bowler, b.batter_runs,
       b.extras, b.team_runs, b.legal_ball, b.wides, b.no_balls, b.is_boundary,
       b.wickets_before, b.wickets_lost
FROM match_innings i JOIN balls b USING(innings_key);
CREATE VIEW over_scores AS
SELECT innings_key, cricsheet_id, innings_no, start_date, format, gender, team,
       opponent, event, venue, winner, result, stage, over_number,
       SUM(team_runs) AS team_runs, SUM(batter_runs) AS batter_runs,
       SUM(extras) AS extras, SUM(legal_ball) AS legal_balls,
       SUM(wickets_lost) AS wickets_lost
FROM deliveries GROUP BY innings_key, over_number;
"""


def innings_data(innings, key):
    """Record both ends before the wicket ball and retain each batter's first entry."""
    batters = {}
    balls = []
    wickets = 0
    for over in innings["overs"]:
        for sequence, delivery in enumerate(over["deliveries"], 1):
            for name in (delivery["batter"], delivery["non_striker"]):
                batters.setdefault(name, [wickets, 0])
            runs = delivery["runs"]
            batters[delivery["batter"]][1] += runs["batter"]
            extras = delivery.get("extras", {})
            wides = extras.get("wides", 0)
            no_balls = extras.get("noballs", 0)
            lost = sum(w["kind"] not in NOT_OUT for w in delivery.get("wickets", []))
            boundary = runs["batter"] in (4, 6) and not runs.get("non_boundary", False)
            # Store ordinary cricket notation: the first over is 1, including extra balls.
            balls.append((key, over["over"] + 1, sequence, delivery["batter"],
                          delivery["bowler"], runs["batter"], runs["extras"], runs["total"],
                          not (wides or no_balls), wides, no_balls, boundary, wickets, lost))
            wickets += lost
    entries = [(key, name, count, runs) for name, (count, runs) in batters.items()]
    return entries, balls


def import_archive(db, path):
    with ZipFile(path) as archive:
        for filename in archive.namelist():
            if not filename.endswith(".json"):
                continue
            match = json.loads(archive.read(filename))
            info = match["info"]
            event = info.get("event", {})
            if info.get("team_type") == "international":
                format_name = FORMATS[info["match_type"]]
            elif event.get("name") == "Indian Premier League":
                format_name = "IPL"
            else:
                raise ValueError(f"Unsupported competition in {filename}")
            outcome = info["outcome"]
            for number, innings in enumerate(match["innings"], 1):
                if innings.get("super_over") or innings.get("forfeited") or not innings.get("overs"):
                    continue
                team = innings["team"]
                opponent = next(name for name in info["teams"] if name != team)
                row = (Path(filename).stem, number, info["dates"][0], format_name,
                       info["gender"], team, opponent, event.get("name"), info.get("venue"),
                       outcome.get("winner") or outcome.get("eliminator"), outcome.get("result"),
                       event.get("stage"))
                key = db.execute("INSERT INTO match_innings VALUES(NULL,?,?,?,?,?,?,?,?,?,?,?,?)",
                                 row).lastrowid
                entries, balls = innings_data(innings, key)
                db.executemany("INSERT INTO appearances VALUES (?,?,?,?)", entries)
                db.executemany("INSERT INTO balls VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", balls)


def build(paths, target=TARGET):
    with TemporaryDirectory(dir=target.parent) as folder:
        temp = Path(folder) / target.name
        db = sqlite3.connect(temp)
        try:
            db.executescript(SCHEMA)
            for path in paths:
                import_archive(db, path)
            db.execute("CREATE INDEX by_format ON match_innings(format, gender, start_date)")
            print(db.execute("""SELECT format, gender, COUNT(*), MIN(start_date), MAX(start_date)
                                FROM match_innings GROUP BY format, gender""").fetchall())
            db.commit()
        finally:
            db.close()
        temp.replace(target)


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5):
        sys.exit("Expected tests_json.zip odis_json.zip t20s_json.zip [ipl_json.zip]")
    build(sys.argv[1:])
