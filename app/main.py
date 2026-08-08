from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.db import init_db
from app.core.config import settings
from app.api import societies, contributions, claims, ledger


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Umoya — MoMo Burial Society Mini App",
    description="Transparent digital rails for South African burial societies. "
                "Contributions in via MoMo Collections, verified payouts out via "
                "MoMo Disbursements, all on a shared ledger.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(societies.router)
app.include_router(contributions.router)
app.include_router(claims.router)
app.include_router(ledger.router)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok", "momo_mode": settings.momo_mode}
