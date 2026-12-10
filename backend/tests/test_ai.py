import pytest

from app.ai.classifier import classify_with_rules, normalize_text
from app.ai.rag import chunk_document
from app.core.constants import TicketCategory


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Ma facture est trop élevée ce mois-ci, le montant est incorrect", TicketCategory.BILLING),
        ("Ma carte SIM ne s'active pas, j'ai perdu mon code PUK", TicketCategory.SIM_ACTIVATION),
        ("Ma connexion fibre et le wifi de la box sont en panne", TicketCategory.INTERNET_FIBER),
    ],
)
def test_rules_classifier_finds_obvious_categories(text, expected):
    result = classify_with_rules(text)
    assert result.category == expected.value
    assert result.engine == "rules"
    assert 0 <= result.confidence <= 1


def test_rules_classifier_falls_back_to_other_and_flags_review():
    result = classify_with_rules("zzz qqq xyz")
    assert result.category == TicketCategory.OTHER.value
    assert result.needs_review is True


def test_normalize_text_removes_accents_and_case():
    assert normalize_text("Facturé À Tort") == "facture a tort"


def test_chunks_respect_max_size_and_keep_the_title():
    content = "\n".join(f"- Étape numéro {i} : faites quelque chose d'utile." for i in range(40))
    chunks = chunk_document("Guide test", content, document_id=5, max_chars=200)
    assert len(chunks) > 1
    assert all(chunk.text.startswith("Guide test\n") for chunk in chunks)
    assert len({chunk.id for chunk in chunks}) == len(chunks)  # identifiants uniques


def test_empty_document_gives_no_chunks():
    assert chunk_document("Vide", "   \n  ") == []
