from __future__ import annotations

import sqlite3
import unittest

from app.retrieval import (
    _fts_query_from_text,
    _search_library_chunks,
)


class TopicRetrievalMatchingTests(unittest.TestCase):
    def _build_library(self, records: list[tuple[int, str, str, str]]) -> sqlite3.Connection:
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute(
            """
            CREATE TABLE documents (
                id INTEGER PRIMARY KEY,
                source_id TEXT,
                title TEXT,
                source_type TEXT,
                source_url TEXT,
                source_path TEXT,
                authors TEXT,
                publisher TEXT,
                published_date TEXT,
                module TEXT,
                topic TEXT,
                scientific_field TEXT,
                vocational_discipline TEXT,
                source_collection TEXT,
                priority INTEGER
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE chunks (
                id INTEGER PRIMARY KEY,
                document_id INTEGER,
                chunk_index INTEGER,
                content TEXT,
                embedding_json TEXT
            )
            """
        )
        conn.execute(
            "CREATE VIRTUAL TABLE chunk_fts USING fts5(content, content='chunks', content_rowid='id')"
        )
        conn.executemany(
            "INSERT INTO documents "
            "(id, source_id, title, source_type, source_path, scientific_field) "
            "VALUES (?, ?, ?, ?, '', 'biology')",
            [(doc_id, source_id, title, "pdf") for doc_id, source_id, title, _ in records],
        )
        conn.executemany(
            "INSERT INTO chunks "
            "(id, document_id, chunk_index, content, embedding_json) "
            "VALUES (?, ?, 0, ?, NULL)",
            [(doc_id, doc_id, content) for doc_id, _, _, content in records],
        )
        conn.execute("INSERT INTO chunk_fts(chunk_fts) VALUES ('rebuild')")
        return conn

    def _search(self, conn: sqlite3.Connection, query: str) -> list[dict[str, object]]:
        return _search_library_chunks(
            conn,
            _fts_query_from_text(query),
            query=query,
            limit=8,
            module=None,
            topic=None,
            scientific_field="biology",
            vocational_discipline=None,
            source_collection=None,
            query_embedding=None,
            coding_focus=False,
        )

    def test_fts_query_uses_full_topic_as_and_query(self) -> None:
        query = _fts_query_from_text(
            "climate change impacts on coral reef microbial ecosystems"
        )

        self.assertIn(" AND ", query)
        self.assertNotIn(" OR ", query)
        self.assertIn('"climate"', query)
        self.assertIn('"microbial"', query)

    def test_full_topic_result_excludes_generic_word_false_positive(self) -> None:
        query = "climate change impacts on coral reef microbial ecosystems"
        conn = self._build_library(
            [
                (1, "generic", "Climate change policy", "Climate change policy discusses transport."),
                (
                    2,
                    "partial",
                    "Climate change on coral reef microbial ecosystems",
                    "Climate change on coral reef microbial ecosystems.",
                ),
                (
                    3,
                    "relevant",
                    "Climate change impacts on coral reef microbial ecosystems",
                    "Climate change impacts on coral reef microbial ecosystems and their food webs.",
                ),
            ]
        )
        rows = self._search(conn, query)
        conn.close()

        self.assertEqual([row["source_id"] for row in rows], ["relevant"])

    def test_partial_topic_only_returns_no_results(self) -> None:
        query = "climate change impacts on coral reef microbial ecosystems"
        conn = self._build_library(
            [
                (1, "generic", "Climate change policy", "Climate change policy discusses transport."),
                (
                    2,
                    "partial",
                    "Climate change on coral reef microbial ecosystems",
                    "Climate change on coral reef microbial ecosystems.",
                ),
            ]
        )
        rows = self._search(conn, query)
        conn.close()

        self.assertEqual(rows, [])


if __name__ == "__main__":
    unittest.main()
