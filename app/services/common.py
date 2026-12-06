from datetime import datetime, timezone
from typing import Any, Dict

from bson import ObjectId
from bson.errors import InvalidId

from app.core.errors import NotFoundError


def now() -> datetime:
    return datetime.now(timezone.utc)


def parse_id(value: str, what: str) -> ObjectId:
    """A malformed id is treated the same as a missing one: 404, not a crash."""
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise NotFoundError(f"{what} not found")


def owned(doc_id: str, user_id: str, what: str) -> Dict[str, Any]:
    """Mongo filter for 'this document, if it belongs to this user'.

    Other users' documents get the same 404 as missing ones, so nobody can
    tell whether someone else's workflow exists.
    """
    return {"_id": parse_id(doc_id, what), "user_id": user_id}


def to_out(doc: Dict[str, Any]) -> Dict[str, Any]:
    out = {k: v for k, v in doc.items() if k not in ("_id", "user_id")}
    out["id"] = str(doc["_id"])
    return out
