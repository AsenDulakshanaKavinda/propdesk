from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server.config import settings
from server.routers.admin import router as admin_router
from server.routers.auth import router as auth_router
from server.routers.user import router as user_router
from dotenv import load_dotenv


load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield



app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {"message": "welcome to prop-desk service"}


@app.get("/health")
async def health():
    return {"health": "ok"}


@app.get("/human_in_loop")
async def health():
    return {"health": "ok"}   


app.include_router(router=auth_router, prefix="/auth/v1")
app.include_router(router=admin_router, prefix="/admin/v1")
app.include_router(router=user_router, prefix="/user/v1")

