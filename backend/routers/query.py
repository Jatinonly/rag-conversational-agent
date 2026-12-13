from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from schemas import QueryRequest
from services.query_service import query_document as process_query

router = APIRouter()


@router.post("/query")
def query_document(request: QueryRequest):
    return StreamingResponse(
        process_query(request),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
