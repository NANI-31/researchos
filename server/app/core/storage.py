from pathlib import Path
from urllib.parse import urlparse

import boto3
from botocore.config import Config

from app.core.config import settings

LOCAL_STORAGE_DIR = Path(__file__).resolve().parents[2] / "storage"


def is_r2_configured() -> bool:
    """Return True when all Cloudflare R2 credentials and bucket settings are configured."""
    return settings.r2_configured


def get_storage_mode() -> str:
    """Return 'r2' when Cloudflare R2 is active, otherwise 'local'."""
    return "r2" if is_r2_configured() else "local"


def _get_r2_client():
    """Build a boto3 S3-compatible client configured for Cloudflare R2."""
    parsed = urlparse(settings.r2_endpoint_url.strip())
    if parsed.scheme and parsed.netloc:
        endpoint = f"{parsed.scheme}://{parsed.netloc}"
    else:
        endpoint = settings.r2_endpoint_url.strip().rstrip("/")

    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=settings.r2_access_key_id,
        aws_secret_access_key=settings.r2_secret_access_key,
        region_name="auto",
        config=Config(signature_version="s3v4"),
    )


def _get_local_path(key: str) -> Path:
    """Resolve and validate a local fallback path inside server/storage/."""
    LOCAL_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    base_dir = LOCAL_STORAGE_DIR.resolve()
    target = (base_dir / key).resolve()
    if not target.is_relative_to(base_dir):
        raise ValueError("Invalid storage key path.")
    return target


def upload_file(key: str, data: bytes, content_type: str = "application/octet-stream"):
    """Persist bytes to Cloudflare R2 or local fallback disk."""
    if is_r2_configured():
        client = _get_r2_client()
        client.put_object(
            Bucket=settings.r2_bucket_name,
            Key=key,
            Body=data,
            ContentType=content_type,
        )
    else:
        target = _get_local_path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def download_file(key: str) -> bytes:
    """Read stored bytes from Cloudflare R2 or local fallback disk."""
    if is_r2_configured():
        client = _get_r2_client()
        response = client.get_object(Bucket=settings.r2_bucket_name, Key=key)
        return response["Body"].read()
    return _get_local_path(key).read_bytes()


def get_download_url(key: str, filename: str, expires_in: int = 300) -> str:
    """Generate a temporary pre-signed Cloudflare R2 download URL when R2 is active."""
    if not is_r2_configured():
        return ""
    client = _get_r2_client()
    return client.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": settings.r2_bucket_name,
            "Key": key,
            "ResponseContentDisposition": f'attachment; filename="{filename}"',
        },
        ExpiresIn=expires_in,
    )


def delete_file(key: str):
    """Remove an object from Cloudflare R2 or local fallback disk."""
    if is_r2_configured():
        client = _get_r2_client()
        client.delete_object(Bucket=settings.r2_bucket_name, Key=key)
    else:
        target = _get_local_path(key)
        if target.exists():
            target.unlink()
