# Implementation Plan — Git Sync

**Spec Kit branch** `001-add-git-sync` | **Checkout** detached at `18bdefae3` | **Date** 2026-12-08 | [Specification](spec.md)

## Summary

Add GitHub and GitLab connections, project repository links and a Development panel to Plane. The Django API authenticates provider deliveries and persists them for Celery. Workers resolve references in eligible workspaces, update Development, apply project workflow mappings, and maintain review summaries. Provider adapters also serve repository discovery, connection diagnostics, branch creation, and draft creation.

## Technical Context

| Area | Design |
|---|---|
| Language and framework | Python 3.12, Django and DRF in `apps/api`. Strict TypeScript and React in `apps/web`. |
| Existing dependencies | Celery and Beat, Redis, PostgreSQL, requests and cryptography. MobX, Propel primitives and Plane Blocks on the web. |
| Storage | Django models in PostgreSQL with indexed provider identities, scoped foreign keys, and unique receipts and effects. Redis coordinates rate limits. |
| Testing | Backend pytest unit and contract tests in the Docker test stack. Web type, lint and formatting checks and browser acceptance flows. |
| Platform and scope | Plane Cloud and self-managed Linux deployments. GitHub.com, GHES, GitLab.com and self-managed GitLab. Public API v1 and existing Plane web UI. |
| Performance | Acknowledge valid ingress within 1 second. Event-to-panel latency p50 below 5 seconds and p95 below 30 seconds. Up to 5,000 repositories per discovery operation, up to 50 provider calls per second per connection, five-second summary coalescing. |
| Retention and presentation | 30-day logs and replay inputs, up to 2 KB per sanitized response, latest 20 linked commits, 90-day cleanup of unreferenced commits for fully unlinked repositories. Preserve linked history. |

## Constitution Check

**Before research** — The constitution has placeholders and defines no ratified gates. Apply repository guidance for stack, structure, testing, migration generation, translations and copyright headers.

**After design** — The design uses existing Django, Celery, Redis and React entry points. It calls for unit tests and permission contracts, Django-generated migrations and lockfile, and synced locale keys. No exceptions identified.

## Project Structure

| Path | Responsibility |
|---|---|
| `apps/api/plane/db/models/integration/`, `apps/api/plane/db/migrations/` | Git Sync data, legacy provenance and migrations |
| `apps/api/plane/app/{views,serializers,urls}/` | App routes, permissions and provider callbacks |
| `apps/api/plane/api/{views,serializers,urls}/` | Public v1 routes, using the same scoped query and mutation logic |
| `apps/api/plane/utils/`, `apps/api/plane/bgtasks/` | Provider adapters and domain operations, event work, retries and retention |
| `apps/api/plane/authentication/`, `apps/api/plane/utils/instance_config_variables/` | Personal OAuth and instance configuration |
| `apps/api/plane/tests/{unit,contract,smoke}/` | Domain, API boundary and workflow coverage |
| `apps/web/app/`, `apps/web/components/`, `apps/web/services/`, `apps/web/store/` | Workspace and project settings, profile connections, issue Development and editor actions |
| `apps/admin/`, `packages/i18n/src/locales/` | Instance settings and translated UI strings |

Keep the existing monorepo layout. Put shared Git Sync contracts used by web services in the existing Plane types package. Apply repository migrations and copyright conventions during implementation.

## Design Sequence

1. **Connections and links (FR-001–007, FR-020–021).** Implement connection ownership, credential encryption, OAuth callback binding, deployment destination policy, and per-check diagnostics. Deliver GUID-scoped webhook setup and GitHub.com shared ingress. Register GitLab group hooks when authorized and expose manual setup on failure. Build paginated repository discovery with a visible refinement indicator, connection health and repair, and link/unlink state.
2. **Ingress and Development (FR-008–010).** Authenticate before recording work. Route GitHub.com by installation and self-managed/GitLab deliveries by connection. Verify repository eligibility, persist and acknowledge, then normalize events in workers. Project workspace-scoped references, handle reordered events and CI updates, and enforce normal issue visibility at read time.
3. **Automation and summaries (FR-011–015).** Provide workspace defaults and project overrides with project-state validation. Cover branch, open, ready, merged, and closed-without-merge. Detect closure references on merge and default-branch commits. Serialize per-item state changes and reconcile retries. Refresh one provider comment on review reference changes and item state changes. Apply current sharing checks on each write and withdraw obsolete details.
4. **Editor actions and public API (FR-016, FR-018).** Use the chosen link for provider calls and Plane's existing work-item edit permissions. Add branch/draft conflict handling and request idempotency. Expose only the specified v1 reads and link creation.
5. **Operations and rollout (FR-017, FR-019–020, FR-022).** Add scoped logs, replay, retention, and metrics. Import legacy settings and associations once per workspace on first authorized open. Gate Cloud beta from 2027-03-15 and target GA for 2027-05-03. Enable by default in self-managed 1.16 and keep legacy storage through that release.

## Design Artifacts

- [Research and design decisions](research.md)
- [Data model](data-model.md)
- [API, provider and UI contracts](contracts/interfaces.md)
- [Quickstart validation guide](quickstart.md)
