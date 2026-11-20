# backend/app/core/utils.py
"""Petites fonctions utilitaires partagées."""

from datetime import date, datetime, timezone


def utcnow() -> datetime:
    """Date et heure actuelles en UTC, avec fuseau horaire (timezone-aware)."""
    return datetime.now(timezone.utc)


def first_day_of_month(value: date) -> date:
    """Premier jour du mois d'une date. Ex. 2027-03-14 -> 2027-03-01."""
    return value.replace(day=1)


def add_months(value: date, months: int) -> date:
    """
    Ajoute (ou retire, si négatif) des mois et renvoie le PREMIER jour du mois obtenu.
    Ex. add_months(date(2027, 3, 14), -2) -> date(2027, 1, 1)
    """
    month_index = value.year * 12 + (value.month - 1) + months
    return date(month_index // 12, month_index % 12 + 1, 1)
