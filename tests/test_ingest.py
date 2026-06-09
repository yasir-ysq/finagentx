"""Tests for the raw content ingest endpoint and task."""

from unittest.mock import MagicMock, patch


# ---------------------------------------------------------------------------
# Unit tests for the Celery task implementation (no HTTP, no DB)
# ---------------------------------------------------------------------------


def test_ingest_raw_content_impl_skips_blank_content():
    from workers.tasks import ingest_raw_content_impl

    result = ingest_raw_content_impl("   ", "google_calendar:event1", {})
    assert result["status"] == "skipped"
    assert result["source_id"] == "google_calendar:event1"


def test_ingest_raw_content_impl_upsert(tmp_path):
    """Verifies that existing FAISS vectors and chunks are cleared before re-indexing."""
    from workers.tasks import ingest_raw_content_impl

    with (
        patch("workers.tasks.delete_documents_from_faiss") as mock_faiss_del,
        patch("workers.tasks.delete_chunks_from_db") as mock_chunk_del,
        patch("workers.tasks.save_document_chunks", return_value=42) as mock_save,
        patch("workers.tasks.get_embeddings"),
        patch("workers.tasks.FAISS") as mock_faiss_cls,
        patch("workers.tasks.INDEX_PATH") as mock_index_path,
    ):
        mock_index_path.exists.return_value = False
        mock_faiss_instance = MagicMock()
        mock_faiss_cls.from_documents.return_value = mock_faiss_instance

        result = ingest_raw_content_impl(
            "Title: Team Standup\nStart: 2026-01-01T09:00:00",
            "google_calendar:abc123",
            {"source": "google_calendar", "event_id": "abc123"},
        )

        mock_faiss_del.assert_called_once_with("google_calendar:abc123")
        mock_chunk_del.assert_called_once_with("google_calendar:abc123")
        mock_save.assert_called_once()
        assert result["status"] == "success"
        assert result["source_id"] == "google_calendar:abc123"
        assert result["document_id"] == 42


# ---------------------------------------------------------------------------
# HTTP endpoint tests
# ---------------------------------------------------------------------------


def _make_mock_session(existing_doc=None):
    session = MagicMock()
    session.query.return_value.filter.return_value.first.return_value = existing_doc
    return session


def test_ingest_endpoint_accepts_new_event():
    from api.main import app
    from api.auth import require_oauth2_token
    from fastapi.testclient import TestClient

    app.dependency_overrides[require_oauth2_token] = lambda: None
    client = TestClient(app)

    with (
        patch("api.routes.documents.SessionLocal") as mock_db_cls,
        patch("api.routes.documents.ingest_raw_content") as mock_task,
    ):
        mock_db_cls.return_value = _make_mock_session()
        mock_task.delay.return_value.id = "task-001"

        response = client.post(
            "/api/v1/documents/ingest",
            json={
                "content": "Title: Pay rent\nStart: 2026-06-01T08:00:00",
                "source_id": "google_calendar:rent123",
                "title": "Pay rent",
                "metadata": {"source": "google_calendar", "event_id": "rent123"},
            },
        )

    app.dependency_overrides.clear()

    assert response.status_code == 202
    body = response.json()
    assert body["source_id"] == "google_calendar:rent123"
    assert body["status"] == "processing"
    assert body["task_id"] == "task-001"
    assert "/api/v1/documents/google_calendar:rent123/status" in body["status_url"]


def test_ingest_endpoint_missing_source_id_returns_422():
    from api.main import app
    from api.auth import require_oauth2_token
    from fastapi.testclient import TestClient

    app.dependency_overrides[require_oauth2_token] = lambda: None
    client = TestClient(app)

    response = client.post(
        "/api/v1/documents/ingest",
        json={"content": "some text"},
    )

    app.dependency_overrides.clear()
    assert response.status_code == 422


def test_ingest_endpoint_missing_content_returns_422():
    from api.main import app
    from api.auth import require_oauth2_token
    from fastapi.testclient import TestClient

    app.dependency_overrides[require_oauth2_token] = lambda: None
    client = TestClient(app)

    response = client.post(
        "/api/v1/documents/ingest",
        json={"source_id": "google_calendar:abc"},
    )

    app.dependency_overrides.clear()
    assert response.status_code == 422
