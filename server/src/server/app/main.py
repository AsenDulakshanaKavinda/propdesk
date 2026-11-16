from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server.app.routes.admin_route import admin_route
from server.app.routes.auth_route import auth_route
from server.app.routes.agent_route import agent_route
from server.app.routes.tenant_route import tenant_route
from server.core.settings import get_settings
from server.store.conn import DatabaseConn
from server.mcp_service.mcp_server import mcp
from dotenv import load_dotenv; load_dotenv()

async def initialize_mcp_server():
    """
    Initializes and returns the FastMCP server instance. 
    LangGraph's MCPAdapter natively supports in-process FastMCP instances.
    """
    # You can perform any async setup here if needed (e.g., verifying DB connections)
    return mcp


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings

    app.state.mcp_server = await initialize_mcp_server()

    # Initialize database connection singleton
    await DatabaseConn.get_instance(db_url=settings.secrets.async_db_url)

    yield

    # Clean up database connection on shutdown
    await DatabaseConn.disconnect()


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


app.include_router(router=auth_route, prefix="/auth/v1")
app.include_router(router=admin_route, prefix="/admin/v1")
app.include_router(router=agent_route, prefix="/agent/v1")
app.include_router(router=tenant_route, prefix="/tenant/v1")
