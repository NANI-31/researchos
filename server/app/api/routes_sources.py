import asyncio
from datetime import UTC, datetime
from typing import Annotated, Literal

import httpx
from bson import ObjectId
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
    status,
)

from app.api.deps import (
    find_tenant_record_or_404,
    get_current_user,
    get_database,
    require_roles,
)
from app.connectors import (
    fetch_webpage,
    search_arxiv,
    search_crossref,
    search_openalex,
    validate_public_url,
)
from app.core.constants import (
    FreshnessStatus,
    ReliabilityTier,
    Role,
    SourceStatus,
    SourceType,
)
from app.core.storage import delete_file, upload_file
from app.ingestion.credibility import (
    classify_source_credibility,
    compute_freshness_status,
)
from app.ingestion.pipeline import run_source_ingestion
from app.schemas.source import (
    AcademicImportRequest,
    AcademicSearchResult,
    IngestionTaskOut,
    SourceChunkOut,
    SourceIngestResponse,
    SourceOut,
    SourceUrlIngestRequest,
)
from app.services.audit_service import record_audit_log

router = APIRouter(tags=["sources"])
MAX_PDF_BYTES = 15 * 1024 * 1024  # 15 MB


def _serialize_source(doc: dict) -> SourceOut:
    """Serialize a MongoDB source document into SourceOut."""
    return SourceOut(
        id=str(doc["_id"]),
        organization_id=doc["organizationId"],
        workspace_id=doc["workspaceId"],
        title=doc["title"],
        source_type=SourceType(doc["sourceType"]),
        external_id=doc.get("externalId"),
        authors=doc.get("authors", []),
        venue=doc.get("venue"),
        published_at=doc.get("publishedAt"),
        fetched_at=doc["fetchedAt"],
        url=doc.get("url"),
        reliability_tier=ReliabilityTier(doc["reliabilityTier"]),
        reliability_score=doc["reliabilityScore"],
        freshness_status=FreshnessStatus(doc["freshnessStatus"]),
        status=SourceStatus(doc["status"]),
        chunk_count=doc.get("chunkCount", 0),
        error_message=doc.get("errorMessage"),
        created_by=doc["createdBy"],
        created_at=doc["createdAt"],
        updated_at=doc["updatedAt"],
    )


def _serialize_task(doc: dict) -> IngestionTaskOut:
    """Serialize an ingestionTasks MongoDB document into IngestionTaskOut."""
    return IngestionTaskOut(
        id=str(doc["_id"]),
        source_id=doc["sourceId"],
        status=doc["status"],
        progress_pct=doc.get("progressPct", 0),
        error_message=doc.get("errorMessage"),
        created_at=doc["createdAt"],
        updated_at=doc["updatedAt"],
    )


async def _create_source_and_task(
    db,
    *,
    org_id: str,
    ws_id: str,
    actor_id: str,
    title: str,
    source_type: SourceType,
    external_id: str | None,
    authors: list[str],
    venue: str | None,
    published_at: str | None,
    url: str | None,
    storage_key: str | None,
    freshness_window_days: int,
) -> tuple[dict, dict]:
    """Insert initial queued source and ingestion task documents."""
    now = datetime.now(UTC)
    tier, score = classify_source_credibility(source_type.value, url=url, venue=venue)
    freshness = compute_freshness_status(
        published_at,
        freshness_window_days=freshness_window_days,
        source_type=source_type.value,
    )

    source_oid = ObjectId()
    source_id = str(source_oid)
    source_doc = {
        "_id": source_oid,
        "organizationId": org_id,
        "workspaceId": ws_id,
        "title": title,
        "sourceType": source_type.value,
        "externalId": external_id,
        "authors": authors,
        "venue": venue,
        "publishedAt": published_at,
        "fetchedAt": now,
        "url": url,
        "storageKey": storage_key,
        "reliabilityTier": tier.value,
        "reliabilityScore": score,
        "freshnessStatus": freshness.value,
        "status": SourceStatus.QUEUED.value,
        "chunkCount": 0,
        "errorMessage": None,
        "createdBy": actor_id,
        "createdAt": now,
        "updatedAt": now,
    }
    await db["sources"].insert_one(source_doc)

    task_oid = ObjectId()
    task_doc = {
        "_id": task_oid,
        "organizationId": org_id,
        "workspaceId": ws_id,
        "sourceId": source_id,
        "status": "queued",
        "progressPct": 0,
        "errorMessage": None,
        "createdAt": now,
        "updatedAt": now,
    }
    await db["ingestionTasks"].insert_one(task_doc)
    return source_doc, task_doc


@router.get("/workspaces/{workspace_id}/sources", response_model=list[SourceOut])
async def list_workspace_sources(
    workspace_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[object, Depends(get_database)],
):
    """List all sources ingested into a research workspace."""
    org_id = current_user["organizationId"]
    await find_tenant_record_or_404(db, "workspaces", workspace_id, org_id, label="workspace")

    docs = (
        await db["sources"]
        .find({"organizationId": org_id, "workspaceId": workspace_id})
        .sort("createdAt", -1)
        .to_list(length=200)
    )
    return [_serialize_source(doc) for doc in docs]


@router.post(
    "/workspaces/{workspace_id}/sources/upload",
    response_model=SourceIngestResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def upload_pdf_source(
    workspace_id: str,
    background_tasks: BackgroundTasks,
    current_user: Annotated[dict, Depends(require_roles(Role.ADMIN, Role.RESEARCHER))],
    db: Annotated[object, Depends(get_database)],
    file: Annotated[UploadFile, File(...)],
):
    """Upload a PDF document into a workspace and queue background chunking/embedding."""
    org_id = current_user["organizationId"]
    ws_doc = await find_tenant_record_or_404(
        db, "workspaces", workspace_id, org_id, label="workspace"
    )

    filename = (file.filename or "document.pdf").strip()
    if not filename.lower().endswith(".pdf") and file.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF uploads are supported.",
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(raw_bytes) > MAX_PDF_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="PDF file exceeds the 15 MB limit.",
        )

    storage_key = f"{org_id}/{workspace_id}/{ObjectId()}_{filename}"
    upload_file(storage_key, raw_bytes, content_type="application/pdf")

    source_doc, task_doc = await _create_source_and_task(
        db,
        org_id=org_id,
        ws_id=workspace_id,
        actor_id=current_user["id"],
        title=filename,
        source_type=SourceType.PDF,
        external_id=None,
        authors=[],
        venue="Uploaded PDF",
        published_at=None,
        url=None,
        storage_key=storage_key,
        freshness_window_days=ws_doc.get("freshnessWindowDays", 365),
    )

    background_tasks.add_task(
        run_source_ingestion,
        db,
        org_id,
        workspace_id,
        str(source_doc["_id"]),
        str(task_doc["_id"]),
        current_user["id"],
        raw_bytes=raw_bytes,
    )

    return SourceIngestResponse(
        source=_serialize_source(source_doc),
        task=_serialize_task(task_doc),
    )


@router.post(
    "/workspaces/{workspace_id}/sources/url",
    response_model=SourceIngestResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def ingest_url_source(
    workspace_id: str,
    payload: SourceUrlIngestRequest,
    background_tasks: BackgroundTasks,
    current_user: Annotated[dict, Depends(require_roles(Role.ADMIN, Role.RESEARCHER))],
    db: Annotated[object, Depends(get_database)],
):
    """Fetch a public webpage or PDF URL safely and queue ingestion."""
    org_id = current_user["organizationId"]
    ws_doc = await find_tenant_record_or_404(
        db, "workspaces", workspace_id, org_id, label="workspace"
    )

    try:
        fetched = await fetch_webpage(payload.url)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to fetch URL: {exc}",
        ) from exc

    final_url = fetched["url"]
    existing = await db["sources"].find_one(
        {"organizationId": org_id, "workspaceId": workspace_id, "externalId": final_url}
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This URL has already been ingested into this workspace.",
        )

    is_pdf = bool(fetched.get("is_pdf"))
    raw_bytes = fetched.get("pdf_bytes") if is_pdf else None
    raw_text = None if is_pdf else fetched.get("text", "")
    storage_key = None
    if raw_bytes:
        storage_key = f"{org_id}/{workspace_id}/{ObjectId()}_web.pdf"
        upload_file(storage_key, raw_bytes, content_type="application/pdf")

    source_doc, task_doc = await _create_source_and_task(
        db,
        org_id=org_id,
        ws_id=workspace_id,
        actor_id=current_user["id"],
        title=(payload.title or fetched["title"]).strip(),
        source_type=SourceType.PDF if is_pdf else SourceType.WEBPAGE,
        external_id=final_url,
        authors=fetched.get("authors", []),
        venue="Web Source",
        published_at=fetched.get("published_at"),
        url=final_url,
        storage_key=storage_key,
        freshness_window_days=ws_doc.get("freshnessWindowDays", 365),
    )

    background_tasks.add_task(
        run_source_ingestion,
        db,
        org_id,
        workspace_id,
        str(source_doc["_id"]),
        str(task_doc["_id"]),
        current_user["id"],
        raw_bytes=raw_bytes,
        raw_text=raw_text,
        section_label="Web Article",
    )

    return SourceIngestResponse(
        source=_serialize_source(source_doc),
        task=_serialize_task(task_doc),
    )


@router.get("/connectors/search", response_model=list[AcademicSearchResult])
async def search_academic_connectors(
    current_user: Annotated[dict, Depends(get_current_user)],
    q: Annotated[str, Query(min_length=2, max_length=300)],
    provider: Annotated[Literal["all", "arxiv", "crossref", "openalex"], Query()] = "all",
    limit: Annotated[int, Query(ge=1, le=10)] = 5,
):
    """Search arXiv, Crossref, and OpenAlex APIs and return normalized academic hits."""
    del current_user
    tasks = []
    if provider in ("all", "arxiv"):
        tasks.append(search_arxiv(q, max_results=limit))
    if provider in ("all", "crossref"):
        tasks.append(search_crossref(q, max_results=limit))
    if provider in ("all", "openalex"):
        tasks.append(search_openalex(q, max_results=limit))

    batches = await asyncio.gather(*tasks, return_exceptions=True)
    combined: list[AcademicSearchResult] = []
    for batch in batches:
        if isinstance(batch, Exception):
            continue
        for item in batch:
            combined.append(AcademicSearchResult(**item))
    return combined


@router.post(
    "/workspaces/{workspace_id}/sources/import",
    response_model=SourceIngestResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def import_academic_source(
    workspace_id: str,
    payload: AcademicImportRequest,
    background_tasks: BackgroundTasks,
    current_user: Annotated[dict, Depends(require_roles(Role.ADMIN, Role.RESEARCHER))],
    db: Annotated[object, Depends(get_database)],
):
    """Import an arXiv, Crossref, or OpenAlex paper into a workspace and index its text."""
    org_id = current_user["organizationId"]
    ws_doc = await find_tenant_record_or_404(
        db, "workspaces", workspace_id, org_id, label="workspace"
    )

    existing = await db["sources"].find_one(
        {
            "organizationId": org_id,
            "workspaceId": workspace_id,
            "externalId": payload.external_id,
        }
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This academic source is already imported in this workspace.",
        )

    raw_bytes: bytes | None = None
    storage_key: str | None = None
    if payload.pdf_url:
        try:
            safe_pdf_url = validate_public_url(payload.pdf_url)
            fetched = await fetch_webpage(safe_pdf_url)
            if fetched.get("is_pdf") and fetched.get("pdf_bytes"):
                raw_bytes = fetched["pdf_bytes"]
                storage_key = f"{org_id}/{workspace_id}/{ObjectId()}_{payload.provider}.pdf"
                upload_file(storage_key, raw_bytes, content_type="application/pdf")
        except (ValueError, httpx.HTTPError):
            raw_bytes = None
            storage_key = None

    metadata_text = "\n\n".join(
        part
        for part in [
            f"Title: {payload.title}",
            f"Authors: {', '.join(payload.authors)}" if payload.authors else "",
            f"Venue: {payload.venue}" if payload.venue else "",
            f"Published: {payload.published_at}" if payload.published_at else "",
            f"Abstract:\n{payload.abstract}" if payload.abstract else "",
        ]
        if part
    )

    source_doc, task_doc = await _create_source_and_task(
        db,
        org_id=org_id,
        ws_id=workspace_id,
        actor_id=current_user["id"],
        title=payload.title.strip(),
        source_type=SourceType(payload.provider),
        external_id=payload.external_id,
        authors=payload.authors,
        venue=payload.venue,
        published_at=payload.published_at,
        url=payload.url,
        storage_key=storage_key,
        freshness_window_days=ws_doc.get("freshnessWindowDays", 365),
    )

    background_tasks.add_task(
        run_source_ingestion,
        db,
        org_id,
        workspace_id,
        str(source_doc["_id"]),
        str(task_doc["_id"]),
        current_user["id"],
        raw_bytes=raw_bytes,
        raw_text=None if raw_bytes else metadata_text,
        section_label=f"{payload.provider.upper()} Abstract",
    )

    return SourceIngestResponse(
        source=_serialize_source(source_doc),
        task=_serialize_task(task_doc),
    )


@router.get("/sources/{source_id}/chunks", response_model=list[SourceChunkOut])
async def list_source_chunks(
    source_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[object, Depends(get_database)],
):
    """Return indexed text chunks for a workspace source."""
    org_id = current_user["organizationId"]
    await find_tenant_record_or_404(db, "sources", source_id, org_id, label="source")

    docs = (
        await db["sourceChunks"]
        .find({"organizationId": org_id, "sourceId": source_id})
        .sort("chunkIndex", 1)
        .to_list(length=500)
    )
    return [
        SourceChunkOut(
            id=str(doc["_id"]),
            source_id=doc["sourceId"],
            chunk_index=doc["chunkIndex"],
            page_or_section=doc["pageOrSection"],
            text=doc["text"],
            token_count=doc["tokenCount"],
        )
        for doc in docs
    ]


@router.get("/tasks/{task_id}", response_model=IngestionTaskOut)
async def get_ingestion_task(
    task_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[object, Depends(get_database)],
):
    """Poll the status and progress percentage of an ingestion background task."""
    doc = await find_tenant_record_or_404(
        db, "ingestionTasks", task_id, current_user["organizationId"], label="task"
    )
    return _serialize_task(doc)


@router.delete("/sources/{source_id}", status_code=status.HTTP_200_OK)
async def delete_source(
    source_id: str,
    current_user: Annotated[dict, Depends(require_roles(Role.ADMIN, Role.RESEARCHER))],
    db: Annotated[object, Depends(get_database)],
):
    """Delete a source, its chunks, tasks, and stored file, and update workspace count."""
    org_id = current_user["organizationId"]
    source_doc = await find_tenant_record_or_404(db, "sources", source_id, org_id, label="source")
    ws_id = source_doc["workspaceId"]

    if source_doc.get("storageKey"):
        delete_file(source_doc["storageKey"])

    await db["sourceChunks"].delete_many({"organizationId": org_id, "sourceId": source_id})
    await db["ingestionTasks"].delete_many({"organizationId": org_id, "sourceId": source_id})
    await db["sources"].delete_one({"_id": source_doc["_id"], "organizationId": org_id})

    remaining = await db["sources"].count_documents(
        {"organizationId": org_id, "workspaceId": ws_id}
    )
    await db["workspaces"].update_one(
        {"_id": ObjectId(ws_id), "organizationId": org_id},
        {"$set": {"sourceCount": remaining, "updatedAt": datetime.now(UTC)}},
    )

    await record_audit_log(
        db,
        organization_id=org_id,
        actor_id=current_user["id"],
        workspace_id=ws_id,
        event_type="source.deleted",
        details={"sourceId": source_id, "title": source_doc.get("title")},
    )
    return {"status": "deleted", "source_id": source_id}
