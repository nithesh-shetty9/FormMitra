from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.repositories.submission_repository import SubmissionRepository
from app.schemas.submission import SubmissionCreate


class SubmissionController:
    def __init__(self, session: Session, settings: Settings):
        self.repository = SubmissionRepository(session)
        self.settings = settings

    def create(self, payload: SubmissionCreate):
        existing = self.repository.get_by_idempotency_key(payload.idempotency_key)
        if existing is not None:
            return existing, False
        return self.repository.create(payload.model_dump())

    def get(self, submission_id: int):
        submission = self.repository.get(submission_id)
        if submission is None:
            raise AppError(404, "not_found", "Submission not found.")
        return submission

    def list(self, limit: int, offset: int) -> dict:
        items, total = self.repository.list(limit, offset)
        return {"items": items, "total": total, "limit": limit, "offset": offset}

    def delete(self, submission_id: int) -> None:
        if not self.settings.allow_submission_delete:
            raise AppError(403, "delete_disabled", "Deleting submissions is disabled on this server.")
        self.repository.delete(self.get(submission_id))
