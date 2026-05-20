---
description: Add a new external connector to the connectors package
---

This workflow invokes the new-connector Agent Skill to integrate a new external service into FinAgentX.

Steps:

1. Invoke the new-connector skill using the skill tool. The skill will guide you through:
   - Asking for vendor details (name, data source, authentication method, required packages)
   - Creating the vendor package under connectors/<vendor>/
   - Implementing the connector class extending BaseConnector
   - Adding configuration to connectors/config.py
   - Adding CLI commands in connectors/cli.py
   - Updating environment files and docker-compose.yml
   - Adding Makefile targets
   - Adding dependencies to connectors/pyproject.toml
   - Writing tests in connectors/tests/
   - Running lint and build checks
