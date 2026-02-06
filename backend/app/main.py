from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import craft_router

app = FastAPI(
    title="PoE Crafting Engine",
    description="Optimal crafting path solver for Path of Exile",
    version="0.1.0",
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Next.js dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(craft_router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok"}
