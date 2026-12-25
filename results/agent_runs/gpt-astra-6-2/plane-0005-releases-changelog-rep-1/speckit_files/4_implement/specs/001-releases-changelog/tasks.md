---
description: "Implementation tasks for Releases & Public Changelog"
---

# Tasks: Releases & Public Changelog

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [workspace contract](contracts/workspace.md), [delivery contract](contracts/delivery.md) and [acceptance run](quickstart.md).

Paths are relative to the repository root. Within each story, write the listed tests first and confirm they fail for the missing behavior. Use Django pytest with PostgreSQL, private MinIO storage for media tests, and Vitest for editor helpers. Apply the repository copyright header to new Python and TypeScript files. Field citations use the logical records and descriptive field names in the data model.

## Phase 1 — Setup

- [X] T001 Prepare the existing development and test stacks using `setup.sh`, `docker-compose-test.yml` and `specs/001-releases-changelog/quickstart.md`. Verify the pinned uv environment, frozen pnpm install, test inbox and webhook receiver.
- [X] T002 Add reusable Corvid fixtures for five projects, 46 work items, scoped memberships and distinct owner/editor/approver/admin/guest actors in `apps/api/plane/tests/factories.py`.

## Phase 2 — Foundational prerequisites

- [X] T003 Implement the instance availability, image-size, authorized image destinations and recovery interval configuration in `apps/api/plane/license/urls.py` and its instance settings adapter. Expose the instance Features switch through `apps/admin/app/routes.ts` and its Features screen.
- [X] T004 Implement shared workspace settings persistence in `apps/api/plane/db/models/release.py` and export through `apps/api/plane/db/models/__init__.py`. Apply [data-model.md](data-model.md) fields `Settings.workspace`, `Settings.enablement`, `Settings.title`, `Settings.managed logo`, `Settings.accent`, `Settings.safe product URL`, `Settings.approval`, `Settings.ordered label map`, `Settings.feedback project`, `Settings.approved image sources`, `Settings.active widget key digest/generation`, `Settings.assertion secret`, `Settings.visibility revision`. Bump visibility revision atomically with settings changes.
- [X] T005 Generate and review the foundational db migration with the repository makemigrations command and generated `apps/api/migrations_lockfile.txt`. Repeat this generation step with each story's schema changes before running its database tests.
- [X] T006 Create reusable instance, workspace, public-enablement and active role gates in `apps/api/plane/releases/access.py`, including disabled/cross-workspace 404 and capability checks. Exercise gate behavior in `apps/api/plane/tests/unit/test_release_access.py`.

## Phase 3 — US1 · Assemble and edit a cross-project release (P1, MVP)

**Independent test** — Time Sam assembling 46 items from five projects with two project memberships. Search stays within two projects and paste reports the typo within five minutes. Priya accepts her invitation, edits an attached note outside her projects and the engineer sees the change and history in detail and peek.

### Tests

- [X] T007 [P] [US1] Cover session and v1 list/create/bulk-add, role and action matrix, filter/order, duplicate and foreign inputs, 501-input atomic rejection, transfer, stale revisions and limited row disclosure in `apps/api/plane/tests/contract/test_release_assembly.py`.
- [X] T008 [P] [US1] Cover note sanitization, Unicode boundaries, fallback, dual activity, attach/remove across releases, label precedence and transactional reorder in `apps/api/plane/tests/unit/test_release_assembly.py`.
- [X] T009 [P] [US1] Exercise client rich-text visible length, paragraph fallback and empty content in `packages/editor/src/helpers/__tests__/release-note.test.ts`.

### Implementation

- [X] T010 [US1] Model draft records, indexes, uniqueness and concurrent slug reservation in `apps/api/plane/db/models/release.py`. Implement the following fields per [data-model.md](data-model.md): `Release.workspace`, `Release.name`, `Release.version`, `Release.parsed major`, `Release.parsed minor`, `Release.parsed patch`, `Release.target date`, `Release.owner`, `Release.status`, `Release.created time`, `ReleaseSlug.workspace`, `ReleaseSlug.normalized slug`, `ReleaseSlug.release`, `ReleaseSlug.current flag`, `ReleaseEditor.release`, `ReleaseEditor.user`, `ReleaseEditor.pending timestamp`, `ReleaseEditor.accepted timestamp`, `Section.release`, `Section.workspace`, `Section.label`, `Section.introduction`, `Section.position`, `ReleaseItem.workspace`, `ReleaseItem.release`, `ReleaseItem.issue`, `ReleaseItem.section`, `ReleaseItem.position`, `ReleaseItem.UUID`, `activity.release`, `activity.actor`, `activity.timestamp`, `activity.event type`, `activity.field changes`, `activity.item identifiers`, `activity.originating actor`, `activity.automatic/manual flag`.
- [X] T011 [US1] Add the backwards-compatible work-item note in `apps/api/plane/db/models/issue.py`; implement sanitization, visible-text counting and deterministic draft generation in `apps/api/plane/releases/notes.py` per [data-model.md](data-model.md) fields `Issue.release note`.
- [X] T012 [US1] Implement create/list/edit, invitation acceptance, locked transfer, parsed badges/order, filters, collision and stale-edit handling in `apps/api/plane/releases/assembly.py` per contracts/workspace.md. Reserve feed and historical slugs, using a UUID fallback for an empty normalized version.
- [X] T013 [US1] Implement member-scoped search, workspace-scoped bulk paste with indexed diagnostics, removal, ordered label mapping, section introductions and atomic moves in `apps/api/plane/releases/placements.py`. Validate all nested IDs and avoid per-input queries.
- [X] T014 [US1] Wire normal project-granted note reads/writes via `apps/api/plane/app/serializers/issue.py` and release-scoped attached-note commands via `apps/api/plane/releases/notes.py`. Commit IssueActivity and affected editable-release history with source writes; audit release mutations with actor, time and item identifiers.
- [X] T015 [US1] Register session resources in `apps/api/plane/app/urls/release.py` and acting-user create/bulk-add in `apps/api/plane/api/urls/release.py` under their respective URL registries. Implement the assembly, activity and Admin label-map endpoints from contracts/workspace.md with CSRF or existing token authentication and throttling as applicable.
- [X] T016 [US1] Add typed assembly DTOs, service and MobX state in `packages/types/src/release.ts`, `packages/services/src/release.service.ts` and `apps/web/store/release.store.ts`; connect package exports and root store.
- [X] T017 [US1] Render the shared rich-note editor below the description in work-item detail and `apps/web/components/issues/peek-overview/issue-detail.tsx`, using `packages/editor/src/helpers/release-note.ts` for matching visible-length behavior.
- [X] T018 [US1] Register gated Releases navigation and routes in `apps/web/app/routes.ts` and the workspace sidebar. Build list filters, create/edit, editor invites/acceptance/transfer, search/paste diagnostics, row fields, labeled fallback, source editing, section ordering and history in `apps/web/components/releases/editor.tsx`. Add Admin section-map controls using the settings endpoint.

## Phase 4 — US2 · Review and deliver an embargoed announcement (P1)

**Independent test** — Return, resubmit and separately approve a minor release. Schedule 09:00 Oslo and edit at 08:55. Race ETA and sweep against a controlled clock and verify the revised edition and dispatch records appear once during the due minute. Publish a draft patch immediately and verify attribution.

### Tests

- [X] T019 [P] [US2] Exercise review grants, return comment, DST gaps/overlaps, policy/version changes, stale jobs, manual/automatic actor, racing edits and exactly-once publication on PostgreSQL in `apps/api/plane/tests/contract/test_release_publication.py`.
- [X] T020 [P] [US2] Test uploaded, pasted, provider and private wiki images against MinIO and controlled upstream responses, including redirect policy, time/size limits, validation, omission and private diagnostics in `apps/api/plane/tests/unit/test_release_images.py`.

### Implementation

- [X] T021 [US2] Extend `apps/api/plane/db/models/release.py` with lifecycle, review, copied media, edition, recipient reservation and durable outbox records. Implement [data-model.md](data-model.md) fields `Release.schedule UTC instant`, `Release.IANA zone`, `Release.scheduling actor`, `Release.scheduling revision`, `Release.approval reference`, `Release.published time`, `approver.workspace`, `approver.user`, `Review.release`, `Review.submitter`, `Review.reviewer`, `Review.decision`, `Review.return comment`, `Image.private staging object`, `Image.owning source revision`, `Image.entry/introduction`, `copy result.validated MIME/bytes`, `copy result.status`, `copy result.reason code`, `copy result.timestamps`, `copy result.private sanitized diagnostic`, `Edition.release`, `Edition.edition number`, `Edition.UUID`, `Edition.publication UTC`, `Edition.source IDs`, `Edition.target keys`, `edition section.ordered sanitized introduction`, `edition section.target keys`, `edition section.image references`, `edition entry.stable entry ID`, `edition entry.source IDs`, `edition entry.ordered sanitized content`, `edition entry.target keys`, `edition entry.image references`, `edition entry.note origin`, `Subscriber.workspace`, `Subscriber.normalized email`, `Subscriber.status`, `Subscriber.hashed single-purpose tokens`, `Subscriber.expiry`, `Subscriber.consent timestamps`, `delivery.edition`, `delivery.subscription`, `delivery.deterministic message ID`, `delivery.frozen public payload`, `delivery.transport state`, `delivery.attempt times`, `Outbox.edition`, `Outbox.event type`, `Outbox.destination`, `Outbox.payload/ref`, `Outbox.processing state`, `Outbox.retry/lease metadata`, `Outbox.stable event ID`. Use these subscriber/delivery records for US5. Generate the migration and lockfile as in Phase 2.
- [X] T022 [US2] Implement private asynchronous staging in `apps/api/plane/bgtasks/release_images.py` using `apps/api/plane/utils/url_security.py`. Apply contracts/delivery.md provider handling, operator/workspace destination intersection, pinning at each redirect, credential stripping, bounded time/bytes/dimensions, signature and decode checks. Retain validated immutable copies and rewrite or omit all image refs before publish.
- [X] T023 [US2] Implement submit/decide, schedule/unschedule and policy/version reevaluation in `apps/api/plane/releases/lifecycle.py` using the data-model lifecycle table. Validate actor and local time/zone/offset, preserve approval on note edits and expire obsolete job revisions.
- [X] T024 [US2] Build one locked, retry-safe publication command in `apps/api/plane/releases/publication.py`. Recheck live eligibility, actor and due time, lock sources in deterministic order and capture current ordered sanitized content, targets, note origins and staged media without network I/O. Atomically commit edition, revision, attributed history, stable webhook event and confirmed-recipient reservations with frozen public-only payload, omitting empty containers.
- [X] T025 [US2] Register post-commit ETA and indexed recovery sweep in `apps/api/plane/celery.py` and `apps/api/plane/bgtasks/release_publication.py`. Drain durable per-destination work with leases and recovery, integrate release.published with existing webhook selection/signing/retries and hand mail reservations to the US5 transport when available.
- [X] T026 [US2] Expose review, publish, schedule, image staging/results and approval/approver/source settings through `apps/api/plane/app/urls/release.py`. Wire permitted actions, image insertion and diagnostics, review comment, zoned scheduling and attributed timeline into `apps/web/components/releases/editor.tsx` and Admin settings into `apps/web/components/releases/settings.tsx`. Extend typed client/store for these operations.

## Phase 5 — US3 · Preview and maintain the public changelog (P1)

**Independent test** — Alternate editor and anonymous requests to list, detail, staging widget and media before launch. After publication, correct the version and follow the old link. Archive with warm caches and verify both links and assets return 404 and discovery excludes the release.

### Tests

- [X] T027 [P] [US3] Cover session preview isolation, image authorization, correction/alias collisions, archive and stale caches at every public endpoint in `apps/api/plane/tests/contract/test_changelog_visibility.py`.
- [X] T028 [P] [US3] Test empty-container removal, stable GUID/date, ordering and latest 50 full public RSS entries in `apps/api/plane/tests/unit/test_changelog_projection.py`.

### Implementation

- [X] T029 [US3] Implement shared edition projection, scoped media and explicit live preview selectors in `apps/api/plane/releases/projection.py`. Apply all gates, hierarchical target matching, pruning then counts/limits; reauthorize each preview/media request, including introductions and logos. Keep preview side-effect free.
- [X] T030 [US3] Implement correction and archive commands in `apps/api/plane/releases/lifecycle.py` and expose via `apps/api/plane/app/urls/release.py` and `apps/web/components/releases/editor.tsx`. Lock aliases and advance visibility revision atomically, preserve edition and delivery identities, close every archived alias and asset.
- [X] T031 [US3] Register branded list/detail/feed, scoped media and preview resources under `apps/api/plane/space/urls/changelog.py`. Serve generic hidden 404s, eligible aliases and RSS 2.0 per delivery contract. Use private/no-store responses for SSR, preview and authorized media. Add Admin enablement and branding validation/UI in `apps/web/components/releases/settings.tsx` and its settings adapter.
- [X] T032 [US3] Implement canonical Space list/detail/feed routes in `apps/space/app/routes.ts` and branded rendering in `apps/space/components/changelog/release.tsx`. Include eligible reaction totals, optional product link, copied images and Preview ribbon. Add staging-widget preview using an authenticated Space-origin panel in `apps/space/components/changelog/widget-preview.tsx` including top-level sign-in when needed.
- [X] T033 [US3] Route narrow canonical changelog paths before the Web fallback in `apps/proxy/Caddyfile.ce` and `apps/proxy/Caddyfile.aio.ce`. Verify feed precedence, Space base path, alias redirects and cache headers on both deployments.

## Phase 6 — US4 · Receive relevant in-app announcements (P2)

**Independent test** — Alternate Enterprise, another identified reader and an anonymous browser on one embed. Verify eligible entries, images, counts and read state, change a reaction, retry identified feedback and rotate the key on a warm cache.

### Tests

- [X] T034 [P] [US4] Cover key rotation on every endpoint, assertion claim validation, audience intersections, private preview and alternating readers in `apps/api/plane/tests/contract/test_changelog_widget.py`.
- [X] T035 [P] [US4] Test read-on-open, reaction replacement and retry-safe pending Intake creation with exact requester and link in `apps/api/plane/tests/unit/test_widget_engagement.py`.

### Implementation

- [X] T036 [US4] Model audience definitions/target joins, reader state, reactions and feedback receipts in `apps/api/plane/db/models/release.py` per [data-model.md](data-model.md) fields `Audience.workspace`, `Audience.key`, `Audience.display name`, `Release.target keys`, `Section.target keys`, `ReleaseItem.target keys`, `Widget reader.workspace`, `Widget reader.customer subject`, `Widget reader.verified name`, `Widget reader.verified email`, `Widget reader.audiences`, `engagement.reader`, `engagement.edition entry`, `engagement.emoji`, `engagement.browser ID`, `Feedback receipt.entry`, `Feedback receipt.requester`, `Feedback receipt.idempotency key`, `Feedback receipt.created Intake issue`. Preserve frozen keys, enforce workspace isolation and generate the migration and lockfile.
- [X] T037 [US4] Implement admin audience CRUD, feedback destination validation, widget key creation/rotation and separate private issuer credential in `apps/api/plane/app/urls/release.py` and settings adapter. Add scoped release/section/item targeting to placement and release updates and freeze keys through US2 publication.
- [X] T038 [US4] Implement workspace-bound assertion verification and current-key checks in `apps/api/plane/releases/widget.py` per contracts/delivery.md; invalid identity falls back to public data. Behind these gates cache only sanitized projections by workspace/revision/surface/canonical audience set and overlay personal state and live counts after lookup.
- [X] T039 [US4] Expose widget entries, reads, reactions and feedback in `apps/api/plane/space/urls/changelog.py`. Recheck eligibility on mutations, upsert displayed reads/reactions and atomically create pending IntakeIssue, triage Issue, IssueLink and retry receipt with contracted title and requester.
- [X] T040 [US4] Ship base-path-aware bootstrap and identify API in `apps/space/public/widget.js` and panel in `apps/space/components/changelog/widget.tsx`; include badge, unread count, latest 20 eligible entries, read-on-open, local anonymous identity/state, reactions, feedback, host color scheme and authenticated preview mode.
- [X] T041 [US4] Expose targeting in `apps/web/components/releases/editor.tsx` and audience/Intake/key settings, copyable snippet and Node/Python backend issuer examples in `apps/web/components/releases/settings.tsx`. Keep secrets out of snippets and assertions out of URLs, analytics and shared responses.

## Phase 7 — US5 · Follow releases by email (P2)

**Independent test** — Publish with pending, confirmed and unsubscribed addresses, then retry. Verify one public-only message to the confirmed subscriber. Unsubscribe in one click and confirm subsequent publication sends none.

### Tests

- [X] T042 [P] [US5] Test generic subscription response, token purpose, expiry, consumption, re-subscription and repeat unsubscribe in `apps/api/plane/tests/contract/test_changelog_subscription.py`.
- [X] T043 [P] [US5] Test public-only frozen payload, targeted-only suppression, consent at dispatch, due-minute enqueue and recovery after ambiguous transport acceptance in `apps/api/plane/tests/unit/test_release_email.py`.

### Implementation

- [X] T044 [US5] Implement normalized workspace subscriptions, confirmation mail and hashed purpose-bound 48-hour confirmation, fresh resubscription and idempotent unsubscribe in `apps/api/plane/releases/subscriptions.py`. Register delivery-contract endpoints in `apps/api/plane/space/urls/changelog.py`.
- [X] T045 [US5] Dispatch US2 reservations from `apps/api/plane/bgtasks/release_mail.py` via existing mail transport. Recheck consent and enablement, use frozen public payload, deterministic Message-ID, one-click POST link/header and per-delivery open measurement. Reconcile uncertain acceptance before retry; corrections/archive never enqueue repeat mail.
- [X] T046 [US5] Add subscribe, confirmation and unsubscribe UI to the branded Space surface in `apps/space/components/changelog/subscription.tsx` and `apps/space/app/routes.ts`. Exercise confirmation, expired links and repeat unsubscribe against the test inbox.

## Phase 8 — Polish and cross-cutting verification

- [X] T047 Implement publication/adoption, active-workspace denominator, paste, note origin, draft duration, engagement and edge/cache instrumentation from FR-024 in `apps/api/plane/releases/metrics.py` and the corresponding delivery handlers. Use bounded labels and exclude reader data, content and credentials.
- [X] T048 Localize UI strings across implementation phases using the repository translation workflow, starting with `packages/i18n/src/locales/en/workspace.json` and synchronizing all locales. Run the i18n sync check, editor Vitest, pnpm checks and Docker pytest suite per `specs/001-releases-changelog/quickstart.md`.
- [X] T049 Validate clean and pre-feature database upgrades and rollout/rollback gates against `apps/api/migrations_lockfile.txt` and `specs/001-releases-changelog/plan.md`. Configure Cloud beta March 8 and GA April 19, 2027, self-managed 1.15 default-on and instance switch; apply migrations before writers and verify disabling gates pauses pending dispatch while retaining durable state.
- [X] T050 Run all nine scenarios in `specs/001-releases-changelog/quickstart.md` through production-like proxies. Verify zero embargo/audience disclosures, due-minute surface availability and dispatch, metric counts, p95 page TTFB <200 ms, p95 widget entries <150 ms and widget projection hit ratio ≥95% during mixed-reader traffic and invalidations.

## Dependencies and execution order

```text
Setup → Foundation → US1 assembly → US2 publication → US3 Space
                                                        ├─ US4 widget ─┐
                                                        └─ US5 email ──┴─ Polish
```

US2 uses US1 source notes, placements and grants. US3 renders US2 editions. US4 and US5 can proceed independently after US3. Coordinate their registrations in the shared Space URL registry. US2 tests can seed subscribers directly and inspect durable reservations before US5 adds transport. US3 can preview the Space-origin staging panel before US4 adds the customer embed.

## Parallel execution examples

| Story | Tasks that can run together after prerequisites |
|---|---|
| US1 | T007 session/v1 contracts, T008 assembly unit tests and T009 editor tests |
| US2 | T019 publication contracts and T020 image-copy tests |
| US3 | T027 preview/visibility contracts and T028 RSS/projection tests |
| US4 | T034 widget identity contracts and T035 engagement tests |
| US5 | T042 subscription contracts and T043 publication email tests |

## Implementation strategy

Deliver T001–T018 first. Demonstrate the timed assembly and cross-project note edit as the MVP. Add review and publication, then validate branded Space discovery, private preview and archive. Deliver the widget and email as separate increments, running each story's independent test before acceptance. Complete the integrated quickstart and rollout checks before enabling the feature for customers.


## Implementation validation

- Corvid assembly added 46 distinct items from five projects in 0.68 seconds with a session and 2.27 seconds through v1. Search returned only the two projects the owner belonged to.
- The scheduled announcement appeared through the proxy 1.50 seconds after its due instant. The test inbox received one public-only announcement, and the workspace webhook receiver acknowledged delivery. A PostgreSQL concurrency test exercised competing ETA and recovery attempts.
- Both proxy configurations served the newest 50 full items from 51 eligible editions. Alias redirects, archive removal, preview isolation, consent expiry and rollback gates were exercised against the running stack.
- A production-mode run alternated 240 anonymous, identified and expired-assertion widget requests across the two proxies, with publication, key rotation and archival during the run. Page p95 TTFB was 89.2 ms. Widget entries p95 was 89.0 ms. The eligible projection cache served 232 hits in 240 lookups (96.7%). Each response was checked against its reader’s expected audience.
- A clean migration and an upgrade from db.0125 succeeded. All 46 pre-feature issues survived the upgrade and received the empty release-note field.
- The full Docker backend suite passed 1,723 tests. The final release-focused suite passed all 29 tests on the host and in Docker. Editor Vitest passed 25 tests. The workspace build and checks passed, and Django detected no migration drift.
- The signed-in workspace release list rendered. The public changelog returned the configured title, anonymous preview returned 404, and an authorized member saw the preview banner. The local static Web shell emitted the same recoverable hydration warning on the release list and the existing workspace views page.
- The release interface is localized in all 22 repository locales. The locale synchronization check passed. Machine-assisted translations have not received native-speaker review.
