from datetime import UTC, datetime

from bson import ObjectId
from pymongo.errors import PyMongoError
from pypdf.errors import PdfReadError

from app.core.constants import SourceStatus
from app.core.storage import download_file
from app.ingestion.chunker import chunk_pages, chunk_plain_text
from app.ingestion.pdf_parser import parse_pdf_bytes
from app.retrieval.embeddings import EmbeddingError, embed_texts
from app.services.audit_service import record_audit_log


async def run_source_ingestion(
    db,
    organization_id: str,
    workspace_id: str,
    source_id: str,
    task_id: str,
    actor_id: str,
    raw_bytes: bytes | None = None,
    raw_text: str | None = None,
    section_label: str = "Source Text",
) -> None:
    """Parse, chunk, embed, and index a source into MongoDB sourceChunks."""
    source_oid = ObjectId(source_id)
    task_oid = ObjectId(task_id)
    ws_oid = ObjectId(workspace_id)

    async def _update_task(status_val: str, progress: int, err: str | None = None):
        await db["ingestionTasks"].update_one(
            {"_id": task_oid, "organizationId": organization_id},
            {
                "$set": {
                    "status": status_val,
                    "progressPct": progress,
                    "errorMessage": err,
                    "updatedAt": datetime.now(UTC),
                }
            },
        )

    try:
        await db["sources"].update_one(
            {"_id": source_oid, "organizationId": organization_id},
            {"$set": {"status": SourceStatus.PROCESSING.value, "updatedAt": datetime.now(UTC)}},
        )
        await _update_task("running", 15)

        source_doc = await db["sources"].find_one(
            {"_id": source_oid, "organizationId": organization_id}
        )
        if not source_doc:
            raise ValueError("Source record missing during ingestion.")

        chunks: list[dict] = []
        pdf_payload = raw_bytes
        if pdf_payload is None and source_doc.get("storageKey"):
            pdf_payload = download_file(source_doc["storageKey"])

        if pdf_payload:
            pages = parse_pdf_bytes(pdf_payload)
            chunks = chunk_pages(pages)
        elif raw_text:
            chunks = chunk_plain_text(raw_text, section_label=section_label)

        if not chunks:
            raise ValueError("No readable text could be extracted from this source.")

        await _update_task("running", 55)
        embeddings = await embed_texts([c["text"] for c in chunks])
        await _update_task("running", 85)

        now = datetime.now(UTC)
        chunk_docs = [
            {
                "_id": ObjectId(),
                "organizationId": organization_id,
                "workspaceId": workspace_id,
                "sourceId": source_id,
                "chunkIndex": chunk["chunk_index"],
                "pageOrSection": chunk["page_or_section"],
                "text": chunk["text"],
                "embedding": embeddings[idx],
                "tokenCount": chunk["token_count"],
                "createdAt": now,
            }
            for idx, chunk in enumerate(chunks)
        ]

        await db["sourceChunks"].delete_many(
            {"organizationId": organization_id, "sourceId": source_id}
        )
        await db["sourceChunks"].insert_many(chunk_docs)

        await db["sources"].update_one(
            {"_id": source_oid, "organizationId": organization_id},
            {
                "$set": {
                    "status": SourceStatus.READY.value,
                    "chunkCount": len(chunk_docs),
                    "errorMessage": None,
                    "updatedAt": now,
                }
            },
        )
        total_sources = await db["sources"].count_documents(
            {"organizationId": organization_id, "workspaceId": workspace_id}
        )
        await db["workspaces"].update_one(
            {"_id": ws_oid, "organizationId": organization_id},
            {"$set": {"sourceCount": total_sources, "updatedAt": now}},
        )
        await _update_task("completed", 100)

        await record_audit_log(
            db,
            organization_id=organization_id,
            actor_id=actor_id,
            workspace_id=workspace_id,
            event_type="source.ingested",
            details={
                "sourceId": source_id,
                "title": source_doc.get("title"),
                "sourceType": source_doc.get("sourceType"),
                "chunkCount": len(chunk_docs),
            },
        )
    except (ValueError, OSError, RuntimeError, PyMongoError, PdfReadError, EmbeddingError) as exc:
        err_msg = str(exc)[:400]
        now = datetime.now(UTC)
        await db["sources"].update_one(
            {"_id": source_oid, "organizationId": organization_id},
            {
                "$set": {
                    "status": SourceStatus.FAILED.value,
                    "errorMessage": err_msg,
                    "updatedAt": now,
                }
            },
        )
        await _update_task("failed", 100, err_msg)
        await record_audit_log(
            db,
            organization_id=organization_id,
            actor_id=actor_id,
            workspace_id=workspace_id,
            event_type="source.failed",
            details={"sourceId": source_id, "error": err_msg},
        )
