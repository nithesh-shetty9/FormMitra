from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response
from sqlalchemy.orm import Session

from app.api.auth import Principal, current_user
from app.controllers.submission_controller import SubmissionController
from app.core.config import Settings, get_settings
from app.core.database import get_session
from app.schemas.submission import SubmissionCreate, SubmissionList, SubmissionRead

router = APIRouter(prefix="/api/v1/submissions", tags=["submissions"])


def controller(
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    user: Principal | None = Depends(current_user),
) -> SubmissionController:
    return SubmissionController(session, settings, user)


Controller = Annotated[SubmissionController, Depends(controller)]
SubmissionId = Annotated[int, Path(ge=1, le=2_147_483_647)]


@router.post("", response_model=SubmissionRead, status_code=201)
def create_submission(payload: SubmissionCreate, ctl: Controller, response: Response):
    submission, created = ctl.create(payload)
    if not created:
        response.status_code = 200
    return submission


@router.get("", response_model=SubmissionList)
def list_submissions(
    ctl: Controller,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return ctl.list(limit, offset)


@router.get("/{submission_id}", response_model=SubmissionRead)
def get_submission(submission_id: SubmissionId, ctl: Controller):
    return ctl.get(submission_id)


@router.delete("/{submission_id}", status_code=204)
def delete_submission(submission_id: SubmissionId, ctl: Controller):
    ctl.delete(submission_id)
    return Response(status_code=204)
