"""A tiny, dependency-free BM25 search engine backed by an inverted index."""

from __future__ import annotations

import heapq
import json
import math
import os
import re
from collections import Counter
from operator import itemgetter
from types import MappingProxyType
from typing import Callable, Iterable, Mapping, Union

_WORD = re.compile(r"\w+")

Documents = Union[Mapping[str, str], Iterable["tuple[str, str]"]]


def tokenize(text: str) -> list[str]:
    """Casefold and split on anything that isn't a letter or digit (Unicode-aware)."""
    return _WORD.findall(text.casefold())


class SearchEngine:
    """Okapi BM25 ranking over an in-memory inverted index.

    >>> engine = SearchEngine()
    >>> engine.bulk_index({"a": "the quick brown fox", "b": "the lazy dog"})
    >>> list(engine.search("quick fox"))
    ['a']
    """

    def __init__(
        self,
        k1: float = 1.5,
        b: float = 0.75,
        tokenizer: Callable[[str], list[str]] = tokenize,
    ):
        self.k1 = k1
        self.b = b
        self.tokenizer = tokenizer
        self._index: dict[str, dict[str, int]] = {}  # term -> {doc_id: term frequency}
        self._lengths: dict[str, int] = {}  # doc_id -> number of tokens
        self._documents: dict[str, str] = {}  # doc_id -> original content
        self._total_tokens = 0
        self._version = 0  # bumped on every change; invalidates cached norms
        self._norms: dict[str, float] = {}
        self._norms_key: tuple = ()

    def __len__(self) -> int:
        return len(self._documents)

    def __contains__(self, doc_id: object) -> bool:
        return doc_id in self._documents

    @property
    def documents(self) -> Mapping[str, str]:
        """Read-only view of indexed documents: ``{doc_id: content}``."""
        return MappingProxyType(self._documents)

    def index(self, doc_id: str, content: str) -> None:
        """Add a document, replacing any existing document with the same id."""
        if not isinstance(content, str):
            raise TypeError(f"content for {doc_id!r} must be str, not {type(content).__name__}")
        tokens = self.tokenizer(content)  # before removal, so a failing tokenizer can't drop the old version
        if doc_id in self._documents:
            self.remove(doc_id)
        for term, tf in Counter(tokens).items():
            self._index.setdefault(term, {})[doc_id] = tf
        self._documents[doc_id] = content
        self._lengths[doc_id] = len(tokens)
        self._total_tokens += len(tokens)
        self._version += 1

    def bulk_index(self, documents: Documents) -> None:
        """Index a ``{doc_id: content}`` mapping or an iterable of ``(doc_id, content)`` pairs."""
        items = documents.items() if isinstance(documents, Mapping) else documents
        for doc_id, content in items:
            self.index(doc_id, content)

    def remove(self, doc_id: str) -> None:
        """Remove a document. Raises ``KeyError`` if it isn't indexed."""
        content = self._documents.pop(doc_id)
        for term in set(self.tokenizer(content)):
            postings = self._index[term]
            del postings[doc_id]
            if not postings:
                del self._index[term]
        self._total_tokens -= self._lengths.pop(doc_id)
        self._version += 1

    def idf(self, term: str) -> float:
        """BM25 inverse document frequency (always positive) of an already-tokenized term."""
        n = len(self._index.get(term, ()))
        return math.log(1 + (len(self._documents) - n + 0.5) / (n + 0.5))

    def search(self, query: str, limit: int | None = None) -> dict[str, float]:
        """Return ``{doc_id: score}`` for documents matching ``query``, best first.

        ``limit`` keeps only the top results (uses a heap, cheaper than a full sort).
        """
        if not self._documents:
            return {}
        norms = self._length_norms()
        scores: dict[str, float] = {}
        for term, qtf in Counter(self.tokenizer(query)).items():
            postings = self._index.get(term)
            if not postings:
                continue
            weight = self.idf(term) * qtf * (self.k1 + 1)
            for doc_id, tf in postings.items():
                scores[doc_id] = scores.get(doc_id, 0.0) + weight * tf / (tf + norms[doc_id])
        if limit is None:
            ranked = sorted(scores.items(), key=itemgetter(1), reverse=True)
        else:
            ranked = heapq.nlargest(limit, scores.items(), key=itemgetter(1))
        return dict(ranked)

    def _length_norms(self) -> dict[str, float]:
        """Per-document BM25 length normalization, cached until the corpus or k1/b change."""
        key = (self._version, self.k1, self.b)
        if self._norms_key != key:
            avgdl = self._total_tokens / len(self._documents) or 1.0
            k1, b = self.k1, self.b
            self._norms = {d: k1 * (1 - b + b * n / avgdl) for d, n in self._lengths.items()}
            self._norms_key = key
        return self._norms

    def save(self, path: str | os.PathLike) -> None:
        """Write documents and parameters to a JSON file (safe to share, unlike pickle)."""
        data = {"k1": self.k1, "b": self.b, "documents": self._documents}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)

    @classmethod
    def load(
        cls, path: str | os.PathLike, tokenizer: Callable[[str], list[str]] = tokenize
    ) -> SearchEngine:
        """Rebuild an engine from :meth:`save` output.

        # ponytail: re-indexes on load so the index always matches the tokenizer;
        # store the postings too if load time on huge corpora ever matters.
        """
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        engine = cls(k1=data["k1"], b=data["b"], tokenizer=tokenizer)
        engine.bulk_index(data["documents"])
        return engine
