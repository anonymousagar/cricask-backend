from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from app.config import settings

def _load_schema() -> str:
    """Reads the db_schema.md context file."""
    if settings.SCHEMA_FILE_PATH.exists():
        with open(settings.SCHEMA_FILE_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return "You are a PostgreSQL expert. Generate raw SQL queries based on user questions."

class LLMService:
    def __init__(self):
        self.schema_context = _load_schema()
        self.llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=0
        )

    def generate_sql(self, question: str) -> str:
        prompt = ChatPromptTemplate.from_messages([
            ("system", self.schema_context),
            ("human", "{question}")
        ])
        chain = prompt | self.llm
        raw_output = chain.invoke({"question": question}).content.strip()

        # Clean markdown wrappers if present
        if raw_output.startswith("```sql"):
            return raw_output[6:-3].strip()
        elif raw_output.startswith("```"):
            return raw_output[3:-3].strip()
        return raw_output

    def generate_natural_answer(self, question: str, sql: str, data: list[dict]) -> str:
        prompt = ChatPromptTemplate.from_messages([
            ("system", "Answer the user's question concisely based on the provided query data."),
            ("human", "Question: {question}\nGenerated SQL: {sql}\nData: {data}\nAnswer:")
        ])
        chain = prompt | self.llm
        return chain.invoke({
            "question": question,
            "sql": sql,
            "data": str(data)
        }).content

llm_service = LLMService()