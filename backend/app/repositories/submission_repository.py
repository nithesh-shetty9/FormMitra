from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.submission import Submission


class SubmissionRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, data: dict) -> tuple[Submission, bool]:
        submission = Submission(**data)
        self.session.add(submission)
        try:
            self.session.commit()
        except IntegrityError:
            self.session.rollback()
            existing = self.get_by_idempotency_key(data["idempotency_key"])
            if existing is None:
                raise
            return existing, False
        self.session.refresh(submission)
        return submission, True

    def get_by_idempotency_key(self, key: str) -> Submission | None:
        return self.session.scalar(select(Submission).where(Submission.idempotency_key == key))

    def get(self, submission_id: int) -> Submission | None:
        return self.session.get(Submission, submission_id)

    def list(self, limit: int, offset: int, owner_id: int | None = None) -> tuple[list[Submission], int]:
        where = [] if owner_id is None else [Submission.owner_id == owner_id]
        total = self.session.scalar(select(func.count()).select_from(Submission).where(*where))
        query = select(Submission).where(*where).order_by(Submission.id.desc()).limit(limit).offset(offset)
        return list(self.session.scalars(query)), total

    def delete(self, submission: Submission) -> None:
        self.session.delete(submission)
        self.session.commit()
