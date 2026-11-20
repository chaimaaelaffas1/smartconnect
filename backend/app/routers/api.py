"""Regroupe tous les routers sous le préfixe /api/v1."""

from fastapi import APIRouter

from app.routers import auth, users

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(users.router)
