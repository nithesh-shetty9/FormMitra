from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.submission import Submission


class SubmissionRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, data: dict) -> Submission:
        submission = Submission(**data)
        self.session.add(submission)
        self.session.commit()
        self.session.refresh(submission)
        return submission

    def get(self, submission_id: int) -> Submission | None:
        return self.session.get(Submission, submission_id)

    def list(self, limit: int, offset: int) -> tuple[list[Submission], int]:
        total = self.session.scalar(select(func.count()).select_from(Submission))
        query = select(Submission).order_by(Submission.id.desc()).limit(limit).offset(offset)
        return list(self.session.scalars(query)), total

    def delete(self, submission: Submission) -> None:
        self.session.delete(submission)
        self.session.commit()
