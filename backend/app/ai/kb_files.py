"""Lecture des documents Markdown de backend/knowledge_base/."""

from dataclasses import dataclass
from pathlib import Path

from app.core.config import BASE_DIR

KB_DIR = BASE_DIR / "knowledge_base"


@dataclass(frozen=True)
class KbFile:
    slug: str  # nom du fichier sans extension
    title: str
    content: str  # corps du document (sans l'en-tête ni le titre répété)
    source: str  # ex. "knowledge_base/activer-carte-sim.md"


def parse_document(raw: str, fallback_title: str) -> tuple[str, str]:
    """Extrait (titre, corps) d'un document avec en-tête « --- title: … --- »."""
    title = fallback_title
    body = raw
    if raw.startswith("---"):
        parts = raw.split("---", 2)  # ["", en-tête, reste]
        if len(parts) == 3:
            for line in parts[1].splitlines():
                if line.lower().startswith("title:"):
                    title = line.split(":", 1)[1].strip() or fallback_title
            body = parts[2]
    lines = body.strip().splitlines()
    if lines and lines[0].startswith("# "):  # le titre est déjà dans l'en-tête
        lines = lines[1:]
    return title, "\n".join(lines).strip()


def load_kb_files(directory: Path | None = None) -> list[KbFile]:
    folder = directory or KB_DIR
    files = []
    for path in sorted(folder.glob("*.md")):
        title, content = parse_document(path.read_text(encoding="utf-8"), path.stem)
        if content:
            files.append(
                KbFile(
                    slug=path.stem,
                    title=title,
                    content=content,
                    source=f"knowledge_base/{path.name}",
                )
            )
    return files
