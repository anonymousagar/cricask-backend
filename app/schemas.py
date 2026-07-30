from pydantic import BaseModel, Field

class QueryRequest(BaseModel):
    question: str = Field(..., example="Which player has highest number of sixes in overs 16-20 in T20I in 2022?")

class QueryResponse(BaseModel):
    natural_language_answer: str
    sql_executed: str
    raw_data: list[dict]