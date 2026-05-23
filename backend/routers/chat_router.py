from pydantic import BaseModel
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from services.chat_service import answer_question

router = APIRouter(
    prefix="/chat",
    tags=["chat"]
)


class AskRequest(BaseModel):
    question: str
    document_id: int | None = None


@router.post("/ask")
def ask_question(request: AskRequest, db: Session = Depends(get_db)):
    return answer_question(
        question=request.question,
        db=db,
        document_id=request.document_id
    )