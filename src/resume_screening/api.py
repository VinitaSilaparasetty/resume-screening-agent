"""A small FastAPI service exposing the screening pipeline over REST.

Typed request and response models mirror the domain. /health is a liveness
probe. /screen validates the payload, screens the pool and records every
decision to the audit trail, then returns the ranking. The service is optional:
install the 'api' extra to use it; the core library and the CLI need none of it.

Run it with: uvicorn resume_screening.api:create_app --factory
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from resume_screening.assessor import Assessor
from resume_screening.audit import AuditStore
from resume_screening.config import Settings, load_settings
from resume_screening.factory import build_assessor
from resume_screening.models import ScreeningResult
from resume_screening.service import screen_and_record
from resume_screening.validation import InvalidInputError, validate_job, validate_resumes

UNPROCESSABLE = 422


class CriterionIn(BaseModel):
    """A hiring requirement in a screen request."""

    name: str
    weight: float
    required: bool = False
    keywords: list[str] = Field(default_factory=list)


class JobIn(BaseModel):
    """The role and its criteria in a screen request."""

    title: str
    criteria: list[CriterionIn]


class ResumeIn(BaseModel):
    """One candidate's application in a screen request."""

    candidate_id: str
    text: str
    candidate_name: str = ""


class ScreenRequest(BaseModel):
    """The body of a POST /screen call."""

    job: JobIn
    resumes: list[ResumeIn]


class OutcomeOut(BaseModel):
    """One criterion's verdict in a screen response."""

    criterion: str
    status: str
    evidence: str


class CandidateOut(BaseModel):
    """A candidate's place in the ranking."""

    candidate_id: str
    score: float
    disqualified: bool
    assessments: list[OutcomeOut]


class ScreenResponse(BaseModel):
    """The ranking returned by POST /screen."""

    job_title: str
    ranking: list[CandidateOut]


class Health(BaseModel):
    """The body of GET /health."""

    status: str
    provider: str


def _to_candidate(verdict: ScreeningResult) -> CandidateOut:
    """Render one screening result as a response candidate."""
    return CandidateOut(
        candidate_id=verdict.candidate_id,
        score=verdict.score,
        disqualified=verdict.disqualified,
        assessments=[
            OutcomeOut(
                criterion=item.criterion.name, status=item.status.value, evidence=item.evidence
            )
            for item in verdict.assessments
        ],
    )


def create_app(
    settings: Settings | None = None,
    store: AuditStore | None = None,
    assessor: Assessor | None = None,
) -> FastAPI:
    """Build the FastAPI app, wiring the audit store and assessor from settings.

    Each dependency can be injected, so a test runs the real endpoints against a
    deterministic assessor and a temporary store with no network.
    """
    active_settings = settings or load_settings()
    audit_store = store or AuditStore(active_settings.audit_path)
    active_assessor = assessor or build_assessor(active_settings)
    app = FastAPI(title="Resume screening service")

    @app.get("/health")
    def health() -> Health:
        """Report that the service is up and which provider it screens with."""
        return Health(status="ok", provider=active_settings.provider)

    @app.post("/screen")
    def screen(request: ScreenRequest) -> ScreenResponse:
        """Validate the payload, screen the pool and return the ranking."""
        try:
            job = validate_job(request.job.model_dump())
            resumes = validate_resumes([resume.model_dump() for resume in request.resumes])
        except InvalidInputError as error:
            raise HTTPException(
                status_code=UNPROCESSABLE, detail={"field": error.field, "message": str(error)}
            ) from error
        ranking = screen_and_record(resumes, job, active_assessor, audit_store)
        return ScreenResponse(job_title=job.title, ranking=[_to_candidate(c) for c in ranking])

    return app
