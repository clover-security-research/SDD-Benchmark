# Git Sync implementation plan

**Feature** `001-git-sync` (detached checkout) · **Date** 2026-12-08 · [Specification](spec.md)

## Summary

Extend Plane's integration settings and work-item detail with GitHub Cloud, GitHub Enterprise Server and GitLab. Share authorization across web and public endpoints. Persist verified deliveries before acknowledging them and process them with Celery. Keep repository identity stable across connections, with workspace-scoped history and explicit publishing permission.

## Technical context

| Area                 | Design                                                                                                                                                                                     |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Language and runtime | Python 3.12, Django REST Framework and Celery on the existing Linux deployment. TypeScript, React and MobX in the web app                                                                  |
| Storage              | PostgreSQL for durable state, encrypted secrets and work dispatch. Existing Redis infrastructure for distributed throttling and the existing Celery broker configuration for task delivery |
| Verification         | Docker pytest unit, contract and functional coverage, frontend unit coverage in the existing package test framework, and provider acceptance per [quickstart](quickstart.md)               |
| Targets              | Acknowledge verified deliveries within 1 second. Median event-to-panel under 5 seconds and p95 under 30 seconds. Connect each provider variant within 10 minutes                           |
| Bounds               | 50 outbound calls/s per connection, 5,000 results per listing, 30-day diagnostics, 2 KB sanitized diagnostic body excerpts and up to 20 linked commits per panel                           |
| Rollout              | Workspace beta access from 2027-03-15, Cloud GA target 2027-05-03, self-managed on by default in 1.16. Reconcile the 214 legacy workspaces in the PRD before 1.17 retirement               |

## Constitution check

Pre-research gate passed. The constitution in `.specify/memory/constitution.md` is an unfilled template. Apply the repository requirements in `AGENTS.md`.

Post-design gate passed. The design stays within the existing Django, Celery and React applications. Implementation uses generated Django migrations and the paired migration lockfile, the pinned uv version, standard app stores and shared types, locale-key parity, copyright headers and unit coverage. No constitution exceptions were identified.

## Repository placement

| Area                     | Paths                                                                                                                                                                                                        |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Persistence and workflow | `apps/api/plane/db/models/integration/`, `apps/api/plane/db/migrations/`, a shared Git Sync module under `apps/api/plane/utils/`, and `apps/api/plane/bgtasks/`                                              |
| Web and public APIs      | `apps/api/plane/app/` and `apps/api/plane/api/` respectively, delegating to shared workspace, project and issue authorization                                                                                |
| Instance controls        | `apps/api/plane/utils/instance_config_variables/`, existing license configuration paths and `apps/admin/components/authentication/`                                                                          |
| User surfaces            | Workspace and project settings in `apps/web/app/`, profile settings, `apps/web/components/integration/`, `apps/web/components/issues/issue-detail/`, `apps/web/services/integrations/` and `apps/web/store/` |
| Shared and test assets   | `packages/types/`, `packages/i18n/`, and `apps/api/plane/tests/`                                                                                                                                             |

## Phase 0 — Research

[Research decisions](research.md) establish provider routing, network and credential controls, effects and rollout boundaries.

## Phase 1 — Design

1. **Connections and links (FR-001–006, FR-016, FR-018).** Add feature gating and instance credentials, workspace and profile connection flows, pre-save diagnostics, webhook setup, discovery and project mappings. Recheck the personal owner's consent and current repository access on each relevant operation. Copy workspace defaults into new links. Keep project mappings limited to states in that project.
2. **Ingress and development history (FR-004, FR-006–011).** Verify proof before routing, then commit receipt and a dispatch record in one transaction. A worker normalizes provider events and fetches current provider state when ordering or event completeness is uncertain. Reconcile source-level references and fan out by workspace. Resolve case-insensitive project identifiers and sequence numbers, dropping unknown and ambiguous matches. Cross-project visibility follows the referenced item, active repository eligibility and any explicit unlink of the item's project. Under an item row lock, check active link, mapping and current Completed-group protection, then write the state and a durable effect key together. Use existing activity, notification and analytics paths with Git Sync origin and a provider URL. Use verified provider account identity, then confirmed member email, then the scoped workspace bot. For fork merges use the verified merge actor.
3. **Provider writes (FR-012–013).** Coalesce comment reconciliation within five seconds by canonical change request, elect a publishing link durably and recompute permission before publishing. On reference, state, consent or visibility changes reconcile the same comment, including an update to neutral content or deletion when no fields remain eligible. Retry failed cleanup and raise a scoped diagnostic if provider access prevents it. Web actions use current item-edit and repository-write permissions, explicit link selection where needed and durable reconciliation of provider results.
4. **Read surfaces, recovery and migration (FR-008, FR-014–015, FR-017, FR-019).** Share development and link policies between the web and public APIs. Project diagnostics are projected from link-scoped rows. Workspace admins can replay verified retained work through the same effect checks. First eligible settings visit starts migration under a per-workspace lock and exposes progress and retry. Preserve the legacy page as read-only through 1.16. Keep retirement gated by reconciliation of links and issue associations. Record connection and repository counts, PR reference ratio, weekly transition count, receipt-to-visible latency and edits per PR through existing analytics with aggregate dimensions and without raw provider content.

[Data model](data-model.md) · [Interface contracts](contracts/interfaces.md) · [Validation guide](quickstart.md)
