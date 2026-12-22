# Implementation Plan — History Import

**Branch** — `001-history-import` (Spec Kit feature branch identifier, detached Git checkout)  
**Date** — 2026-12-08  
**Specification** — [spec.md](spec.md)

## Summary

Add a gated Organization settings workflow for importing Slack, Mattermost and Microsoft Teams history into an existing realm. Reuse source conversion logic and implement a destination-aware preview, approval and batch writer. Track lifecycle, approved effects and checkpoints durably, and present historical messages in chronological order alongside existing history.

## Technical Context

| Area | Existing stack and design |
| --- | --- |
| Language | Python ≥3.10 and Django 5.2 per `pyproject.toml`, TypeScript and Handlebars for web settings |
| Dependencies | Existing source converters, Django ORM, Zulip queue workers and scheduled jobs, message rendering and search, and local/S3 upload backends |
| Storage | PostgreSQL for lifecycle, mappings, checkpoints and audit. Private staging for archives and file transfers. Existing upload storage for published assets. |
| Platform | Zulip Cloud and self-hosted Linux servers, desktop and mobile browsers |
| Testing | `tools/test-backend`, `tools/test-js-with-node`, lint, browser verification and representative workload trials |
| Performance | Majority of valid launch previews within two minutes. Median execution under four hours at one million messages. Two executing runs per server. |
| Constraints | Keep live activity available, preserve existing realm settings and access, and emit no historical delivery notifications. Maintain existing new-realm importer behavior. |

## Constitution Check

The constitution file contains the unfilled template. Apply the actual repository gates from `AGENTS.md` and linked migration, testing, API and UI guidance. The design uses Zulip’s Django services, queue and frontend conventions and scopes new persistence to the lifecycle, durable execution and ordered history reads. Schema design requires additive migrations and representative data-volume checks. Access and credential controls require focused test coverage. Public API changes require OpenAPI and both changelog entries. No project-specific constitution violation was identified after Phase 1.

## Project Structure

| Location | Planned responsibility |
| --- | --- |
| `zerver/data_import/` | Source adapters, streaming preview and reusable formatting |
| `zerver/models/`, `zerver/migrations/` | Realm import records, snapshots, execution state, indexes and permission-group migration |
| `zerver/actions/`, `zerver/lib/` | Authorization, access planning, lifecycle, durable batch writes, audit and asset integration |
| `zerver/views/`, `zproject/urls.py`, `zerver/openapi/zulip.yaml` | Realm-scoped settings endpoints and chronological history interface |
| `zerver/worker/`, `zerver/management/commands/` | Background preparation and execution, scheduled reconciliation using existing job conventions |
| `web/src/`, `web/templates/`, `web/styles/` | Organization permission and history settings, review view, chronological lists |
| `zerver/tests/`, `web/tests/` | Converter regression, authorization, integration and client ordering coverage |
| `zproject/`, `starlight_help/src/content/docs/` | Deployment gates and existing-organization instructions linked from the four source articles |

## Implementation design

1. Add gated realm permission and durable lifecycle. Authenticate every API action in the target realm. Enforce owner and eligible creator policy in the action layer. Use Notification Bot for preview, owner review and terminal execution summaries. Persist decisions, audit events and notification intents with transitions. Reconcile retries using stable event keys.
2. Build background preview adapters for all three sources, including exclusions and counts. Resolve trustworthy real emails case-insensitively against the realm, represent ambiguous or missing identities explicitly and create deactivated historical stubs where needed. Map roles per FR-008, preserving the higher destination role. Preserve existing profile and preferences and require last-owner safety. Keep ambiguous email matches out of automatic linking.
3. Compare channel names case-insensitively. Preserve existing channel settings and subscriptions. Block inconsistent access effects until omission or resolution. Include source and destination history audience and present membership in the approval snapshot. Apply exclusion to channel messages, assets and subscriptions. Reuse personal or group DM recipients by mapped participant set. Revalidate relevant access and identity effects before any write.
4. On eligibility, atomically claim capacity and validate the full archive. Convert and stage transferred assets, then write batches with transactional checkpoints. Preserve sender, original time, threads/topics, supported reactions and pin/star semantics, and destination emoji on collisions. Use normal attachment authorization and message ownership. Report exhausted transfers with the original link preserved in content. Keep history writes quiet and update derived data, search and client caches after commit.
5. Add chronological fetch, pagination and search for affected realms. Preserve stable existing message IDs, read pointers and externally visible ID-order semantics where required. Test historical inserts between loaded messages and across pages, including equal timestamps, DM narrows, search, unread navigation, refresh and live arrivals.
6. Instrument progress, phase duration, sanitized warnings, failure reason and weekly start/completion metrics. Report committed progress on partial failure. For Cloud configure pilot enrollment for 2027-02-01 and fleet enablement for 2027-03-16. For self-hosted 13.0 add default-off server opt-in and plan the 13.1 default flip separately. Document Rocket.Chat as eligible for the existing new-organization workflow only.

## Phase artifacts

- [Research decisions](research.md)
- [Data model](data-model.md)
- [Settings and API contract](contracts/history-import.md)
- [Validation quickstart](quickstart.md)

Phase 1 design verifies lifecycle concurrency, access preservation and compatibility by design. Runtime verification belongs to implementation.
