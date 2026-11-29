import sys
from pathlib import Path

from fastapi import APIRouter, Form, File, UploadFile, HTTPException

from app.schemas import QueryRequest, QueryResponse, SourceInfo

# Support both backend and root directory layouts
BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent

for import_path in (str(PROJECT_DIR), str(BACKEND_DIR)):
    if import_path not in sys.path:
        sys.path.insert(0, import_path)

from rag import ask_question

router = APIRouter()


# Existing RAG API endpoint
@router.post("/api/ask", response_model=QueryResponse)
def ask(request: QueryRequest) -> QueryResponse:

    result = ask_question(request.question)

    sources = [
        SourceInfo(
            section=str(doc.metadata.get("section", "Unknown")),
            source=str(doc.metadata.get("source", "Unknown")),
        )
        for doc in result["documents"]
    ]

    return QueryResponse(
        answer=result["answer"],
        sources=sources
    )


# Frontend-compatible API endpoint
@router.post("/api/assistant/query")
def assistant_query(
    message: str = Form(""),
    language: str = Form("en"),
    session_id: str | None = Form(None),
    file: UploadFile | None = File(None)
):

    # Document processing is not implemented yet
    if file is not None:
        raise HTTPException(
            status_code=501,
            detail="Document processing is not implemented yet."
        )

    # Validate user message
    if not message.strip():
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty."
        )

    # Reuse existing RAG endpoint logic
    result = ask(QueryRequest(question=message.strip()))

    # Return frontend-compatible response
    return {
        "stage": "conversation",
        "message": result.answer,
        "answer": result.answer,
        "sources": [
            source.model_dump()
            for source in result.sources
        ],
        "session_id": session_id
    }