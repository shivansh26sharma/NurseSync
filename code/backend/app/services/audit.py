"""Audit log: append-only record of logins, patient access, handoffs and admin changes.

Logging must never break the request it describes, so failures are swallowed.
"""
from typing import Optional

from sqlalchemy.orm import Session

from .. import models


def record(db: Session, user: Optional[models.User], action: str, target: str = "", detail: str = "",
           name: str = "") -> None:
    try:
        db.add(models.AuditLog(user_id=user.id if user else None, user_name=(user.name if user else name)[:120],
                               role=user.role if user else "", action=action, target=target[:120], detail=detail[:300]))
        db.commit()
    except Exception:       # pragma: no cover
        db.rollback()
