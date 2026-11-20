# backend/app/services/pagination.py
"""Pagination réutilisable pour toutes les listes."""

from dataclasses import dataclass
from typing import Any, Sequence

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session


@dataclass
class Pagination:
    page: int
    page_size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


def paginate(
    db: Session,
    stmt: Select,
    pagination: Pagination,
    *,
    order_by: Sequence[Any] = (),
    options: Sequence[Any] = (),
) -> tuple[list, int]:
    """
    Exécute une requête paginée.
    - stmt      : requête avec les FILTRES (where) mais sans tri ni chargement de relations
    - order_by  : colonnes de tri
    - options   : chargements de relations (joinedload...)
    Retourne (éléments_de_la_page, total_toutes_pages).
    """
    # 1) Le total : on compte les lignes de la requête filtrée
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0

    # 2) La page demandée
    page_stmt = (
        stmt.order_by(*order_by)
        .options(*options)
        .offset(pagination.offset)
        .limit(pagination.page_size)
    )
    items = list(db.scalars(page_stmt).unique().all())
    return items, total


def page_response(items: list, total: int, pagination: Pagination) -> dict:
    """Construit le dictionnaire renvoyé par les routes de liste (validé par Page[...])."""
    return {
        "items": items,
        "total": total,
        "page": pagination.page,
        "page_size": pagination.page_size,
    }
