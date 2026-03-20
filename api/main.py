from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.db.connection import close_pool

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await close_pool()


app = FastAPI(title="Patient Intake API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok"}


from api.routers import calls, transcripts, patients, knowledge

app.include_router(calls.router, prefix="/calls", tags=["calls"])
app.include_router(transcripts.router, tags=["transcripts"])
app.include_router(patients.router, prefix="/patients", tags=["patients"])
app.include_router(knowledge.router, prefix="/knowledge", tags=["knowledge"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
