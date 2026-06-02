# End-to-End Usage Flow

A quick walkthrough of the core FinAgentX loop: upload a document, wait for processing, search it, and query it with RAG.

> **This is an example flow.** It manually uploads a single document via the API to demonstrate the FinAgentX RAG pipeline end-to-end. In practice, you would use the built-in **connectors** to automatically index large volumes of data from external sources.
>
> FinAgentX ships with connectors for **Google Drive** and **Google Calendar** that continuously sync and index all your Drive files and calendar events into the knowledge base — no manual uploads needed. See the **[Connectors README](../connectors/README.md)** for setup and usage.

**Prerequisite:** FinAgentX is running locally (`make setup` or `make up`). See [Onboarding Guide](onboarding.md).

> **Tip:** All the steps below use `curl` for clarity, but you can do the same thing in **Postman**. Import the ready-made collection from [`postman/`](../postman/) or generate one from `http://localhost:8000/openapi.json`.

> **Postman ↔ Git note:** The Postman collection in this repo is **not** live-synced with GitHub. If you make changes to the collection inside Postman, you must manually **export** the updated collection/environment and copy the files back into the `postman/` directory, then commit them. Likewise, if someone else updates the files in the repo, you need to **import** them into Postman again. I was unable to connect Postman directly to the code repository — the enterprise/paid version of Postman may support native Git integration, but the free tier does not.

---

## 1. Get an Auth Token

```bash
export TOKEN=$(make token | jq -r .access_token)
```

---

## 2. Upload a Document

```bash
curl -X POST http://localhost:8000/api/v1/documents/ \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@/path/to/notes.txt"
```

Allowed file types: `.txt`, `.csv`, `.md`, `.markdown`

Response (202):
```json
{
  "filename": "notes.txt",
  "task_id": "abc-123",
  "status": "processing",
  "status_url": "/api/v1/documents/notes.txt/status",
  "message": "File accepted and queued for processing"
}
```

Save the `task_id` for the next step.

---

## 3. Poll Until Processing Completes

Check the Celery task status:

```bash
curl -s http://localhost:8000/api/v1/tasks/abc-123 \
  -H "Authorization: Bearer $TOKEN" | jq .
```

Or check by filename:

```bash
curl -s http://localhost:8000/api/v1/documents/notes.txt/status \
  -H "Authorization: Bearer $TOKEN" | jq .
```

Wait until `status` is `ready`. Processing time depends on file size.

> **Troubleshooting:** If `status` stays `processing` for more than a minute, check the `last_error` field in the response — it will contain the error message from the most recent attempt. The worker retries up to 3 times (60 s apart) before marking the document as `failed`. Common causes: Ollama not running, Redis broker unreachable, or file-read errors.

---

## 4. Search Documents (Vector Similarity)

```bash
curl -X POST http://localhost:8000/api/v1/documents/search \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "monthly expenses", "top_k": 5}'
```

Returns matching document chunks ranked by similarity.

### Score Threshold

The search API includes a `score_threshold` parameter (default: 0.5) that filters results based on cosine similarity:

- **Higher scores mean better matches** (range: 0.0 to 1.0)
- Default threshold of 0.5 provides high-quality, precise results
- For broader searches, reduce the threshold to 0.1-0.2
- Use `score_threshold: 0.0` to return all results regardless of similarity

Example with lower threshold:
```bash
curl -X POST http://localhost:8000/api/v1/documents/search \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "snowflake", "top_k": 5, "score_threshold": 0.1}'
```

---

## 5. Run a RAG Query (LLM-Powered Answer)

```bash
curl -X POST http://localhost:8000/api/v1/rag/query \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "What were my total expenses last month?", "k": 5}'
```

Response:
```json
{
  "query": "What were my total expenses last month?",
  "answer": "Based on your documents, ...",
  "sources": [
    {"filename": "notes.txt", "chunk": "...", "score": 0.87}
  ]
}
```

### Score Threshold for RAG

The RAG query endpoint also supports a `score_threshold` parameter (default: 0.8) that filters retrieved documents:

- Uses L2 distance (lower scores mean better matches, opposite of cosine similarity)
- Default threshold of 0.8 provides high-quality, precise results
- For broader searches, reduce the threshold to 0.1-0.3
- Use `score_threshold: 2.0` to return all results regardless of distance

Example with lower threshold:
```bash
curl -X POST http://localhost:8000/api/v1/rag/query \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the key Snowflake concepts?", "k": 5, "score_threshold": 0.3}'
```

---

## 6. Replace or Delete a Document

**Replace:**
```bash
curl -X PUT http://localhost:8000/api/v1/documents/notes.txt \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@/path/to/updated-notes.txt"
```

**Delete:**
```bash
curl -X DELETE http://localhost:8000/api/v1/documents/notes.txt \
  -H "Authorization: Bearer $TOKEN"
```

Both return a `task_id` — poll as in Step 3.

---

## Quick Reference

| Step | Endpoint | Method |
|------|----------|--------|
| Upload | `/api/v1/documents/` | POST |
| Task status | `/api/v1/tasks/{task_id}` | GET |
| Document status | `/api/v1/documents/{filename}/status` | GET |
| Search | `/api/v1/documents/search` | POST |
| RAG query | `/api/v1/rag/query` | POST |
| Replace | `/api/v1/documents/{filename}` | PUT |
| Delete | `/api/v1/documents/{filename}` | DELETE |
