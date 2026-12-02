"""Regroupe tous les routers sous le préfixe /api/v1."""

from fastapi import APIRouter

from app.routers import (
    ai,
    auth,
    chat,
    invoices,
    kb,
    plans,
    stats,
    subscriptions,
    tickets,
    usage,
    users,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(plans.router)
api_router.include_router(subscriptions.router)
api_router.include_router(usage.router)
api_router.include_router(invoices.router)
api_router.include_router(tickets.router)
api_router.include_router(ai.router)
api_router.include_router(chat.router)
api_router.include_router(kb.router)
api_router.include_router(stats.router)
