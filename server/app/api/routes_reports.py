from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.deps import (
    find_tenant_record_or_404,
    get_current_user,
    get_database,
    require_roles,
)
from app.core.constants import Role
from app.schemas.report import (
    CitationAuditSummary,
    ReportDetailOut,
    ReportSummaryOut,
    ReportVerifyRequest,
    ReportVersionOut,
)
from app.services.audit_service import record_audit_log

router = APIRouter(tags=["reports"])


def _serialize_summary(doc: dict) -> ReportSummaryOut:
    """Serialize a researchReports document into ReportSummaryOut."""
    return ReportSummaryOut(
        id=str(doc["_id"]),
        organization_id=doc["organizationId"],
        workspace_id=doc["workspaceId"],
        title=doc["title"],
        latest_version=int(doc["latestVersion"]),
        latest_run_id=doc["latestRunId"],
        verification_status=doc.get("verificationStatus", "unreviewed"),
        updated_at=doc["updatedAt"],
    )


def _serialize_version(doc: dict) -> ReportVersionOut:
    """Serialize a reportVersions document into ReportVersionOut."""
    return ReportVersionOut(
        id=str(doc["_id"]),
        report_id=doc["reportId"],
        version=int(doc["version"]),
        run_id=doc["runId"],
        title=doc["title"],
        executive_summary=doc.get("executiveSummary", ""),
        sections=doc.get("sections", []),
        research_gaps=doc.get("researchGaps", []),
        uncertainty_notes=doc.get("uncertaintyNotes", []),
        citation_audit=CitationAuditSummary(**(doc.get("citationAudit") or {})),
        verification_status=doc.get("verificationStatus", "unreviewed"),
        verified_by=doc.get("verifiedBy"),
        verification_note=doc.get("verificationNote"),
        created_at=doc["createdAt"],
    )


def _render_markdown(version: ReportVersionOut) -> str:
    """Render a citation-verified report version into downloadable Markdown."""
    lines = [
        f"# {version.title} (v{version.version})",
        "",
        f"**Verification Status**: `{version.verification_status}`  ",
        (
            f"**Citation Audit**: {version.citation_audit.verified_count}/"
            f"{version.citation_audit.total_assertions} verified assertions "
            f"({version.citation_audit.dropped_unsupported_count} unsupported dropped)"
        ),
        "",
        "## Executive Summary",
        version.executive_summary,
        "",
    ]

    for section in version.sections:
        lines.append(f"## {section.heading}")
        for item in section.assertions:
            cites = "; ".join(
                f"[{c.source_title} · {c.page_or_section}]" for c in item.citations
            )
            lines.append(f"- {item.statement} {cites}")
            if item.uncertainty_note:
                lines.append(f"  - *Uncertainty*: {item.uncertainty_note}")
        lines.append("")

    if version.research_gaps:
        lines.append("## Research Gaps")
        for gap in version.research_gaps:
            lines.append(f"- {gap}")
        lines.append("")

    if version.uncertainty_notes:
        lines.append("## Uncertainty & Source Freshness Notes")
        for note in version.uncertainty_notes:
            lines.append(f"- {note}")
        lines.append("")

    return "\n".join(lines)


@router.get("/workspaces/{workspace_id}/reports", response_model=list[ReportSummaryOut])
async def list_workspace_reports(
    workspace_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[object, Depends(get_database)],
):
    """List generated research reports inside a workspace."""
    org_id = current_user["organizationId"]
    await find_tenant_record_or_404(db, "workspaces", workspace_id, org_id, label="workspace")

    docs = (
        await db["researchReports"]
        .find({"organizationId": org_id, "workspaceId": workspace_id})
        .sort("updatedAt", -1)
        .to_list(length=50)
    )
    return [_serialize_summary(doc) for doc in docs]


@router.get("/reports/{report_id}", response_model=ReportDetailOut)
async def get_report_detail(
    report_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[object, Depends(get_database)],
):
    """Return report metadata and all immutable report versions."""
    org_id = current_user["organizationId"]
    report_doc = await find_tenant_record_or_404(
        db, "researchReports", report_id, org_id, label="report"
    )

    version_docs = (
        await db["reportVersions"]
        .find({"organizationId": org_id, "reportId": report_id})
        .sort("version", -1)
        .to_list(length=30)
    )
    summary = _serialize_summary(report_doc).model_dump()
    return ReportDetailOut(
        **summary,
        versions=[_serialize_version(doc) for doc in version_docs],
    )


@router.post("/reports/{report_id}/verify", response_model=ReportVersionOut)
async def verify_report(
    report_id: str,
    payload: ReportVerifyRequest,
    current_user: Annotated[dict, Depends(require_roles(Role.ADMIN, Role.REVIEWER))],
    db: Annotated[object, Depends(get_database)],
):
    """Verify or dispute the latest version of a research report."""
    org_id = current_user["organizationId"]
    report_doc = await find_tenant_record_or_404(
        db, "researchReports", report_id, org_id, label="report"
    )
    latest_ver = int(report_doc["latestVersion"])
    version_doc = await db["reportVersions"].find_one(
        {"organizationId": org_id, "reportId": report_id, "version": latest_ver}
    )
    if not version_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Latest report version not found.",
        )

    now = datetime.now(UTC)
    note = payload.note.strip() or None
    await db["reportVersions"].update_one(
        {"_id": version_doc["_id"], "organizationId": org_id},
        {
            "$set": {
                "verificationStatus": payload.status,
                "verifiedBy": current_user["id"],
                "verificationNote": note,
            }
        },
    )
    await db["researchReports"].update_one(
        {"_id": report_doc["_id"], "organizationId": org_id},
        {"$set": {"verificationStatus": payload.status, "updatedAt": now}},
    )

    version_doc["verificationStatus"] = payload.status
    version_doc["verifiedBy"] = current_user["id"]
    version_doc["verificationNote"] = note

    await record_audit_log(
        db,
        organization_id=org_id,
        actor_id=current_user["id"],
        workspace_id=report_doc["workspaceId"],
        event_type="report.verified",
        details={"reportId": report_id, "version": latest_ver, "status": payload.status},
    )
    return _serialize_version(version_doc)


@router.get("/reports/{report_id}/export")
async def export_report(
    report_id: str,
    current_user: Annotated[dict, Depends(get_current_user)],
    db: Annotated[object, Depends(get_database)],
    export_format: Annotated[Literal["markdown", "json"], Query(alias="format")] = "markdown",
    version: Annotated[int | None, Query(ge=1)] = None,
):
    """Export a citation-verified report version as Markdown or JSON."""
    org_id = current_user["organizationId"]
    report_doc = await find_tenant_record_or_404(
        db, "researchReports", report_id, org_id, label="report"
    )
    target_version = version or int(report_doc["latestVersion"])
    version_doc = await db["reportVersions"].find_one(
        {"organizationId": org_id, "reportId": report_id, "version": target_version}
    )
    if not version_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requested report version not found.",
        )

    serialized = _serialize_version(version_doc)
    await record_audit_log(
        db,
        organization_id=org_id,
        actor_id=current_user["id"],
        workspace_id=report_doc["workspaceId"],
        event_type="report.exported",
        details={"reportId": report_id, "version": target_version, "format": export_format},
    )

    if export_format == "json":
        return serialized

    md_text = _render_markdown(serialized)
    return Response(
        content=md_text,
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="researchos-report-v{target_version}.md"'
        },
    )
