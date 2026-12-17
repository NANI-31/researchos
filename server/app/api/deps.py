from typing import Annotated

from bson import ObjectId
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.errors import PyMongoError

from app.core.constants import Role
from app.core.db import connect_to_mongo, get_db_instance
from app.core.security import decode_token

bearer_scheme = HTTPBearer(auto_error=False)


async def get_database():
    """Return the active MongoDB database dependency or connect on demand."""
    db = get_db_instance()
    if db is None:
        try:
            db = await connect_to_mongo()
        except (PyMongoError, OSError, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database connection failed. Check MongoDB URI and Atlas network access.",
            ) from exc
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is not configured or unavailable.",
        )
    return db


def parse_object_id(raw_id: str, label: str = "resource") -> ObjectId:
    """Validate a string ID and return a MongoDB ObjectId or raise 404."""
    if not ObjectId.is_valid(raw_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{label.capitalize()} not found.",
        )
    return ObjectId(raw_id)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[object, Depends(get_database)],
) -> dict:
    """Authenticate the Bearer JWT access token and load the active user record."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    payload = decode_token(credentials.credentials, token_type="access")
    user_id = payload.get("sub", "")
    org_id = payload.get("org_id", "")

    if not ObjectId.is_valid(user_id) or not org_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication subject.",
        )

    user_doc = await db["users"].find_one({"_id": ObjectId(user_id), "organizationId": org_id})
    if not user_doc or not user_doc.get("isActive", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive.",
        )

    return {
        "id": str(user_doc["_id"]),
        "name": user_doc["name"],
        "email": user_doc["email"],
        "role": user_doc["role"],
        "organizationId": user_doc["organizationId"],
    }


def require_roles(*allowed_roles: Role):
    """Build a FastAPI dependency that restricts access to specific user roles."""
    allowed = {role.value for role in allowed_roles}

    async def role_checker(
        current_user: Annotated[dict, Depends(get_current_user)],
    ) -> dict:
        """Check whether the current user holds one of the allowed roles."""
        if current_user["role"] not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient role permissions for this action.",
            )
        return current_user

    return role_checker


async def find_tenant_record_or_404(
    db,
    collection_name: str,
    record_id: str,
    organization_id: str,
    label: str = "resource",
) -> dict:
    """Fetch a MongoDB record scoped to the user's organizationId or raise 404."""
    object_id = parse_object_id(record_id, label=label)
    record = await db[collection_name].find_one(
        {"_id": object_id, "organizationId": organization_id}
    )
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{label.capitalize()} not found.",
        )
    return record
