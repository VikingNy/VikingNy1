"""Offline knowledge base built from the OrcaSlicer Wiki (see tools/build_wiki_index.py).

Pure Python, no third-party packages: a BM25 index over Wiki sections.
"""
from __future__ import annotations

import gzip
import json
import math
import re
import threading
from collections import Counter
from importlib import resources

_WORD = re.compile(r"[a-z0-9]+(?:_[a-z0-9]+)*")

# Very small English stop list: the Wiki is in English and the model is told to search in English.
_STOP = set(
    "a an and are as at be by can for from has have how i if in into is it its of on or so that the "
    "their then there these this to was what when where which while will with you your not no do does "
    "also may more most use used using should".split()
)


def _stem(word: str) -> str:
    for suffix in ("ations", "ation", "ings", "ing", "ness", "ies", "ed", "es", "s"):
        if len(word) > len(suffix) + 3 and word.endswith(suffix):
            return word[: -len(suffix)] + ("y" if suffix == "ies" else "")
    return word


def tokenize(text: str) -> list[str]:
    out: list[str] = []
    for tok in _WORD.findall(text.lower()):
        if "_" in tok:  # option keys such as "retraction_length": keep whole key and its parts
            out.append(tok)
            parts = tok.split("_")
        else:
            parts = [tok]
        for p in parts:
            if p and p not in _STOP:
                out.append(_stem(p))
    return out


class WikiKnowledge:
    K1 = 1.4
    B = 0.75

    def __init__(self, data: dict):
        self.meta = {k: data.get(k, "") for k in ("source", "commit", "built")}
        self.pages: dict[str, dict] = {}
        self.docs: list[tuple[str, int]] = []  # (page id, section index)
        self.doc_tf: list[Counter] = []
        self.doc_len: list[int] = []
        df: Counter = Counter()
        for page in data["pages"]:
            self.pages[page["id"]] = page
            for i, sec in enumerate(page["sections"]):
                # Titles are repeated so that they weigh more than body text.
                head = f"{page['title']} {page['id']} {sec['title']}"
                toks = tokenize(head) * 3 + tokenize(sec["text"])
                tf = Counter(toks)
                self.docs.append((page["id"], i))
                self.doc_tf.append(tf)
                self.doc_len.append(len(toks))
                df.update(tf.keys())
        n = max(len(self.docs), 1)
        self.avg_len = sum(self.doc_len) / n
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    # ------------------------------------------------------------------ loading
    @classmethod
    def load_bundled(cls) -> "WikiKnowledge":
        ref = resources.files(__package__).joinpath("wiki_index.json.gz")
        with ref.open("rb") as raw, gzip.open(raw, "rt", encoding="utf-8") as f:
            return cls(json.load(f))

    # ------------------------------------------------------------------ search
    def search(self, query: str, max_results: int = 6) -> list[dict]:
        q = [t for t in tokenize(query) if t in self.idf]
        if not q:
            return []
        scores: list[tuple[float, int]] = []
        for idx, tf in enumerate(self.doc_tf):
            s = 0.0
            dl = self.doc_len[idx]
            for t in q:
                f = tf.get(t)
                if f:
                    s += self.idf[t] * f * (self.K1 + 1) / (f + self.K1 * (1 - self.B + self.B * dl / self.avg_len))
            if s > 0:
                scores.append((s, idx))
        scores.sort(reverse=True)
        results, seen = [], Counter()
        for s, idx in scores:
            page_id, sec_i = self.docs[idx]
            if seen[page_id] >= 2:  # at most two sections per page keeps results diverse
                continue
            seen[page_id] += 1
            page = self.pages[page_id]
            sec = page["sections"][sec_i]
            results.append(
                {
                    "page": page_id,
                    "page_title": page["title"],
                    "section": sec["title"],
                    "url": page["url"],
                    "score": round(s, 2),
                    "excerpt": _excerpt(sec["text"], q),
                }
            )
            if len(results) >= max_results:
                break
        return results

    def read(self, page_id: str, section: str | None = None, max_chars: int = 14000) -> dict:
        page = self.pages.get(page_id) or self._fuzzy_page(page_id)
        if page is None:
            return {"error": f"Unknown page '{page_id}'. Use search_wiki to find page ids."}
        text = page["text"]
        if section:
            want = section.strip().lower()
            for sec in page["sections"]:
                if sec["title"].lower() == want or want in sec["title"].lower():
                    text = f"## {sec['title']}\n\n{sec['text']}"
                    break
        truncated = len(text) > max_chars
        if truncated:
            text = text[:max_chars]
        return {
            "page": page["id"],
            "title": page["title"],
            "url": page["url"],
            "sections": [s["title"] for s in page["sections"]],
            "text": text,
            "truncated": truncated,
        }

    def _fuzzy_page(self, page_id: str):
        key = re.sub(r"[^a-z0-9]+", "_", page_id.lower()).strip("_")
        if key in self.pages:
            return self.pages[key]
        hits = [p for pid, p in self.pages.items() if key and (key in pid or key in p["title"].lower())]
        return hits[0] if len(hits) == 1 else None

    def page(self, page_id: str):
        return self.pages.get(page_id) or self._fuzzy_page(page_id)


def _excerpt(text: str, q_tokens: list[str], width: int = 700) -> str:
    low = text.lower()
    pos = -1
    for t in q_tokens:
        pos = low.find(t)
        if pos >= 0:
            break
    start = max(0, pos - width // 3) if pos >= 0 else 0
    chunk = text[start : start + width].strip()
    return ("…" if start > 0 else "") + chunk + ("…" if start + width < len(text) else "")


_lock = threading.Lock()
_instance: WikiKnowledge | None = None


def get_knowledge() -> WikiKnowledge:
    global _instance
    with _lock:
        if _instance is None:
            _instance = WikiKnowledge.load_bundled()
        return _instance
