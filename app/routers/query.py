from fastapi import APIRouter, HTTPException
from app.schemas import QueryRequest, QueryResponse
from app.services.llm_service import llm_service
from app.database import execute_sql

router = APIRouter(prefix="/api/v1", tags=["Cricket Queries"])

@router.post("/ask", response_model=QueryResponse)
def ask_question(request: QueryRequest):
    try:
        # 1. Generate SQL via Gemini
        sql_query = llm_service.generate_sql(request.question)
        
        # 2. Run query against Database
        raw_data = execute_sql(sql_query)
        
        # 3. Formulate natural language answer
        answer = llm_service.generate_natural_answer(request.question, sql_query, raw_data)

        return QueryResponse(
            natural_language_answer=answer,
            sql_executed=sql_query,
            raw_data=raw_data
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))