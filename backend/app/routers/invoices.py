"""Factures (SIMULÉES)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.constants import InvoiceStatus, Role
from app.core.deps import AdminUser, ClientUser, DbSession, PaginationDep, require_roles
from app.models import User
from app.schemas.common import Page
from app.schemas.invoice import InvoiceRead, InvoiceStatusUpdate
from app.services import billing_service
from app.services.pagination import page_response

router = APIRouter(prefix="/invoices", tags=["Factures (simulées)"])

# Dépendance locale : client OU admin (un agent n'a pas accès aux factures)
ClientOrAdmin = Annotated[User, Depends(require_roles(Role.CLIENT, Role.ADMIN))]


# IMPORTANT : "/me" est déclaré AVANT "/{invoice_id}", sinon FastAPI tenterait
# de lire "me" comme un identifiant entier et répondrait 422.
@router.get("/me", response_model=Page[InvoiceRead], summary="Mes factures")
def my_invoices(
    user: ClientUser,
    db: DbSession,
    pagination: PaginationDep,
    status: InvoiceStatus | None = Query(None, description="Filtrer par statut"),
):
    items, total = billing_service.list_user_invoices(db, user, pagination, status)
    return page_response(items, total, pagination)


@router.get("/{invoice_id}", response_model=InvoiceRead, summary="Détail d'une facture")
def get_invoice(invoice_id: int, user: ClientOrAdmin, db: DbSession):
    return billing_service.get_invoice_for_user(db, invoice_id, user)


@router.patch(
    "/{invoice_id}/status",
    response_model=InvoiceRead,
    summary="Changer le statut (simulation de paiement)",
)
def update_invoice_status(
    invoice_id: int, payload: InvoiceStatusUpdate, admin: AdminUser, db: DbSession
):
    invoice = billing_service.get_invoice_for_user(db, invoice_id, admin)
    return billing_service.set_invoice_status(db, invoice, payload.status)
