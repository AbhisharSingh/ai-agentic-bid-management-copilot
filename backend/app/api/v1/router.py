from fastapi import APIRouter

from . import analysis, audit_log, chat, memory, reports, uploads, workspaces

api_router = APIRouter()
api_router.include_router(workspaces.router, prefix="/workspaces", tags=["workspaces"])
api_router.include_router(uploads.router, prefix="/workspaces", tags=["uploads"])
api_router.include_router(chat.router, prefix="/workspaces", tags=["chat"])
api_router.include_router(analysis.router, prefix="/workspaces", tags=["analysis"])
api_router.include_router(reports.router, prefix="/workspaces", tags=["reports"])
api_router.include_router(memory.router, prefix="/workspaces", tags=["memory"])
api_router.include_router(audit_log.router, prefix="/workspaces", tags=["audit-log"])
