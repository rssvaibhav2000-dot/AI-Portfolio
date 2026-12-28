"""GLANCE memory layer: local SQLite capture with provenance and permissions.

Real, local only. Recall is TF-IDF over stored text; there is no LLM and
nothing leaves the machine. A source whose permission is revoked is
excluded from recall, contradiction checks and export alike.
"""

import hashlib
import json
import math
import re
import sqlite3
import threading
from collections import Counter

STOP = set(
    "the a an and or to of in is are was for on with as at by it this that "
    "i you he she we they my your".split()
)
_NEGATION = re.compile(r"\b(not|no|never|cancelled|canceled)\b")


def toks(text):
    """Lowercase word tokens, stopwords and single letters removed."""
    return [
        token
        for token in re.findall(r"[a-z0-9]+", text.lower())
        if token not in STOP and len(token) > 1
    ]


class MemoryStore:
    """SQLite-backed memory: capture, dedupe, permissions, TF-IDF recall."""

    def __init__(self, path=":memory:"):
        self._lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        with self._lock:
            self.db.executescript(
                """
                CREATE TABLE IF NOT EXISTS mem(
                    id INTEGER PRIMARY KEY,
                    text TEXT NOT NULL,
                    source TEXT NOT NULL,
                    tags TEXT NOT NULL DEFAULT '',
                    hash TEXT UNIQUE NOT NULL,
                    created TEXT DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS perm(
                    source TEXT PRIMARY KEY,
                    allowed INTEGER NOT NULL
                );
                """
            )
            columns = {row[1] for row in
                       self.db.execute("PRAGMA table_info(mem)")}
            if "pinned" not in columns:  # migrate older databases
                self.db.execute(
                    "ALTER TABLE mem ADD COLUMN pinned INTEGER DEFAULT 0")
            self.db.commit()

    def close(self):
        with self._lock:
            self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    # -- permissions -----------------------------------------------------
    def set_permission(self, source, allowed):
        if not isinstance(source, str) or not source.strip():
            raise ValueError("source must be a non-empty string")
        with self._lock:
            self.db.execute(
                "INSERT OR REPLACE INTO perm VALUES(?, ?)",
                (source, int(bool(allowed))),
            )
            self.db.commit()

    def _allowed(self, source):
        row = self.db.execute(
            "SELECT allowed FROM perm WHERE source = ?", (source,)
        ).fetchone()
        return True if row is None else bool(row[0])

    def _visible_rows(self):
        """All stored rows whose source permission is currently allowed."""
        rows = [dict(r) for r in self.db.execute("SELECT * FROM mem ORDER BY id")]
        return [r for r in rows if self._allowed(r["source"])]

    # -- capture ---------------------------------------------------------
    def capture(self, text, source="chat", tags=""):
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a non-empty string")
        if not isinstance(source, str) or not source.strip():
            raise ValueError("source must be a non-empty string")
        tags = "" if tags is None else str(tags)
        with self._lock:
            if not self._allowed(source):
                return {"stored": False, "reason": "permission_denied",
                        "source": source}
            digest = hashlib.sha256(
                re.sub(r"\s+", " ", text.strip().lower()).encode()
            ).hexdigest()
            cur = self.db.execute(
                "INSERT OR IGNORE INTO mem(text, source, tags, hash) "
                "VALUES(?, ?, ?, ?)",
                (text.strip(), source, tags, digest),
            )
            self.db.commit()
            if cur.rowcount:
                return {"stored": True, "duplicate": False,
                        "id": cur.lastrowid, "source": source}
            existing = self.db.execute(
                "SELECT id FROM mem WHERE hash = ?", (digest,)
            ).fetchone()
            return {"stored": False, "duplicate": True,
                    "id": existing[0] if existing else None, "source": source}

    # -- recall ----------------------------------------------------------
    def recall(self, query, limit=5):
        if not isinstance(query, str):
            raise TypeError("query must be a string")
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("limit must be a positive integer")
        with self._lock:
            rows = self._visible_rows()
        if not rows:
            return []
        docs = [Counter(toks(r["text"] + " " + (r["tags"] or ""))) for r in rows]
        total = len(rows)
        doc_freq = Counter()
        for doc in docs:
            doc_freq.update(doc.keys())
        query_terms = Counter(toks(query))
        out = []
        for row, doc in zip(rows, docs):
            score = sum(
                count * (1 + math.log(doc[term]))
                * math.log(1 + total / (1 + doc_freq[term]))
                for term, count in query_terms.items()
                if term in doc
            )
            if score > 0:
                out.append({
                    "id": row["id"],
                    "text": row["text"],
                    "source": row["source"],
                    "tags": row["tags"],
                    "created": row["created"],
                    "pinned": bool(row.get("pinned")),
                    "score": round(score, 3),
                    "provenance": row["source"],
                })
        return sorted(out, key=lambda item: (not item["pinned"],
                                             -item["score"]))[:limit]

    # -- browse / pin / delete ------------------------------------------
    def list_memories(self, limit=50, pinned_only=False):
        """Recent visible memories, pinned first -- for browsing."""
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("limit must be a positive integer")
        with self._lock:
            rows = self._visible_rows()
        if pinned_only:
            rows = [r for r in rows if r.get("pinned")]
        rows.sort(key=lambda r: (not r.get("pinned"), -r["id"]))
        return [{"id": r["id"], "text": r["text"], "source": r["source"],
                 "tags": r["tags"], "created": r["created"],
                 "pinned": bool(r.get("pinned"))}
                for r in rows[:limit]]

    def set_pinned(self, memory_id, pinned=True):
        with self._lock:
            cur = self.db.execute(
                "UPDATE mem SET pinned = ? WHERE id = ?",
                (int(bool(pinned)), memory_id))
            self.db.commit()
        if not cur.rowcount:
            raise ValueError(f"no memory with id {memory_id}")
        return {"id": memory_id, "pinned": bool(pinned)}

    def delete(self, memory_id):
        with self._lock:
            row = self.db.execute(
                "SELECT text FROM mem WHERE id = ?",
                (memory_id,)).fetchone()
            if row is None:
                raise ValueError(f"no memory with id {memory_id}")
            self.db.execute("DELETE FROM mem WHERE id = ?", (memory_id,))
            self.db.commit()
        return {"deleted": row[0]}

    def contradictions(self):
        """Pairs sharing >=3 content words where exactly one is negated."""
        with self._lock:
            rows = self._visible_rows()
        out = []
        for i, first in enumerate(rows):
            for second in rows[i + 1:]:
                shared = set(toks(first["text"])) & set(toks(second["text"]))
                first_neg = bool(_NEGATION.search(first["text"].lower()))
                second_neg = bool(_NEGATION.search(second["text"].lower()))
                if len(shared) >= 3 and first_neg != second_neg:
                    out.append({"a": first["id"], "b": second["id"],
                                "shared": sorted(shared)})
        return out

    # -- summarize -------------------------------------------------------
    def summarize(self, text, max_sentences=3):
        """Extractive summary: highest term-frequency sentences, in order."""
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        if (isinstance(max_sentences, bool)
                or not isinstance(max_sentences, int) or max_sentences < 1):
            raise ValueError("max_sentences must be a positive integer")
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text)
                     if s.strip()]
        if len(sentences) <= max_sentences:
            return " ".join(sentences)
        freq = Counter(toks(text))
        scored = sorted(
            enumerate(sentences),
            key=lambda pair: -sum(freq[t] for t in toks(pair[1])),
        )
        keep = sorted(index for index, _ in scored[:max_sentences])
        return " ".join(sentences[index] for index in keep)

    # -- import / export -------------------------------------------------
    def export_json(self):
        with self._lock:
            rows = self._visible_rows()
        return json.dumps(
            [{"text": r["text"], "source": r["source"], "tags": r["tags"],
              "pinned": bool(r.get("pinned"))} for r in rows],
            indent=2,
        )

    def import_json(self, data):
        try:
            items = json.loads(data)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError("import data is not valid JSON") from exc
        if not isinstance(items, list):
            raise ValueError("import data must be a JSON list")
        results = []
        for index, item in enumerate(items):
            if not isinstance(item, dict) or not isinstance(
                    item.get("text"), str):
                raise ValueError(
                    f"import item {index} must be an object with text")
            result = self.capture(
                item["text"],
                item.get("source", "import"),
                item.get("tags", ""),
            )
            if item.get("pinned") and result.get("id"):
                self.set_pinned(result["id"], True)
            results.append(result)
        return results
