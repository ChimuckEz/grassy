from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import init_db
from routers import events, groups, plants, upload


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Garden Admin", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router, prefix="/api", tags=["upload"])
app.include_router(plants.router, prefix="/api", tags=["plants"])
app.include_router(groups.router, prefix="/api", tags=["groups"])
app.include_router(events.router, prefix="/api", tags=["events"])


@app.get("/api/health")
async def health():
    return {"status": "ok"}

