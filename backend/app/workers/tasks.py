import dramatiq

from app.infrastructure.db.session import SessionLocal
from app.workflows.vertical_slice import index_document_record, process_request_workflow


@dramatiq.actor
def ping() -> str:
    print("worker ping received")
    return "pong"


@dramatiq.actor(max_retries=0)
def index_document(document_id: str) -> None:
    with SessionLocal.begin() as session:
        index_document_record(session, document_id)


@dramatiq.actor(max_retries=0)
def run_request_pipeline(request_id: str) -> None:
    with SessionLocal.begin() as session:
        process_request_workflow(session, request_id)
