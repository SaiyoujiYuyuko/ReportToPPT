"""Utilities for loading and chunking report documents."""

from __future__ import annotations

import pathlib
from dataclasses import dataclass
from typing import Iterable, Iterator


@dataclass(slots=True)
class DocumentSection:
    """Represents a chunk of the source report."""

    title: str
    content: str
    start_page: int | None = None
    end_page: int | None = None


class PlainTextLoader:
    """Load `.txt` reports from disk."""

    def load(self, path: pathlib.Path) -> str:
        if not path.exists():
            raise FileNotFoundError(path)
        return path.read_text(encoding="utf-8")


def chunk_text(
    text: str,
    *,
    chunk_size: int,
    chunk_overlap: int,
    prefix: str = "Section",
) -> Iterable[DocumentSection]:
    """Split a long string into overlapping sections."""

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")
    if chunk_overlap < 0:
        raise ValueError("chunk_overlap cannot be negative")
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    step = chunk_size - chunk_overlap
    for index in range(0, len(text), step):
        chunk = text[index : index + chunk_size]
        if not chunk:
            continue
        yield DocumentSection(title=f"{prefix} {index // step + 1}", content=chunk)


def iter_sections(sections: Iterable[DocumentSection]) -> Iterator[dict[str, str]]:
    """Convert sections into dicts for model prompts."""

    for section in sections:
        yield {
            "title": section.title,
            "content": section.content,
        }
