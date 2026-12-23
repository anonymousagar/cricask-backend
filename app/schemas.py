from pydantic import BaseModel, ConfigDict, Field


class ChatTurn(BaseModel):
    question: str = Field(min_length=1, max_length=3000)
    answer: str = Field(max_length=3000)


class QueryRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=3000, examples=["Who scored the most runs in IPL 2024?"])
    history: list[ChatTurn] = Field(default_factory=list, max_length=5)


class QueryStep(BaseModel):
    label: str
    sql: str
    rows: list[dict]


class QueryResponse(BaseModel):
    natural_language_answer: str
    sql_executed: str
    raw_data: list[dict]
    steps: list[QueryStep] = Field(default_factory=list)
    result_steps: list[int] = Field(default_factory=list)


class ChatResponse(BaseModel):
    answer: str
