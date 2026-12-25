# Phase 0 Research: Releases & Public Changelog

**Feature**: `specs/001-releases-changelog/spec.md` | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file resolves every open technical question in the plan's Technical Context. No `NEEDS CLARIFICATION` items remain. Where the spec left a choice open, the decision below was made without a reviewer and is marked **(decided)** so it can be revisited.

## Repository findings used as evidence

| Area | What exists today | Consequence for this feature |
|------|-------------------|------------------------------|
| Backend framework | Django 5.2.17 + DRF, Python 3.12, `apps/api` with apps `plane/db`, `plane/app` (session UI API), `plane/space` (public/anonymous API), `plane/api` (`/api/v1` API-key API), `plane/bgtasks` (Celery) | New models go in `plane/db/models`, UI endpoints in `plane/app`, public reads in `plane/space`, CI endpoints in `plane/api` |
| Migrations | Lockfile `apps/api/migrations_lockfile.txt`, latest `db: 0125_reset_project_deploy_board_identity` | New migrations are generated with `makemigrations` and commit the lockfile (AGENTS.md) |
| Background jobs | Celery with a `beat_schedule` in `plane/celery.py` and `DatabaseScheduler`; 31 `shared_task` modules in `plane/bgtasks` | Publish worker is a beat entry running every 60 s; fan-out uses Celery tasks |
| Webhooks | `plane/bgtasks/webhook_task.py` (`webhook_send_task`, `save_webhook_log`, `MODEL_MAPPER`/`SERIALIZER_MAPPER`) | `release.published` is added to the mapper and dispatched through the existing task |
| Email | `email_notification_task.py`, `project_add_user_email_task.py` and others | Subscriber emails use the same sending path, batched |
| Public surface | `apps/space` is React Router 7 with `ssr: true`; routes in `apps/space/app/routes.ts`; existing public data via `plane/space` views using `AllowAny` | `/{workspace_slug}/changelog` is a static route in the space app; it is SSR and calls the public API |
| Roles | `ROLE_CHOICES = Admin 20, Member 15, Guest 5` | Guest exclusion and admin-only settings reuse `WorkSpaceAdminPermission` and `WorkSpaceBasePermission` |
| Work items | `Issue.description_html`, `description_stripped`; `Intake` / `IntakeIssue` with `source`, `source_email`, `extra` | Release note is a new field on `Issue`; feedback creates an `IntakeIssue` in the feedback project's default intake |
| Assets | `FileAsset` (generic `entity_type`, `workspace`, `project`) and `bgtasks/file_asset_task.py` and `copy_s3_object.py` | Copied images are stored as `FileAsset` rows with a storage path, reusing the storage backend |
| Libraries available | PyJWT 2.15.1, nh3 0.2.18, requests 2.33.0, httpx 0.28.1, lxml 6.1.0, django-redis | No new Python dependencies are needed. Pillow is **not** present |
| Frontend | `apps/web` (session app), `apps/space`, `apps/admin`; MobX stores in `apps/web/store`; `packages/services` (API clients), `packages/types`, `packages/editor` (built with tsdown, Vitest), `packages/blocks`, `@makeplane/propel` | Editor UI in `apps/web`; API clients in `packages/services`; types in `packages/types`; widget package built the same way as `packages/editor` |
| Feature flags | No general flag system. `plane/utils/constants.py` contains a list named `flags` that is unrelated | A rollout flag must be introduced (see R-09) |
| Constitution | `.specify/memory/constitution.md` is the unfilled template (all `[PLACEHOLDER]` tokens) | No ratified principles exist. Gates are checked against `AGENTS.md` and the repo's conventions (see plan.md) |

---

## R-01: Where release data lives and how it relates to work items

- **Decision**: Releases are workspace-level objects. A release references work items across projects through a `ReleaseItem` join table. `Issue` gets one new nullable text field pair (`release_note_html`, `release_note_stripped`). Release items reference `Issue` directly, so one work item can sit in many releases (FR-008).
- **Rationale**: The spec requires cross-project releases (FR-006, US1) and a single Release note per work item used in every release (Key Entities). A workspace-level model is the only way to express this without duplicating notes. A project-scoped model would violate FR-006 and SC-001.
- **Alternatives considered**: (a) Release as a project object, rejected because the spec requires releases that span five projects. (b) Store notes per release item, rejected because FR-013 and FR-016 require the note to live on the work item and to appear in its activity. (c) Reuse `Module` or `Cycle`, rejected because they are project-scoped and have different semantics.

## R-02: Release note storage and the 2,000-character limit

- **Decision**: Store the note as HTML (`release_note_html`, same convention as `description_html`) and a plain-text copy (`release_note_stripped`). The limit is checked against the plain-text length on save (FR-013, US2 AS4). Sanitization uses **nh3** with an allow-list before save and again before render.
- **Rationale**: Matches the existing description pattern in `Issue.save()`, so editor components and search can reuse the approach. Checking the stripped length keeps the limit meaningful for users.
- **Alternatives considered**: Store Markdown, rejected because the editor in `packages/editor` produces HTML. Store TipTap JSON, rejected because `description_html` is the repo's convention.

## R-03: Cross-project paste resolution and its security boundary

- **Decision**: Pasted identifiers (`WEB-1412`) resolve by `project.identifier` and `sequence_id` within the workspace. Pasted links resolve by the work item they point to. The resolver ignores archived and deleted projects and deleted items. The response includes only identifier, title and state, and only for resolved items (FR-006, FR-007). Maximum 500 values per request; the check runs before any lookup (Edge Cases).
- **Rationale**: The spec requires cross-project resolution so that a non-member release manager can build a release (US1, SC-001). Limiting the reveal to identifier and title keeps the exposure narrow.
- **Open risk (decided, to be confirmed by the security owner)**: The spec itself flags that items in restricted or private projects may be revealed by paste. **Decision**: keep the spec's behaviour (workspace-wide resolution), restrict revealed fields as above, and record a follow-up. The alternative, excluding projects the user cannot see, would break SC-001 for the stated use case. An admin switch `ChangelogSettings.paste_excludes_private_projects` is noted as a follow-up, not built in this plan.
- **Alternatives considered**: Member-only resolution, rejected because it contradicts FR-006 and SC-001.

## R-04: Editing a release note from a project the user does not belong to

- **Decision**: Note edits from the release editor go through a release-scoped endpoint (`PATCH /api/workspaces/{slug}/releases/{id}/items/{issue_id}/note/`). The endpoint checks that the caller is the release owner or an editor, and that the item is in that release. It then writes `Issue.release_note_*` and creates an `IssueActivity` entry (FR-016). It does not use the project-scoped issue endpoints.
- **Rationale**: Project-scoped permissions would block an editor who is not in the project (FR-016). The release-scoped check is the only grant, and it is recorded in the work item activity for audit.
- **Alternatives considered**: Add the user to the project automatically, rejected because it changes project membership. Reuse the issue endpoint, rejected because it would fail the membership check.

## R-05: Draft note without AI

- **Decision**: A draft is generated at read time from `Issue.name` plus the first paragraph of `description_stripped` (first non-empty line, truncated to 2,000 characters). It is marked `draft: true` in the response (FR-015, US2 AS1–2). The draft is never written to `release_note_*` until an editor saves it.
- **Rationale**: Deterministic, no generative service (FR-015, PRD Non-goals). Read-time generation keeps the work item data as the source of truth.
- **Alternatives considered**: Persist the draft on add, rejected because it would silently change the work item.

## R-06: Status machine, approvals and scheduling

- **Decision**: A single transition service (`plane/utils/release/transitions.py`) owns every status change. Allowed transitions:
  - `draft → in_review` (submit; owner or editor)
  - `in_review → approved` (approve; approver, not owner, FR-022)
  - `in_review → draft` (send back with comment)
  - `draft|approved → scheduled` (schedule; requires publish time and tz)
  - `scheduled → approved` or `scheduled → draft` (unschedule; patch releases go to `draft`, FR-027)
  - `draft|approved|scheduled → published` (publish now)
  - `* → archived` (owner or admin, FR-063; cancels schedule)
  - Patch releases (`patch > 0`) skip `in_review` when publishing or scheduling from `draft` (FR-023)
  - When `require_approval = false`, major and minor releases skip review (FR-024)
- **Concurrency**: Transitions run inside `transaction.atomic()` with `select_for_update()` on the release row. Two approvals at once therefore record the first one (Edge Cases).
- **Rationale**: Centralizing the rules keeps the UI, CI API and worker on one code path. Row locking meets the "approved once" edge case without a separate queue.
- **Alternatives considered**: Store the state machine in the frontend, rejected because CI and the worker need the same rules.

## R-07: Publish worker, scheduling precision and idempotency

- **Decision**: A Celery beat task `publish_due_releases` runs every 60 seconds (`schedule(run_every=timedelta(seconds=60))`, the value is `RELEASE_PUBLISH_INTERVAL_SECONDS`, default 60, FR-068). It selects `status=scheduled AND publish_at <= now()` with `select_for_update(skip_locked=True)`. Each due release is published by `publish_release(release_id, actor_id)`.
  - Each publish creates a `ReleasePublication` row with `version_number = previous + 1` and a unique constraint on `(release, version_number)`. Fan-out (`emails`, `webhook`, `cache purge`) is keyed to that row, so a retried job does nothing twice (FR-028, Edge Cases).
  - Late schedules (time already past at schedule time) publish immediately (Edge Cases).
- **Rationale**: Beat plus row locks gives "within one minute" (FR-026, SC-003) without a scheduler per release. `DatabaseScheduler` is already in use, so no new infrastructure is needed.
- **Alternatives considered**: One Celery `eta` task per schedule, rejected because edits to the time would leave stale tasks. Revoking old tasks is error-prone.

## R-08: Image copy at publish

- **Decision**: Publishing runs a copy step for each `<img src>` not already in Plane storage (FR-032). The step:
  1. Parses the host. If it is in `ChangelogSettings.internal_image_hosts`, it may resolve to a private address. Otherwise the resolved IP must be public, and loopback, link-local and private addresses are refused (FR-034, Edge Cases).
  2. Fetches with `requests`, `allow_redirects=False`, follows up to 5 redirects manually, re-running the address check on each hop. Timeout 30 s total (FR-033). Streams and aborts after 10 MB (`RELEASE_IMAGE_MAX_BYTES`, FR-068).
  3. Detects the type from magic bytes: PNG, JPEG, GIF, WebP. Other content is refused even if the header says `image/*` (FR-033, Assumptions). Pillow is not used.
  4. Stores the file as a `FileAsset` and rewrites the `src`.
  5. On failure keeps the original URL and writes a `ReleasePublishLog` entry with URL, status or reason, and the first 200 bytes of the response (FR-035).
- **Rationale**: The checks cover SSRF (private networks), content sniffing (script in SVG or HTML) and resource limits. Magic-byte detection avoids a new dependency.
- **Alternatives considered**: Pillow for validation, rejected as an extra native dependency. A proxy for all images, rejected because it would serve third-party content from Plane's domain.

## R-09: Rollout flags (instance and workspace)

- **Decision**: Two switches.
  - Instance: environment variable `RELEASES_ENABLED` (default `0`), read in `plane/settings/common.py`. It is the "instance admin" switch in the spec. It is exposed read-only on the instance config API so the UI can hide the feature. It is not editable from the UI.
  - Workspace: boolean `ChangelogSettings.releases_enabled`, set by the instance admin through the existing Django admin (`plane/db/admin` if present) or a management command. It is the "rollout flag" in FR-067.
- Both must be true for any Releases endpoint, page or widget to respond. Otherwise they return 404 and no email is sent (FR-067).
- **Rationale**: Plane has no flag system. Environment plus a row-level boolean is the smallest mechanism that meets FR-067 and does not add a dependency.
- **Alternatives considered**: A third-party flag service, rejected because it adds an external dependency and a data-sharing question. A new Instance-level table, rejected for the same reason plus migration cost.

## R-10: Public changelog, feed and edge caching

- **Decision**:
  - Public reads are served by `plane/space` views with `AllowAny` at `/api/public/workspaces/{slug}/changelog/...`. The space app renders `/{slug}/changelog` and `/{slug}/changelog/{version_slug}` with SSR calling those endpoints.
  - The feed is a React Router resource route at `apps/space/app/[workspaceSlug]/changelog/feed.xml` that calls the public API and returns RSS 2.0 or Atom, chosen by `Accept` or the `?format=` parameter. It includes the 50 latest published releases with full notes (FR-041).
  - Anonymous responses set `Cache-Control: public, s-maxage=60, stale-while-revalidate=0`. **Decision**: `s-maxage=60`, not 300. FR-070 allows up to 5 minutes, but FR-071 requires updates within one minute, and a 300-second edge TTL would break FR-071 after an edit. The 60-second value meets both.
  - Preview and identified responses use `Cache-Control: private, no-store` and `Vary: Cookie, Authorization` (FR-045, FR-070).
  - Application cache: rendered public JSON is stored in Redis (`django-redis`) under `changelog:{workspace_id}:v{version}`. Publish, edit, archive and settings changes increment the version, which invalidates it in one step. This serves steady-state widget and page reads from stored copies (SC-005).
- **Rationale**: Meets SC-004, SC-005, FR-070 and FR-071 together.
- **Alternatives considered**: 300-second edge TTL with purge on publish, rejected because purge depends on the CDN and the spec does not name one. Serving everything from the API without SSR, rejected because the space app already owns the SSR pattern.

## R-11: Identity tokens for the widget

- **Decision**: HS256 JWT signed with `ChangelogSettings.identity_secret` (a separate secret from the widget key, FR-053 and Assumptions). PyJWT 2.15.1 validates it. Claims: `sub` (customer user id), `email`, `name`, `aud_keys` (list of audience keys), `exp` (at most `iat + 86400`, otherwise refused, Edge Cases), `iat`. Verification uses `algorithms=["HS256"]` only and rejects `alg: none`. Expired, malformed, or wrong-secret tokens are treated as anonymous (FR-053).
- Identity secret stored as a plain text field on `ChangelogSettings`, as Plane does for webhook secrets today. Admin-only reads and regeneration (FR-054). Regeneration invalidates old tokens at once because validation reads the current row on each request.
- **Open risk (decided)**: Plain-text storage. A field-level encryption layer would be an additional design; it is recorded as a follow-up.
- **Rationale**: JWT is the standard token shape customers' backends can mint in any language. PyJWT is already a dependency.
- **Alternatives considered**: Django signing, rejected because the customer backend cannot easily mint those tokens.

## R-12: Reader identity model

- **Decision**: Identified readers are not Plane users and are not stored (Key Entities). Reactions and feedback key on `reader_external_id` (`sub` from the token) plus workspace and release. `ReleaseReaction` has a unique constraint `(release, reader_external_id)`; a second reaction replaces the first (FR-056).
- **Rationale**: Matches the spec and avoids creating Plane user rows for customer end users.

## R-13: Feedback as intake items

- **Decision**: Feedback creates an `Issue` plus `IntakeIssue` in the workspace's `ChangelogSettings.feedback_project` default intake, with `source="RELEASE_FEEDBACK"`, `source_email=<reader email>`, and `extra={"reader_name", "reader_external_id", "release_id", "entry_id"}`. The title is `Feedback on <release> — <entry>` (FR-057). A `ReleaseFeedback` row links the intake issue to the release for display. If no feedback project is set, feedback is refused and the settings page shows a warning (FR-058).
- **Rationale**: Reuses the existing intake pipeline (Assumptions: "no new intake rules").

## R-14: Email subscriptions

- **Decision**: `Subscriber(workspace, email_lower)` unique. Confirmation and unsubscribe use random tokens stored as SHA-256 hashes; the confirmation token expires at 48 hours (FR-046, US6 AS2). Duplicate subscribe returns the same response as a new subscribe, without creating a row (Edge Cases).
- On publish, the fan-out creates batches of at most 500 subscriber IDs and one Celery task per batch (FR-049, US6 AS6). The email body is rendered from the publication snapshot with targeted content removed (FR-040). Each email carries a one-click unsubscribe link that needs no sign-in (FR-048).
- **Rationale**: Hashing tokens means a database read cannot reveal valid links. Snapshot-based rendering means targeted content cannot leak into email.

## R-15: Public API for CI

- **Decision**: `apps/api/plane/api/views/release.py` exposes the same operations as the app API under `/api/v1/workspaces/{slug}/releases/...`. It reuses the same services and serializers and the existing `APIKeyAuthentication`. The key's user is the actor in activity (FR-066, US10). Guests get 403. Adding more than 500 identifiers returns 400 with the limit (US10 AS3).
- **Rationale**: One code path for permissions and transitions, so CI and the app cannot drift.

## R-16: Widget packaging

- **Decision**: New package `packages/changelog-widget` (name `@plane/changelog-widget`) written in TypeScript without a UI framework. It is built with `tsdown` into a single IIFE `changelog-widget.js` and served from `apps/space/public/`. Styles are injected into a Shadow DOM root to avoid leaking into host pages. Snippet: `<script src="https://<space-host>/changelog-widget.js" data-workspace="<slug>" data-key="pcw_..."></script>` (FR-050).
- **Rationale**: No React bundle keeps the payload small enough for the 150 ms widget target (SC-004). `tsdown` is already used in `packages/editor`. Shadow DOM avoids CSS collisions with the customer's app.
- **Alternatives considered**: An embedded iframe, rejected because it complicates identity handoff and host-page theming. Reusing `@plane/blocks`, rejected because it pulls in the React runtime.

## R-17: Section map and grouping

- **Decision**: Workspace-wide section map stored in `ChangelogSettings.section_map` as an ordered list of `{label_name, section_key, display_name}`. Default map: `feature→New`, `improvement→Improved`, `bug→Fixed`, others →`Other` (FR-017). Grouping runs at add time and when the map changes, applied to that release and to releases edited afterward (US7 AS3). Editors can override per item by moving it; overrides persist (FR-018).
- **Rationale**: Matches the PRD lean and the spec's assumption (per-release maps deferred).

## R-18: Frontend structure

- **Decision**:
  - MobX store `ReleaseStore` in `apps/web/store` (AGENTS.md: app stores live in `apps/web/store`).
  - API client `packages/services/src/release/release.service.ts`, types in `packages/types/src/release/`.
  - Primitives from `@makeplane/propel`; composite pieces (paste dialog, release editor rows) in `@plane/blocks` or `apps/web` as appropriate.
  - Rich-text note editing uses `@plane/editor`.
  - The public pages use the existing `apps/space` styling and branding variables.
- **i18n**: All new strings go in `packages/i18n/src/locales/<lang>/*.json` with `en` as the source. Run `pnpm --filter=@plane/i18n sync:check`. Use the `translate` skill when touching locale files.
- **Rationale**: Follows AGENTS.md.

## R-19: Testing approach

- **Decision**:
  - Backend unit tests (`apps/api/plane/tests/unit/...`) for: version parsing, transitions and guards, paste resolution (limits, dedupe, unknown values), draft generation, section grouping, identity JWT verification (expired, tampered, wrong secret, >24 h), audience filtering, SSRF and redirect and size checks, magic-byte detection.
  - Backend contract tests (`apps/api/plane/tests/contract/`) for the three contract files in `contracts/`.
  - Backend integration tests for the publish worker (scheduled-to-published within one tick, idempotent retried publish, one email per subscriber), run in the Docker test stack.
  - Frontend tests with the existing runner in each package (Vitest where present).
  - Acceptance scenarios from the spec are mapped to tests in `quickstart.md`.
- **Rationale**: AGENTS.md requires tests for all features. The spec's security and embargo promises need explicit tests (SC-003, SC-006).

## R-20: Scope and sequencing

- **Decision**: Deliver in priority order: P1 (US1–3: releases, notes, review and publish), then P2 (US4–7: public pages, preview, email, settings), then P3 (US8–10: widget, audiences, CI API). Each priority band is shippable behind the rollout flag (R-09). Detailed task order is for `/speckit-tasks`.
- **Rationale**: Matches the spec's "sequence delivery by user story priority" assumption.

---

## Decision log (summary)

| # | Decision | Where the spec was open |
|---|----------|-------------------------|
| R-03 | Paste resolves workspace-wide, reveals identifier and title only | Spec §Assumptions "Paste across projects" asks the security owner to confirm |
| R-08 | Image checks: internal-host allow-list, magic bytes, no Pillow | Spec §Assumptions (content type, private fetches) |
| R-09 | `RELEASES_ENABLED` env var plus workspace boolean | No flag system exists; spec FR-067 asks for two switches |
| R-10 | Edge TTL 60 s, not 300 s | FR-070 (≤5 min) conflicts with FR-071 (≤1 min) |
| R-11 | Identity secret stored in plain text | Spec FR-054 requires admin to view the secret; encryption is a follow-up |
| R-16 | Vanilla TS widget with Shadow DOM | Spec FR-050–FR-058 do not name a technology |
| R-13 | Feedback goes through `IntakeIssue` in the feedback project | Assumption "intake process already in the feedback project" |
