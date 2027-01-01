from sqlalchemy.orm import Session

from app.api.auth import Principal
from app.core.config import Settings
from app.core.errors import AppError
from app.repositories.submission_repository import SubmissionRepository
from app.schemas.submission import SubmissionCreate


class SubmissionController:
    def __init__(self, session: Session, settings: Settings, user: Principal | None = None):
        self.repository = SubmissionRepository(session)
        self.settings = settings
        self.user = user

    @property
    def _scope(self) -> int | None:
        """Limit reads to one owner. None means no limit (admin, or auth off)."""
        return None if self.user is None or self.user.role == "admin" else self.user.id

    def create(self, payload: SubmissionCreate):
        owner = self.user.id if self.user else None
        existing, created = self.repository.get_by_idempotency_key(payload.idempotency_key), False
        if existing is None:
            existing, created = self.repository.create(payload.model_dump() | {"owner_id": owner})
        if existing.owner_id != owner:
            # Never hand one user's record to another who reuses its key.
            raise AppError(409, "key_conflict", "This submission key is already in use.")
        return existing, created

    def get(self, submission_id: int):
        submission = self.repository.get(submission_id)
        if submission is None or (self._scope is not None and submission.owner_id != self._scope):
            raise AppError(404, "not_found", "Submission not found.")
        return submission

    def list(self, limit: int, offset: int) -> dict:
        items, total = self.repository.list(limit, offset, self._scope)
        return {"items": items, "total": total, "limit": limit, "offset": offset}

    def delete(self, submission_id: int) -> None:
        if not self.settings.allow_submission_delete:
            raise AppError(403, "delete_disabled", "Deleting submissions is disabled on this server.")
        self.repository.delete(self.get(submission_id))
