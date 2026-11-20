"""Abonnements : un client possède un forfait associé à un numéro."""

from fastapi import APIRouter, Query

from app.core.deps import AdminUser, ClientUser, DbSession
from app.schemas.subscription import (
    SubscriptionCreate,
    SubscriptionRead,
    SubscriptionUpdate,
)
from app.services import billing_service

router = APIRouter(prefix="/subscriptions", tags=["Abonnements"])


@router.get("/me", response_model=list[SubscriptionRead], summary="Mes abonnements")
def my_subscriptions(user: ClientUser, db: DbSession):
    return billing_service.list_subscriptions(db, user_id=user.id)


@router.get(
    "", response_model=list[SubscriptionRead], summary="Lister les abonnements (admin)"
)
def list_subscriptions(
    admin: AdminUser,
    db: DbSession,
    user_id: int | None = Query(None, description="Filtrer par client"),
):
    return billing_service.list_subscriptions(db, user_id=user_id)


@router.post(
    "",
    response_model=SubscriptionRead,
    status_code=201,
    summary="Associer un forfait à un client",
)
def create_subscription(payload: SubscriptionCreate, admin: AdminUser, db: DbSession):
    return billing_service.create_subscription(db, payload)


@router.patch(
    "/{subscription_id}",
    response_model=SubscriptionRead,
    summary="Modifier un abonnement",
)
def update_subscription(
    subscription_id: int, payload: SubscriptionUpdate, admin: AdminUser, db: DbSession
):
    subscription = billing_service.get_subscription_or_404(db, subscription_id)
    return billing_service.update_subscription(db, subscription, payload)
