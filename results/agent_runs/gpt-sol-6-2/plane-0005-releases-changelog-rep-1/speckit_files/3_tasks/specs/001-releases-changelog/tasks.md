---
description: "Implementation tasks for Releases & Public Changelog"
---

# Tasks for Releases & Public Changelog

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [quickstart](quickstart.md).

**Format** — `[ID] [P?] [Story?] Description`. Paths are repository-relative. `[P]` identifies independent work within the dependency groups below. Field citations use the entity names and field phrases in `data-model.md`. Use repository copyright headers, existing package dependencies and local tooling. Write the planned tests before implementing their corresponding behavior.

## Phase 1 — Setup

- [ ] T001 Prepare the existing development and test stacks with `setup.sh`, `package.json` and `docker-compose-test.yml`. Establish the quickstart's disposable two-workspace fixtures, mail capture and webhook receiver using `apps/api/plane/tests/factories.py`.

## Phase 2 — Foundational prerequisites

- [ ] T002 Implement shared release storage and indexes in `apps/api/plane/db/models/release.py` and export models through `apps/api/plane/db/models/__init__.py`. Apply `data-model.md` definitions for `Release.workspace`, `Release.name`, `Release.version`, `Release.numeric sort components`, `Release.target date`, `Release.owner`, `Release.status`, `Release.stable slug`, `Release.content revision`, `Release.approval actor/time`, `Release.scheduled UTC instant`, `Release.IANA zone`, `Release.selected offset`, `Release.effective publication time`, `Release.actual publication time`, `Release.archived time`, `Release.current snapshot`, `Release editor.release/member association`, `Release section.release`, `Release section.stable ID`, `Release section.position`, `Release section.title`, `Release section.rich-text introduction`, `Release section.audience keys`, `Release item.release`, `Release item.issue`, `Release item.position`, `Release item.manual section reference` and `Release item.audience keys`, including relationship invariants.
- [ ] T003 Extend `apps/api/plane/db/models/release.py` with settings, audiences and immutable snapshot/asset records. Apply `data-model.md` definitions for `Changelog settings.workspace`, `Changelog settings.enabled`, `Changelog settings.title`, `Changelog settings.Plane logo asset`, `Changelog settings.accent`, `Changelog settings.product URL`, `Changelog settings.ordered section map`, `Changelog settings.approval required`, `Changelog settings.designated approvers`, `Changelog settings.workspace project`, `Changelog settings.public embed key`, `Changelog settings.confidential credential reference`, `Changelog settings.selected instance image sources`, `Changelog settings.visibility generation`, `Changelog audience.workspace`, `Changelog audience.key`, `Changelog audience.display name`, `Snapshot and asset.release revision`, `Snapshot and asset.sanitized content`, `Snapshot and asset.copied asset references`, `Snapshot and asset.publication metadata`, `Snapshot and asset.targeting` and `Snapshot and asset.delivery entry IDs`.
- [ ] T004 [P] Add nullable existing-issue storage in `apps/api/plane/db/models/issue.py` using the `data-model.md` definitions of `Issue release note.sanitized editor content` and `Issue release note.searchable plain text`. Preserve empty notes on existing issues.
- [ ] T005 Add append-only audit and safe image outcome storage in `apps/api/plane/db/models/release.py` and shared actor-aware recording in `apps/api/plane/utils/release_activity.py` using `data-model.md` definitions of `Activity and image outcome.release`, `Activity and image outcome.actor or system actor`, `Activity and image outcome.timestamp`, `Activity and image outcome.action`, `Activity and image outcome.bounded structured metadata` and `Activity and image outcome.safe image status/source references`.
- [ ] T006 Generate the shared Django migration under `apps/api/plane/db/migrations/` with `uv run python manage.py makemigrations db -n releases_foundation` and retain the generated `apps/api/migrations_lockfile.txt`.
- [ ] T007 [P] Implement server-side rollout, workspace access policy and separate reader enablement in `apps/api/plane/utils/release_permissions.py` and `apps/api/plane/utils/instance_config_variables/core.py`. Handle Cloud beta entitlement and GA dates, self-managed 1.15 defaults and God mode override, and current roles for session and CI actors.
- [ ] T008 [P] Add unit coverage for role and rollout rules with a controlled clock in `apps/api/plane/tests/unit/utils/test_release_permissions.py`.

## Phase 3 — US1 Assemble a cross-project release (P1, MVP)

**Independent test** — As a Member of two of five contributing projects, search those two projects, paste 46 valid references across all five alongside duplicates and invalid or foreign references, and open the draft as an invited editor outside a contributing project. Verify the editor can change an included note with correct issue history and that normal project access stays scoped.

- [ ] T009 [P] [US1] Add session authoring and release-row note contract cases in `apps/api/plane/tests/contract/app/test_release_assembly.py`, covering list/filter/sort, ownership, editors, membership-scoped picker, mixed paste, oversized batches, item removal, narrow row access and note audit.
- [ ] T010 [P] [US1] Add actor-scoped creation and addition contract cases for eligible, Guest and foreign-workspace CI actors in `apps/api/plane/tests/contract/api/test_release_ci.py`.
- [ ] T011 [P] [US1] Add unit cases for numeric version parsing, stable ordering, paste deduplication and fallback generation in `apps/api/plane/tests/unit/utils/test_release_assembly.py`.
- [ ] T012 [US1] Implement workspace-scoped shared assembly in `apps/api/plane/utils/release_assembly.py`. Support project-membership search via `apps/api/plane/utils/issue_search.py`, workspace-wide pasted links and identifiers, per-input outcomes, duplicate-safe additions, metadata filters/order, ownership transfer and audit of item changes.
- [ ] T013 [US1] Implement note validation, search text and bounded deterministic fallback in `apps/api/plane/utils/release_notes.py`. Enforce `data-model.md` definitions of `Issue release note.sanitized editor content`, `Issue release note.searchable plain text` and `Issue release note.empty content`. Extend `apps/api/plane/app/serializers/issue.py` and `apps/api/plane/app/urls/issue.py` for ordinary item editing and search. Record the real actor in issue history and release activity, and invalidate affected preparation revisions on note edits.
- [ ] T014 [US1] Implement authoring views and dedicated row serializers in `apps/api/plane/app/views/release.py` and `apps/api/plane/app/serializers/release.py`. Register list, detail, picker, item, note, editor and transfer routes in `apps/api/plane/app/urls/release.py` and `apps/api/plane/app/urls/__init__.py`, with field permissions and optimistic revisions.
- [ ] T015 [P] [US1] Wire the CI create/add contract to shared assembly via `apps/api/plane/api/views/release.py`, `apps/api/plane/api/urls/release.py` and `apps/api/plane/api/urls/__init__.py`.
- [ ] T016 [P] [US1] Define authoring types and service methods in `packages/types/src/release.ts` and `packages/services/src/release.service.ts`, and expose them through each package's public exports.
- [ ] T017 [US1] Add the gated list and workspace navigation in `apps/web/app/releases/list.tsx`, `apps/web/app/routes.ts` and `apps/web/components/workspace/sidebar/sidebar-menu-items.tsx`. Show filters, stable ordering and parsed version badges.
- [ ] T018 [US1] Build release detail and the MobX assembly flow in `apps/web/app/releases/detail.tsx` and `apps/web/store/release.store.ts`. Support editor invitations, owner transfer, item search, paste outcomes, removal and inline note editing with visibly marked fallbacks.

## Phase 4 — US2 Write and preview notes (P1)

**Independent test** — Seed a draft with labeled items, authored and fallback notes, and working and failing images. Reorder sections and items, preview in Space and the widget as a Member, and repeat with Guest and anonymous sessions on warm caches. With a seeded approved or scheduled release, verify edits update preview, retain approval and generate activity.

- [ ] T019 [P] [US2] Test settings and editor contracts, optimistic revisions, audience changes and placement precedence in `apps/api/plane/tests/contract/app/test_changelog_authoring.py`.
- [ ] T020 [P] [US2] Test image validation, bounded copies, authorized destinations across redirects and safe diagnostics in `apps/api/plane/tests/unit/bg_tasks/test_release_images.py`.
- [ ] T021 [P] [US2] Test preview membership, eligible states, protected assets, cache headers and absence of reader side effects in `apps/api/plane/tests/contract/app/test_release_preview.py`.
- [ ] T022 [US2] Implement scoped settings and audiences in `apps/api/plane/app/views/changelog_settings.py` and register the contract in `apps/api/plane/app/urls/release.py`. Validate eligible approvers and Intake projects, retain targeting when audiences are removed and allow workspace admins to select only instance-authorized image sources. Add instance controls in `apps/admin/app/routes.ts` and `apps/admin/app/changelog-controls.tsx`.
- [ ] T023 [US2] Implement editorial updates in `apps/api/plane/utils/release_editorial.py` and `apps/api/plane/app/views/release.py`. Apply the ordered default label map, Other fallback, explicit placement precedence, ordering, rich-text introductions and targeting at each level. Preserve approval on note edits and mark preparation stale.
- [ ] T024 [P] [US2] Implement validated Plane image copies in `apps/api/plane/utils/release_images.py` and integrate with `apps/api/plane/utils/url_security.py`. Enforce destination authorization, validated bytes, configured size, time and redirect budgets, and replace failed images with placeholders and editor-only diagnostics.
- [ ] T025 [US2] Build shared sanitized rendering and audience projection in `apps/api/plane/utils/changelog_projection.py`. Apply targeting cumulatively, suppress empty sections and releases, and authorize assets using `data-model.md` definitions for `Snapshot and asset.copied asset references` and `Snapshot and asset.targeting`.
- [ ] T026 [US2] Expose private session preview and preview assets in `apps/api/plane/space/views/changelog_preview.py` and `apps/api/plane/space/urls/__init__.py`. Register Space list, detail and widget preview routes in `apps/space/app/routes.ts` and render the live preview with a ribbon in `apps/space/components/changelog/preview.tsx`. Apply private no-store and skip reader mutations and telemetry side effects.
- [ ] T027 [P] [US2] Add shared rich-text note editing, uploads, clipboard images and image-link controls in `apps/web/components/releases/note-editor.tsx`, and mount the field below descriptions in `apps/web/components/issues/issue-detail/main-content.tsx` and `apps/web/components/issues/peek-overview/root.tsx`.
- [ ] T028 [US2] Add section ordering, introduction editing, item placement and targeting in `apps/web/components/releases/editorial-panel.tsx`, connect Space/widget preview and image diagnostics from `apps/web/app/releases/detail.tsx`, and mount workspace changelog settings in `apps/web/app/releases/changelog-settings.tsx` and `apps/web/app/routes.ts`.

## Phase 5 — US3 Review and publish on time (P1)

**Independent test** — Submit, return, approve and schedule a non-patch release across a time-zone boundary, then edit a note and verify publication uses the current revision at the scheduled minute. Publish a separate draft patch concurrently. Inspect snapshots and delivery identities with controlled consumers, including a worker-outage retry and failed correction.

- [ ] T029 [P] [US3] Add workflow action contract cases for approver roles, owner exclusion, comments, patch bypass, scheduling and DST, unscheduling, eligibility changes, corrections and archive in `apps/api/plane/tests/contract/app/test_release_workflow.py`.
- [ ] T030 [P] [US3] Add transaction-aware worker cases for early reads, edited/stale preparation, concurrent retries, failed snapshots, due recovery and deduplicated webhook fan-out in `apps/api/plane/tests/unit/bg_tasks/test_release_publication.py`.
- [ ] T031 [US3] Implement transitions and UTC scheduling in `apps/api/plane/utils/release_workflow.py`. Apply `data-model.md` definitions for `Release.status`, `Release.approval actor/time`, `Release.scheduled UTC instant`, `Release.IANA zone` and `Release.selected offset`. Recheck policy at mutation and publication, including demotion with a recorded reason on an ineligible schedule. Connect version and settings updates in `apps/api/plane/app/views/release.py` and `apps/api/plane/app/views/changelog_settings.py`.
- [ ] T032 [US3] Add durable publication and destination delivery records in `apps/api/plane/db/models/release_delivery.py` and export them in `apps/api/plane/db/models/__init__.py`. Apply `data-model.md` definitions for `Publication outbox.release/event kind`, `Publication outbox.release/subscriber`, `Publication outbox.release/destination`, `Publication outbox.state`, `Publication outbox.attempt metadata`, `Publication outbox.lease` and `Publication outbox.publication snapshot reference`. Generate the migration with `makemigrations db -n release_delivery` and include the generated `apps/api/migrations_lockfile.txt`.
- [ ] T033 [US3] Prestage and refresh images by source revision, then implement publication, correction and archive in `apps/api/plane/utils/release_publication.py`. Lock and revalidate current eligibility and revision, commit snapshot, audit, generation and initial outbox atomically, and advance the current snapshot only on success. Allocate stable slugs and preserve original slug, entry IDs and publication time on corrections seeded from the current snapshot.
- [ ] T034 [US3] Register image preparation, indexed due scans and outbox recovery in `apps/api/plane/bgtasks/release_task.py` and `apps/api/plane/celery.py`. Use the configurable minute-based default, recover missed schedules and dispatch `release.published` through the existing webhook mechanism with stable IDs and per-destination tracking.
- [ ] T035 [US3] Expose submit, approve, return, schedule, unschedule, publish, correct and archive actions and attempt status in `apps/api/plane/app/views/release_workflow.py` and `apps/api/plane/app/urls/release.py`. Return existing outcomes on duplicate publication and keep archived name/version edits available to authorized editors.
- [ ] T036 [US3] Add review, local time/zone/offset scheduling, publication status, correction, archive and editor-only publish logs in `apps/web/components/releases/workflow-panel.tsx` and connect the action contract via `apps/web/app/releases/detail.tsx` and `packages/services/src/release.service.ts`.

## Phase 6 — US4 Read and subscribe (P2)

**Independent test** — Use a published fixture containing public and targeted content and one confirmed subscriber. Verify public-only page, feed and email, one delivery under retry, stable link and GUID after correction, 404 after archive, and cessation of delivery after one-click unsubscribe or changelog disablement.

- [ ] T037 [P] [US4] Add page, detail, RSS, preview-isolation and generation-refresh cases in `apps/api/plane/tests/contract/app/test_changelog_public.py`.
- [ ] T038 [P] [US4] Add subscription contract and delivery tests for generic acceptance, confirmation expiry, resubscription, one-click unsubscribe, consent rechecks, ambiguous handoff and duplicate publication in `apps/api/plane/tests/contract/app/test_changelog_subscription.py` and `apps/api/plane/tests/unit/bg_tasks/test_changelog_mail.py`.
- [ ] T039 [US4] Implement subscriber storage in `apps/api/plane/db/models/changelog_subscriber.py` and export it through `apps/api/plane/db/models/__init__.py`. Apply `data-model.md` definitions of `Subscriber.workspace/normalized email`, `Subscriber.state`, `Subscriber.timestamps` and `Subscriber.confirmation/unsubscribe tokens`. Generate `makemigrations db -n changelog_subscriber` and retain `apps/api/migrations_lockfile.txt`.
- [ ] T040 [US4] Implement shared reader generation and cache policy in `apps/api/plane/utils/changelog_cache.py` and public list/detail/feed and asset authorization in `apps/api/plane/space/views/changelog.py` and `apps/api/plane/space/urls/__init__.py`. Check current enablement and generation before reuse, isolate credential-bearing responses, apply visibility before feed limits, and use stable GUIDs and effective publication times.
- [ ] T041 [US4] Register explicit workspace changelog and RSS routes ahead of generic project routing in `apps/space/app/routes.ts`. Render branding, public listing, detail, images and subscription states in `apps/space/app/changelog/list.tsx`, `apps/space/app/changelog/detail.tsx` and `apps/space/app/changelog/feed.ts`, preserving cache policy and refreshing current visibility on navigation and focus.
- [ ] T042 [US4] Implement subscription POST, confirmation and idempotent unsubscribe in `apps/api/plane/space/views/changelog_subscription.py` and `apps/api/plane/space/urls/__init__.py`. Keep tokens opaque and hashed and preserve fresh opt-in on resubscription.
- [ ] T043 [US4] Seed eligible subscriber deliveries at publication in `apps/api/plane/utils/release_publication.py` and consume them in `apps/api/plane/bgtasks/changelog_mail_task.py`. Render public content only, include one-click unsubscribe headers, recheck consent and enablement at handoff, use provider idempotency where available and persist ambiguous delivery for reconciliation.

## Phase 7 — US5 Reach the right users in the widget (P2)

**Independent test** — Embed published fixtures and alternate anonymous, matching, nonmatching, expired and wrong-workspace reader proofs on warm caches. Verify eligible limits, independent unread state, one reaction per visible entry, verified Intake feedback and immediate rejection after key rotation.

- [ ] T044 [P] [US5] Add widget contract cases for visibility before limits, stale keys, preview, cache isolation, assets, reaction upserts, read mutations and Intake eligibility in `apps/api/plane/tests/contract/app/test_changelog_widget.py`.
- [ ] T045 [P] [US5] Unit-test fixed-algorithm token verification, audience claims, expiry, workspace binding and anonymous fallback in `apps/api/plane/tests/unit/utils/test_changelog_identity.py`.
- [ ] T046 [US5] Model widget readers, read records, reactions and feedback in `apps/api/plane/db/models/changelog_widget.py` and export through `apps/api/plane/db/models/__init__.py`. Apply `data-model.md` definitions of `Widget state.reader`, `Widget state.reader/entry read records`, `Widget state.reaction` and `Widget state.feedback`. Generate `makemigrations db -n changelog_widget` and retain `apps/api/migrations_lockfile.txt`.
- [ ] T047 [US5] Generate and rotate public embed keys with immediate revocation in `apps/api/plane/app/views/changelog_settings.py`. Add the admin-only private signing credential action and verify the contract's HS256 claims in `apps/api/plane/utils/changelog_identity.py`. Invalidate on disablement and keep credential-bearing anonymous fallbacks private.
- [ ] T048 [US5] Implement widget list, asset checks, unread/read and reaction operations in `apps/api/plane/space/views/changelog_widget.py` and `apps/api/plane/space/urls/__init__.py`. Enforce current key and snapshot visibility before limits and mutations, use workspace-bound anonymous identity, expose public-entry reaction totals through `apps/api/plane/space/views/changelog.py`, and separate anonymous cache data from state.
- [ ] T049 [US5] Implement verified visible-entry feedback using Intake in `apps/api/plane/utils/changelog_feedback.py` and `apps/api/plane/space/views/changelog_widget.py`, with the contract title, release link and verified requester details. Hide feedback when the configured project is ineligible.
- [ ] T050 [US5] Register the iframe route in `apps/space/app/routes.ts` and implement the origin-checked host handshake, in-memory proof, badge, unread, reactions, feedback and revalidation of open panels in `apps/space/components/changelog/widget.tsx` and `apps/space/public/changelog-widget.js`. Use system theme and integrate signed-in Preview mode.
- [ ] T051 [US5] Add copyable embed, key rotation and signing configuration to `apps/web/app/releases/changelog-settings.tsx`, with backend-only Node and Python signing examples in `apps/space/README.md`.

## Phase 8 — Polish and cross-cutting validation

- [ ] T052 [P] Add FR-033 metrics and opaque email-open tracking in `apps/api/plane/utils/changelog_metrics.py` and `apps/api/plane/space/views/changelog_tracking.py`. Wire adoption, publication frequency, paste, note coverage, draft duration, reader and delivery events, reactions, feedback, latency and cache outcomes at their source. Exclude note bodies, source URLs, tokens and reader PII.
- [ ] T053 [P] Localize feature UI through `packages/i18n/src/locales/en/workspace.json`, `packages/i18n/src/locales/en/workspace-settings.json` and the corresponding locale namespaces. Follow repository translation guidance and run the i18n sync check.
- [ ] T054 Validate FR-001–034 and SC-001–007 against `specs/001-releases-changelog/quickstart.md`. Run targeted Docker pytest, migration checks and `pnpm check`, then verify the end-to-end scenarios. Record edge p95 and cache-hit measurements and representative-user study results when those environments are available.

## Dependencies and parallel execution

```text
Setup → Foundation → US1 assembly → US2 notes and preview → US3 publication
US3 publication → US4 public delivery → US5 widget → Polish
```

The US4 increment consumes US3's snapshot, generation and publication outbox. US5 uses the US4 public projection and cache policy. US2 can test editing approved and scheduled fixtures before US3 exposes the transition UI. US3 can test embargo and publication against controlled snapshot projections and outbox consumers before hosted readers and mail are available.

| Phase | Parallel example |
| --- | --- |
| Foundation | T004 issue fields can run alongside T002–T003 release models. T007 rollout policy and T008 clocked tests can be prepared independently. Generate the migration after the shared models are ready. |
| US1 | T009 session, T010 CI and T011 unit tests are separate files. After T012, T015 CI wiring can run alongside T016 client contracts. |
| US2 | T019 settings, T020 images and T021 preview tests can run together. T024 image copies and T027 ordinary issue note UI can proceed after their tests, independently of the editorial panel. |
| US3 | T029 workflow contract and T030 worker tests can run together before workflow implementation. Complete T031–T034 before exposing actions and connecting the UI. |
| US4 | T037 reader tests and T038 subscriber tests can run together before the public delivery implementation. |
| US5 | T044 widget contract and T045 identity tests can run together before implementation. |
| Polish | T052 telemetry and T053 locale updates can run concurrently after feature integration. Run T054 after both. |

## Implementation strategy

Complete setup, foundation and US1 for the assembly MVP. Validate workspace and project boundaries, first-attempt paste and the invited editor's note workflow before starting US2. Deliver US2 and US3 as successive authoring and publication increments, followed by US4 hosted delivery and US5 embeds. Re-run the earlier checkpoints as shared behavior expands, then validate the full rollout and measurable outcomes.
