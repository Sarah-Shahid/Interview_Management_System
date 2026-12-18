from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.errors import register_error_handlers
from app.routers import (
    auth,
    candidates,
    feedback,
    interview_questions,
    interviews,
    questions,
    settings,
    users,
)

app = FastAPI(title="Tech Recruit API")
register_error_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    auth.router,
    users.router,
    questions.router,
    candidates.router,
    interviews.router,
    interview_questions.router,
    feedback.router,
    settings.router,
):
    app.include_router(router, prefix="/api/v1")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
