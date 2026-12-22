from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from .api import api, ops
from .db import cfg, engine, one

app = FastAPI(title="SupportFlow • fictional demo")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[cfg.ui_origin],
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(api)
app.include_router(ops)


@app.exception_handler(SQLAlchemyError)
async def db_error(request, exc):
    return JSONResponse(
        {"detail": "Conflict or storage unavailable. Retry shortly."},
        status_code=409 if isinstance(exc, IntegrityError) else 503,
    )


@app.get("/ready")
def ready():
    with engine.connect() as c:
        if one(c, "select id from knowledge_chunks limit 1"):
            return {"ready": True}
        return JSONResponse({"ready": False}, status_code=503)


@app.get("/health")
def health():
    return {"status": "ok"}
