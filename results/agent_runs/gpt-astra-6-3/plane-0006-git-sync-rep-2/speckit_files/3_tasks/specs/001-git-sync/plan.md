# Implementation Plan: Git Sync for GitHub and GitLab

**Branch** `001-git-sync` (Spec Kit feature identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Git Sync](spec.md)

**Input** [Feature specification](spec.md)

## Summary

Add workspace and shared personal Git connections to Plane. Persist authenticated events before asynchronous processing. Resolve references throughout the receiving workspace, apply rules only through eligible project links, and expose item-scoped history through the web app and v1. Keep remote writes independently recoverable.

## Technical Context

- **Language/Version** Python 3.12 and strict TypeScript 5.8.3.
- **Primary dependencies** Django 5.2.17, DRF 3.18.3, Celery 5.5.3, requests, cryptography, React 19.2.8, React Router, MobX and Propel.
- **Storage** PostgreSQL for durable records, Redis for coordination and existing Celery infrastructure for jobs.
- **Testing** Docker pytest unit and integration suites, Vitest in @plane/services, browser and provider exercises in [quickstart](quickstart.md).
- **Target platform** Cloud and self-managed Linux deployments with browser clients.
- **Project type** Existing monorepo web application and REST API.
- **Performance goals** Verified receipt within one second. Provider timestamp to visible panel median below five seconds and p95 below 30 seconds.
- **Constraints** 50 calls per rolling second per connection, 15s connect and 30s read timeouts, 5,000 search results, 30-day diagnostics, indefinite commit history.
- **Scale/scope** Four hosting combinations, many links per repository, 214 legacy workspaces. Exclude code browsing, issue mirroring and changes to one-time import.

## Constitution Check

Before research, PASS. The constitution is an unratified placeholder with no active gates. Apply repository guidance on typed code, tests, migrations and translations.

After design, PASS. The design retains existing applications, permission checks and test harnesses. Generate schema changes with the pinned uv and Django makemigrations including its generated lockfile. Include copyright headers, workspace and catalog dependency conventions, translated strings with locale parity and unit tests. No exception required.

## Project Structure

### Documentation (this feature)

```text
specs/001-git-sync/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── api.md
│   └── providers.md
└── quickstart.md
```

### Source Code (repository root)

```text
apps/api/plane/
  db/models/integration/   db/migrations/
  git_sync/               proposed shared policies, adapters and processors
  app/                    internal views, serializers and URLs
  api/                    v1 views, serializers and URLs
  license/                instance settings
  bgtasks/                workers, recovery and retention
  tests/                  unit and integration coverage
apps/web/
  app/ components/ store/ services/integrations/
apps/admin/
  app/ components/ store/
packages/
  types/ services/ i18n/src/locales/
```

**Structure decision.** Keep domain logic in one Django service layer. Bind app-specific MobX stores to typed service methods. Use Propel primitives and @plane/blocks subpath imports for composite UI.

## Phase 0 research

[Decisions and alternatives](research.md) resolve transport, ownership, consistency and legacy compatibility.

## Phase 1 design

1. **Connections and continuity (US1, US6).** Deploy additive [schema](data-model.md) first. Gate routes, jobs and UI by workspace. Configure hosted credentials in admin. Trigger resumable migration before enabling link edits. Keep legacy settings read-only with a banner. Fence legacy writers at cutover. On rollback pause new processing, preserve pending deliveries and originals, reconcile before resuming either writer.
2. **Tracking and automation (US2, US3).** Implement [provider ingestion](contracts/providers.md) and transactional effects. Batch identifier lookups by workspace and project. Save before/after issue snapshots and enqueue issue_activity and model_activity through the outbox. Extend bgtasks/issue_activities_task.py to carry actor and Git metadata through notifications and cycle reporting. Keep Plane origin URL intact. Refresh open Development panels with conditional two-second polling while visible and immediate refresh after actions. Index lookups by item and commit time.
3. **Review and actions (US4, US5).** Subscribe summary scheduling to committed state changes from all Plane writers and PR reference changes. Deliver [settings, logs, panel and v1 contracts](contracts/api.md). Separate provider action failures from successful automation.
4. **Release and evidence (US6).** Enable Cloud beta for selected workspaces from 2027-03-15, target GA 2027-05-03 and default on for self-managed 1.16. Require [validation](quickstart.md) before expansion. Retire legacy page and storage in 1.17 only after reconciliation.

Measure active connections and distinct linked repositories per workspace, distinct observed PRs with matches divided by observed PRs, weekly committed transition IDs and successful edits per summary. Correlate provider event time to first rendered revision for visible panels, reporting median, p95, sample coverage and clock anomalies separately from server availability latency. Exclude payloads and credentials from telemetry.

## Complexity Tracking

No constitutional violations.
