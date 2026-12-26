# Implementation Plan: Vault workspace export, backup and migration

**Branch** `001-workspace-vault` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Vault](spec.md)

**Input** `specs/001-workspace-vault/spec.md`

## Summary

Add an opt-in Vault workflow alongside project exports. Build the snapshot and access path first, reuse it for schedules and encrypted delivery, then use a shared validation and publication pipeline for clone and migration. Keep application traffic independent of archive processing.

## Technical Context

- **Language/Version** — Python 3.12 and strict TypeScript using the workspace catalog.
- **Primary Dependencies** — Django 5.2.17, DRF, Celery 5.5.3 with Beat, cryptography 50, React, MobX and Propel.
- **Storage** — PostgreSQL for control state and publication, private versioned object storage for encrypted streams and isolated staging, managed keys and secrets.
- **Testing** — Docker pytest unit and app contract suites, web unit tests, two-instance restore fixtures and timed worker runs.
- **Target Platform** — Self-managed Linux deployments and Cloud with browser clients.
- **Project Type** — Existing web monorepo with asynchronous API workers.
- **Performance Goals** — Under 20 minutes for 100,000 issues including queue time and encryption. Stream bounded chunks and measure peak memory, database transaction age and throughput by stage.
- **Constraints** — Fail closed on missing dependencies. No secrets in jobs, logs or notifications. Enforce [limits and interfaces](contracts/api.md) server-side.
- **Scale/Scope** — Independent tenants, concurrent scheduled and manual snapshots, 30-day default retention. Exclude customer-managed keys, replication, HA, redaction and personal data requests.

## Constitution Check

Before research, pass. The constitution contains unratified placeholders only. Apply AGENTS.md and the feature requirements. Reuse existing apps, require unit tests and generate migrations with the lockfile.

After design, pass. No new runtime service in this repository. Existing deployment integrations are enablement prerequisites documented in [research](research.md). Use COPYRIGHT.txt headers for new Python and TypeScript files, uv and its lock for dependency changes, workspace/catalog conventions, the translate skill and locale parity for UI changes. No exceptions.

## Project Structure

### Documentation (this feature)

`specs/001-workspace-vault/` contains [spec.md](spec.md), this plan, [research.md](research.md), [data-model.md](data-model.md), [contracts/api.md](contracts/api.md), [contracts/archive.md](contracts/archive.md) and [quickstart.md](quickstart.md).

### Source Code (repository root)

Proposed additions and integration points

```text
apps/api/plane/
  db/models/vault.py, db/migrations/
  app/urls/vault.py, app/views/vault/, app/serializers/vault.py
  utils/vault/      graph, archive, policy, transport, restore
  bgtasks/vault/    snapshot, delivery, restore, reconciliation
  celery.py, settings/
  tests/unit/, tests/contract/app/
apps/web/
  app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx
  components/vault/, services/vault.service.ts, store/vault.store.ts
packages/types/src/
packages/i18n/src/locales/
```

**Structure Decision** — Register models, routes and tasks through existing app imports. Generate with `uv run python manage.py makemigrations db -n workspace_vault` from `apps/api` and retain the generated migrations_lockfile.txt. Keep provider and policy adapters behind the API.

## Implementation sequence

1. **Snapshot and access (FR-001–008)**. Implement [job invariants](data-model.md), policy checks and audit dispatch. Maintain a versioned registry of workspace tables, join edges, rich-text references and asset owners. Require each model to have an export rule or documented exclusion in coverage tests. Extract live roots then reachable dependencies at one snapshot. Verify [archive](contracts/archive.md) before committing availability. Add one-action export, history, safe failure and resume controls.
2. **Backups (FR-009–013)**. Register minute-based due scans and hourly cleanup with lease recovery. Share checked transport with restore. Expose masked destination editing, UTC preview, pause/resume, retention, overdue deletion and separate delivery status.
3. **Restore (FR-014–021)**. Add file and URL intake, source release, identity mapping and Grants review. Reuse validation for fresh clone and existing target migration. Show conflicts by safe item reference and allow corrected resubmission. Poll active jobs with backoff, clear MobX state on account/workspace changes and keep credentials and links transient.
4. **Release**. Run [validation](quickstart.md) before design partners, self-managed 1.11 and Cloud in order. Enable by workspace only after integration checks. On rollback block starts and publication, revoke access and retain cleanup and audit workers. Track adoption and usability without recording content.

## Complexity Tracking

No gate violations.
