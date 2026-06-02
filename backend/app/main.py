import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from app.agents.graph import build_graph, set_compiled_graph
from app.api import candidates, runs
from app.core.config import get_settings
from app.db.session import init_db

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    settings = get_settings()
    async with AsyncSqliteSaver.from_conn_string(settings.resolved_checkpoint_db_path) as checkpointer:
        await checkpointer.setup()
        set_compiled_graph(build_graph(checkpointer))
        logger.info("LangGraph agent pipeline initialized")
        yield
    set_compiled_graph(None)
    logger.info("LangGraph agent pipeline shut down")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="AgenticJobHunt API",
        description="Multi-agent job hunt system",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(candidates.router)
    app.include_router(runs.router)

    @app.get("/health")
    async def health():
        from app.agents.graph import _compiled_graph

        return {
            "status": "ok",
            "service": "agentic-jobhunt",
            "agent_ready": _compiled_graph is not None,
        }

    return app


app = create_app()
