
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import traceback

from app.rag.rag_pipeline import ask_policy_question

router = APIRouter()


class QueryRequest(BaseModel):
    question: str


@router.post("/query")
def query_policy(request: QueryRequest):
    try:
        result = ask_policy_question(request.question)
        return result
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
