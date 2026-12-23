"""Recognize unambiguous IPL team totals locally. Leave extra constraints to the agent."""
import re

from app.schemas import QueryResponse
from app.services.rankings import TeamOvers


HIGH = {"maximum", "most", "max", "highest"}
LOW = {"minimum", "fewest", "min", "lowest", "least"}
WORDS = set("""
which who what team teams in at the with got have has scored score made runs run
of their they played matches games across all and or for during did total totals
ipl season seasons each separately were was had from
""".split()) | HIGH | LOW
ORDINALS = {"first": 1, "opening": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}


def parse_overs(question):
    text = re.sub(r"(?<=ipl)(?=\d)", " ", question.lower())
    text = re.sub(r"[-–]", " ", text)
    seasons = re.findall(r"\b20\d{2}\b", text)
    if not seasons or len(seasons) > 8:
        return None
    if len(seasons) > 1 and not re.search(r"\b(each|separately)\b", text):
        return None
    text = re.sub(r"\b20\d{2}\b", "", text)
    # Only consume a single, fully specified period. Do not silently drop filters.
    period = re.search(r"\b(first|opening|second|third|fourth|fifth|\d{1,2}(?:st|nd|rd|th))\s+overs?\b", text)
    if not period:
        return None
    ordinal = period.group(1)
    over = ORDINALS.get(ordinal) or int(ordinal[:-2])
    words = set(re.findall(r"\w+", text[:period.start()] + " " + text[period.end():]))
    if not 1 <= over <= 20 or not words <= WORDS or "ipl" not in words:
        return None
    if not words & {"team", "teams"} or not words & {"run", "runs"}:
        return None
    high, low = words & HIGH, words & LOW
    if not (high or low):
        return None
    extremes = "both" if high and low else "highest" if high else "lowest"
    return TeamOvers(action="team_overs", seasons=seasons, first_over=over, last_over=over,
                     metric="total", extremes=extremes)


CHANGE_SEASON = re.compile(
    r"(?:and\s+)?(?:(?:what|how) about\s+|in\s+)?(?:ipl\s*)?(20\d{2})[?.!]*", re.I
)


def direct_plan(question, history):
    # A bare change of season inherits only a previous, fully understood question.
    change = CHANGE_SEASON.fullmatch(question)
    if not change:
        return parse_overs(question)
    for turn in reversed(history):
        plan = parse_overs(turn.question)
        if plan:
            return plan.model_copy(update={"seasons": [int(change.group(1))]})
        if not CHANGE_SEASON.fullmatch(turn.question):
            break
    return None


def team_totals(plan, dates):
    steps = []
    answers = []
    subject = "first-over runs" if plan.first_over == 1 else f"runs in over {plan.first_over}"
    for step, facts in plan.collect(dates):
        steps.append(step)
        if not step.rows:
            answers.append(f"I don't have {step.label} in the recorded matches.")
            continue
        year = step.rows[0]["season"]
        if facts["highest"] == facts["lowest"]:
            answers.append(f"In IPL {year}, all qualifying teams scored {step.rows[0]['runs']} {subject}.")
            continue
        parts = []
        for side, description in (("highest", "most"), ("lowest", "fewest")):
            if plan.extremes not in ("both", side):
                continue
            leaders = [row for row in step.rows if row["team"] in facts[side]]
            for row in leaders:
                parts.append(f"{row['team']} scored the {description} {subject} "
                             f"({row['runs']} in {row['innings']} innings)")
        answers.append(f"In IPL {year}, " + ", while ".join(parts) + ".")
    return QueryResponse(
        natural_language_answer="\n".join(answers),
        raw_data=[row for step in steps for row in step.rows],
        sql_executed=";\n".join(step.sql for step in steps),
        steps=steps,
        result_steps=list(range(1, len(steps) + 1)),
    )
