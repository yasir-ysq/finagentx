---
description: Add a new FastAPI API endpoint with route, schemas, tests, and registration
---

This workflow invokes the new-api-endpoint Agent Skill to scaffold a new REST endpoint for the FinAgentX API.

Steps:

1. Invoke the new-api-endpoint skill using the skill tool. The skill will guide you through:
   - Asking for endpoint details (name, HTTP methods, URL path, purpose, request/response shape)
   - Creating the route file at src/api/routes/<name>.py
   - Registering the router in src/api/main.py
   - Adding database models (if needed) in src/db/models.py
   - Adding Celery tasks (if needed) in src/workers/tasks.py
   - Writing tests in tests/test_<name>.py
   - Running lint and format checks
