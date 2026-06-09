---
description: Create and run a database migration for the API or connectors
---

This workflow invokes the db-migration Agent Skill to create and run database migrations.

Steps:

1. Invoke the db-migration skill using the skill tool. The skill will guide you through:
   - Determining which package the migration belongs to (API or connectors)
   - Verifying model changes are correct
   - Generating the migration using make commands
   - Reviewing the generated migration file
   - Applying the migration
   - Verifying the migration applied successfully
