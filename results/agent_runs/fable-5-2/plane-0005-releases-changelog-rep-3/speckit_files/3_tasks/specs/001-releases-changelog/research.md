# Phase 0 Research: Releases & Public Changelog

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Nobody was available to answer questions during planning. Every open point was decided here from the specification and from what the repository already does. Items marked **Confirm** change or narrow something a reader of the spec might expect and should be checked by the spec/PRD author.

Each entry: **Decision** / **Rationale** / **Alternatives considered**.

---

## A. Findings in the repository that shape the design

| # | Finding | Where | Consequence |
|---|---------|-------|-------------|
| F1 | Reading a work item always requires an active `ProjectMember` row; a "Public" project (`network=2`) is only discoverable and joinable, it does not grant read access to its work items. Guests of a project with `guest_view_all_features` off see only items they created. | `apps/api/plane/app/permissions/project.py`, `_visible_issues_q` in `apps/api/plane/app/views/workspace/user.py`, `apps/api/plane/app/views/search/` | See R1. |
| F2 | Many issue serializers use `fields = "__all__"`, including the public Space ones, the webhook payload and API v1. | `apps/api/plane/space/serializer/issue.py`, `apps/api/plane/app/serializers/issue.py` | A new column on `Issue` would be published through project boards. See R2. |
| F3 | An SSRF-safe, DNS-pinned HTTP client with manual redirect handling and a capped body reader already exists. Its "trusted host" path skips the address check completely, and it forwards credentials embedded in a URL as Basic auth. | `apps/api/plane/utils/url_security.py`, `apps/api/plane/utils/ip_address.py` | Reuse the pinning; do not reuse the trusted-host path or `WEBHOOK_ALLOWED_*`. See R9. |
| F4 | `cache_response` keys on the request path plus the Plane user id only. | `apps/api/plane/utils/cache.py` | It cannot be used on endpoints whose response varies by identity token or preview. See R7. |
| F5 | The session cookie uses Django's default `SameSite=Lax`; cookie-authenticated writes are origin-checked in `BaseSessionAuthentication`. | `apps/api/plane/authentication/session.py`, `settings/common.py` | A Plane session is not sent from a third-party page, so "widget preview with the member's session" cannot work as written, and loosening the cookie would weaken the whole app. See R13. |
| F6 | Anonymous requests are throttled globally at 30/minute per IP (`AnonRateThrottle`); `get_client_ip` trusts the first `X-Forwarded-For` value, while DRF's `get_ident` honours `NUM_PROXIES`. | `settings/common.py`, `utils/ip_address.py` | Public changelog endpoints need their own throttle scopes and must use `get_ident`. See R15. |
| F7 | Space is server-rendered (React Router, `ssr: true`); web and admin are client-only. Space already has a route `:workspaceSlug/:projectId`. | `apps/space/react-router.config.ts`, `apps/space/app/routes.ts` | Public pages can be rendered anonymously on the server; the changelog routes must be registered as static segments so they outrank the project route. See R6. |
| F8 | No shared HTTP cache or CDN is part of the repository (`apps/proxy/Caddyfile.ce` only reverse-proxies). Redis is the Django cache. | `apps/proxy`, `settings/common.py` | The store Plane controls is Redis. See R7. |
| F9 | No feature-flag system exists. Instance settings live in `InstanceConfiguration` with env fallbacks. `IS_SELF_MANAGED = True` is a setting. | `apps/api/plane/license/`, `utils/instance_config_variables/` | See R17. |
| F10 | Celery beat schedules are declared in `apps/api/plane/celery.py`; the broker is RabbitMQ. An env-driven interval pattern exists (`METRICS_PUSH_INTERVAL_MINUTES`). | `apps/api/plane/celery.py` | See R5. |
| F11 | Uploads go straight from the browser to object storage with a presigned POST and are then confirmed; the server never sees the bytes. | `settings/storage.py`, `app/views/asset/v2.py` | Uploaded images cannot be verified at upload time. See R10. |
| F12 | Secrets at rest use Fernet (`encrypt_data`/`decrypt_data`), which return `""` on failure. | `apps/api/plane/license/utils/encryption.py` | Callers must treat an empty result as an error, never as a valid secret. See R12. |
| F13 | `Webhook` has one boolean per event family; deliveries go through `webhook_send_task`, already SSRF-pinned. | `db/models/webhook.py`, `bgtasks/webhook_task.py` | See R16. |
| F14 | The repository constitution (`.specify/memory/constitution.md`) is still the unfilled template. | — | Gates are taken from `AGENTS.md`. See plan.md. |

---

## B. Decisions

### R1. What "may view a work item" means for adding items — **Confirm**

- **Decision**: An item can be added to a release (picker, paste, API) only if the person is an active member of the item's project, with the existing restricted-guest rule applied. Membership of the workspace alone is not enough, also for "Public" projects. The rule is the existing `_visible_issues_q`, moved to `plane/utils/issue_visibility.py` and imported by its current callers and by the release code, so there is one definition.
- **Rationale**: FR-008 mentions projects "open to all workspace members", but the spec's own assumption says the phrase means "what Plane already allows that person in the app". In this codebase that is project membership only (F1). Resolving items from joinable projects would show titles, assignees and description excerpts that the app does not show that person today.
- **Alternatives considered**: Treat `network=2` projects as readable for release purposes — rejected: creates a new read path the app does not have.

### R2. Where the Release note is stored

- **Decision**: A separate model `IssueReleaseNote` (one row per work item, `issue` one-to-one), not columns on `Issue`.
- **Rationale**: F2. Columns on `Issue` would be returned by every `fields = "__all__"` serializer, including public project boards, webhooks and exports, which would publish unreleased notes (FR-044). A separate table is invisible to all existing serializers; it is exposed only through the new endpoints.
- **Alternatives considered**: Columns on `Issue` plus excluding them from each serializer — rejected: one missed serializer is an embargo leak, and new serializers would inherit the risk.

### R3. Release-level authorization

- **Decision**: One module, `plane/utils/releases/access.py`, computes a capability set for (user, release) on every request: workspace role (active `WorkspaceMember`, Admin or Member), owner, editor, approver, eligible approver. Views call it; nothing is cached between requests (FR-005). Every release endpoint additionally carries `allow_permission([ROLE.ADMIN, ROLE.MEMBER], level="WORKSPACE")`, so Guests are refused before any release lookup, and settings endpoints carry `[ROLE.ADMIN]`.
- **Rationale**: FR-080 requires the same rule on the app API, API v1, Space and the widget. A single function used by all of them prevents drift. The per-request lookup is two indexed queries.
- **Details**:
  - Editor and owner rows of people who are no longer Member/Admin are kept but ignored.
  - Approver eligibility (FR-031): not the current owner, not in `owner_ids_since_draft` (a list on the release, reset when it enters `draft`, appended on every ownership change), not `submitted_by`.
  - Objects are always fetched with the workspace from the URL (`workspace__slug=slug`), never by id alone.
- **Alternatives considered**: DRF permission classes per view — rejected: state-dependent rules (who may approve this release now) do not fit a class-level check and would be duplicated in API v1.

### R4. Release state machine and re-review

- **Decision**: Transitions live in `plane/utils/releases/workflow.py`, each executed inside a transaction with `select_for_update()` on the release row and writing a `ReleaseActivity` row. The table is in [data-model.md](./data-model.md#state-transitions).
  - "More readers" is decided on **effective visibility per item**, not on which field was edited. Effective visibility is the combination of release, section and item targeting. A change needs re-review when any item's effective visibility after the change is not a subset of what it was before, or an item is added. This covers removing targeting, adding an audience, moving an item to a less restricted section, and deleting a targeted section.
  - On a `published` release that needed approval, such a change (and a version change under FR-036) sets `has_pending_changes`; the live snapshot is not refreshed until an eligible approver approves. Other edits made while changes are pending wait with them. **Confirm** (simple and safe; a typo fix can be held by a pending widening).
  - Approval withdrawn (FR-037) returns to `draft` and cancels a schedule.
- **Rationale**: FR-034–FR-037. Field-based checks miss section moves.
- **Alternatives considered**: Per-change approval queue on published releases — rejected as more machinery than the requirement needs.

### R5. Scheduled publishing, exactly once

- **Decision**:
  - A beat task `publish_due_releases` runs every `CHANGELOG_PUBLISH_CHECK_INTERVAL_SECONDS` (default 60, FR-086). It selects `scheduled` releases whose `publish_at` is before now + interval and enqueues `publish_release(release_id)` with `eta=publish_at`. Overdue ones are enqueued at once.
  - `publish_release` locks the release row, re-checks: status is `scheduled`, database time ≥ `publish_at`, changelog enabled, feature on, and the publish preconditions (approved, or allowed to skip review) still hold. It then creates the snapshot, sets `published`, assigns the public address and records outbox flags, all in one transaction. A second run finds status `published` and does nothing.
  - Email fan-out and the webhook are started with `transaction.on_commit` and tracked by `email_fanout_at` / `webhook_sent_at`; the sweep re-enqueues a fan-out that was never started. One `ChangelogEmailDelivery` row per (release, subscriber) with a unique constraint makes email idempotent.
  - "Publish now" uses the same path with `publish_at = now` and the task enqueued immediately.
  - Schedule input is a local date-time plus IANA zone. Non-existent local times are rejected; ambiguous ones resolve to the first instant; past times are rejected. The API returns the resolved UTC instant for the confirmation step.
- **Rationale**: FR-039, FR-040 and the "worker unavailable" edge case. Long Celery ETAs are unreliable with RabbitMQ's consumer timeout, so ETAs are never longer than one sweep interval. Publishing on time with a 60-second sweep needs the look-ahead.
- **Alternatives considered**: One ETA task per schedule — rejected (long ETAs, cancel/reschedule bookkeeping). Sweep without look-ahead — rejected (up to 60 s late before work starts).

### R6. Public pages in Space

- **Decision**: New Space routes `:workspaceSlug/changelog`, `:workspaceSlug/changelog/:versionSlug`, resource route `:workspaceSlug/changelog/feed.xml`, and the widget frame `:workspaceSlug/changelog/widget`. Loaders run on the server and call the public API **without forwarding cookies or any request header**, so server-rendered HTML is always the anonymous response. Preview is fetched in the browser after hydration from a separate session-authenticated endpoint and overlaid.
- **Rationale**: FR-059 and SC-007. Keeping preview out of the server render means there is no response that mixes preview with cacheable HTML. Static segments outrank the existing `:workspaceSlug/:projectId` route in React Router's ranking; a route test asserts it (F7).
- **Alternatives considered**: Rendering preview on the server from the forwarded cookie — rejected: one cache mistake would publish drafts.

### R7. Caching — **Confirm** (edge cache off unless purge is configured)

- **Decision**:
  - Anonymous public payloads (page, release page, feed, anonymous widget entries) are cached in Redis under `changelog:{workspace_id}:{generation}:{kind}:{params}` for 300 s. `generation` is an integer on `ChangelogSettings` incremented in the same transaction as every publish, snapshot refresh, archive, enable/disable and key regeneration, so the change is visible on the next request.
  - Checks that decide access (changelog enabled, feature on, widget key matches) run **before** the cache lookup on every request.
  - A request that carries an identity token or a preview credential never reads from or writes to that cache; its response is sent with `Cache-Control: private, no-store`.
  - HTTP caching by intermediaries is controlled by `CHANGELOG_EDGE_CACHE_SECONDS` (default `0`, maximum `300`). With `0`, anonymous responses carry `Cache-Control: no-cache`. A value above zero adds `public, s-maxage=<n>` and a `Cache-Tag` header; `plane/utils/releases/edge_cache.py` exposes a `purge(workspace_id)` hook (no-op by default) called on every generation change. Widget entry responses are only marked shareable when a purge hook is configured, because a regenerated widget key must stop working immediately (FR-067).
  - `cache_response` is not used (F4).
- **Rationale**: FR-058, FR-059, FR-067. No edge cache is in the repository (F8); Redis is the store Plane controls and gives "served without recomputation". The 5-minute bound holds by construction for any intermediary.
- **Alternatives considered**: Vary-based shared caching of personalised responses — rejected by FR-059. Explicit key deletion on writes — rejected: a generation counter cannot miss a key.

### R8. Snapshot and rendering

- **Decision**: `plane/utils/releases/render.py` builds the snapshot on the server: sections → entries, each with sanitized HTML, plain-text title, audience ids at each level and the ids of the images it uses. Notes are parsed with BeautifulSoup, editor-specific elements are converted or dropped (image components → `<img>` pointing at a release image; mentions → plain text of the display name; work-item embeds and anything else → dropped), then cleaned with `nh3` using a **dedicated, small allowlist** (text formatting, lists, links with `http`/`https` only and `rel="noopener noreferrer nofollow"`, `img` with `src` limited to Plane's own changelog image addresses). The existing editor allowlist in `content_validator.py` is not reused for public output. Name, version and titles are stored as text and escaped by the renderer of each surface. Empty notes use the deterministic draft: title plus first paragraph of `description_stripped`.
- Snapshots are versioned rows (`ReleaseSnapshot`); public surfaces read the current one only (FR-041). Filtering for a reader happens on the server from the snapshot; targeted entries and their images are removed before serialization (FR-073).
- **Rationale**: FR-027, FR-041, FR-057. One sanitizer in one place for page, feed, widget and email.
- **Alternatives considered**: Sanitizing in each client — rejected: four places to get wrong, and email/feeds have no client.

### R9. Image retrieval

- **Decision**: `plane/utils/releases/image_fetch.py`, built on the pinned client (F3):
  - `http`/`https` only; URLs with embedded credentials are refused; public hosts on default ports only.
  - Each hop (first request and up to 5 redirects) is resolved once, every resolved address is checked, and the connection is pinned to the checked address. `url_security` gets an optional `ip_policy` callback for this; the default behaviour and its tests are unchanged.
  - Policy for an address: allowed when `is_blocked_ip` is false and it is not inside `CHANGELOG_IMAGE_BLOCKED_NETWORKS` (operator list for Plane's own infrastructure). Otherwise allowed only when all of these hold: `IS_SELF_MANAGED`, instance setting `CHANGELOG_INTERNAL_IMAGE_HOSTS_ENABLED` is on, the host (or address) is in the workspace's internal image hosts, the address is inside `CHANGELOG_INTERNAL_IMAGE_ALLOWED_RANGES` when that is set, and the address is not loopback, link-local, metadata, unspecified or multicast. `WEBHOOK_ALLOWED_IPS/HOSTS` are not consulted.
  - Request headers: a fixed `User-Agent` and `Accept: image/*`; no cookies, no authorization, no referrer. No proxy from the environment.
  - One 30-second deadline for the whole chain (plus a Celery soft time limit), body read with `read_capped_body` up to `CHANGELOG_IMAGE_MAX_BYTES` (default 10 MB).
  - Outcome categories: `not_allowed`, `not_found`, `too_large`, `not_an_image`, `timed_out`, `sign_in_required`, `other`, plus the HTTP status when a public host answered. A refused address and an unresolvable host both give `not_allowed` with no connection attempt and no status, so the log does not show whether an internal name exists or answered. Nothing from the body or headers is stored or logged.
- **Rationale**: FR-046, FR-047, FR-049, FR-051, SC-008.
- **Alternatives considered**: Passing workspace hosts as `allowed_hosts` to the existing client — rejected: that path skips every check, including loopback and metadata (F3). Plain `requests` with a pre-check — rejected: DNS rebinding.

### R10. Image verification, storage and serving

- **Decision**:
  - Every image in a snapshot is a `ReleaseImage`: either copied from a link or copied from an uploaded asset. Uploaded and pasted images go through the same size limit and verification when they are attached to release content, reading the object from storage (FR-053, F11).
  - Verification: leading bytes must match PNG, JPEG, GIF or WebP, and the file must decode with Pillow (new dependency, pixel-count limit set) to the same format. The declared content type of the source is ignored. SVG and every other format are refused.
  - Stored under a random object name; the content type is set from the verified format.
  - Served by the API (streamed, not redirected) at `/api/public/workspaces/{slug}/changelog/images/{token}/` with the verified `Content-Type`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; sandbox` and `Content-Disposition: inline`. `token` is 32 random bytes, URL-safe. The endpoint answers only when the feature and changelog are on and the image's release is `published`; otherwise 404 through the same code path as an unknown token (FR-050, FR-015).
  - Preview images use a separate session-authenticated endpoint.
  - Copies are made ahead of time: when a release is submitted, approved or scheduled and whenever a note of an `approved`/`scheduled` release changes, `prepare_release_images` copies what is missing. The publish task makes one last pass with a short total budget; whatever is still missing is left out and logged. Ceiling: 200 distinct image addresses per release; each distinct address is fetched once.
- **Rationale**: FR-045, FR-048–FR-050, FR-053, SC-009, and publishing within a minute (FR-039) cannot wait for hundreds of 30-second fetches.
- **Alternatives considered**: Redirect to a presigned storage URL — rejected: the link would outlive archiving and the response headers cannot be controlled. Byte-signature check only — rejected: accepts files that merely start like an image.

### R11. Widget architecture

- **Decision**: The snippet loads a small loader script (new package `packages/changelog-widget`, plain TypeScript, no dependencies, built to one file and copied to `apps/space/public/changelog/widget.js`). The loader adds the badge button and an `<iframe>` whose document is the Space route `:workspaceSlug/changelog/widget`; the panel, all rendering and all API calls live inside the frame. Loader and frame talk through `postMessage` with explicit target origins and source checks: host → frame: identity token, open/close, preview token; frame → host: unread count, requested size.
- **Rationale**: FR-076. The frame cannot read or change the host page, the host page's CSP and styles do not matter, and API calls come from the Space origin, so no cross-origin API access has to be opened for arbitrary sites. The widget frame route is the only Space route that allows framing by other sites (`frame-ancestors *`); every other route keeps its framing protection.
- Widget endpoints set `authentication_classes = []`: a Plane session is never read there, whatever cookies arrive (FR-062).
- **Alternatives considered**: Rendering in the host page with Shadow DOM — rejected: runs with the host page's privileges and needs wide-open CORS.

### R12. Widget key and identity tokens

- **Decision**:
  - Widget key: `pcw_` + 32 hex characters from `secrets.token_hex(16)`, stored in clear (it is public), unique. Compared in constant time against the key of the workspace named in the URL. It grants anonymous reading and anonymous reactions, nothing else (FR-068).
  - Identity secret: `pcs_` + 64 hex characters, stored encrypted (F12), returned only by an admin-only "reveal" endpoint and at regeneration, never serialized in settings responses or the snippet.
  - Identity token: JWT, `HS256` only (`jwt.decode(..., algorithms=["HS256"], options={"require": ["exp", "iat", "sub"]})`), claims `sub`, `email`, `name`, `audiences` (list of audience keys), `iat`, `exp`; `exp - iat` ≤ 24 h, small clock leeway. Any failure → the reader is anonymous. Audience keys are resolved to the ids of the workspace's existing audiences; unknown keys are ignored. If the stored secret cannot be decrypted, no token is accepted.
  - Sent as `Authorization: Bearer` from the frame to the API.
- **Rationale**: FR-070, FR-071, spec assumption 2. PyJWT is already a dependency.
- **Alternatives considered**: Asymmetric keys — rejected: more setup for customers with no benefit for a server-to-server secret.

### R13. Widget preview on trusted sites — **Confirm**

- **Decision**: Preview in the widget is driven by a short-lived **preview token**, not by the Plane session. A Member or Admin clicks "Preview in widget" in Plane and chooses one of the trusted preview sites; Plane issues a token signed with Django's signing framework (15 minutes, bound to user, workspace and that site's origin) and opens the site with the token in the URL fragment. The loader hands it to the frame and removes it from the address bar. The API accepts it only if the signature and age are valid, the user is still a Member/Admin of the workspace, the origin is still on the trusted list, and the origin reported by the frame's handshake equals the origin in the token.
- **Rationale**: F5. A third-party page does not receive the Plane session cookie, and changing the cookie to be sent cross-site would affect every endpoint. With this design a session has no effect on any widget response on any site, and only listed sites can ever receive a token (FR-062, spec assumption 4).
- **Alternatives considered**: `SameSite=None` session cookie plus origin checks — rejected for the reason above. No widget preview at all — rejected: User Story 8 asks for it.

### R14. Audiences and entitlement

- **Decision**: Targeting is stored as a list of audience ids on the release, each section and each item. Empty means untargeted. A reader sees an item when, at every targeted level, at least one of the reader's audiences is listed. Deleting an audience is a soft delete; ids stay in targeting lists and match nobody, so the content stays hidden until retargeted. An audience created later with the same key gets a new id and does not re-open old content (FR-073, FR-078).
- **Rationale**: Ids rather than keys make "delete" and "rename" safe without rewriting published snapshots.
- **Alternatives considered**: Many-to-many tables with cascade — rejected: deleting an audience would silently untarget content.

### R15. Readers, reactions, feedback, subscriptions

- **Decision**:
  - Reader identity for reactions and unread: identified readers by `sub` from the verified token (`ChangelogReader`, no email stored); anonymous readers by a random id kept in the frame's local storage and stored hashed. One reaction per (entry, reader), latest wins.
  - Unread: `last_seen_at` on `ChangelogReader` for identified readers; local storage for anonymous ones.
  - Feedback: identified readers only, text limited to 2,000 characters, escaped and stored as plain paragraphs. Creates an `Issue` in triage plus an `IntakeIssue` with `source="CHANGELOG_WIDGET"`, `source_email` and requester name from the token, and a link to the release. Offered only when the configured project exists, is not archived, has Intake enabled and a default intake. The item is created without a Plane user as creator; the activity row is written directly because the existing activity task needs an actor (risk noted in plan.md).
  - Subscriptions: double opt-in. Confirmation token random, stored hashed, single use, 48 h. Unsubscribe token random per subscriber; the link shows a confirmation page on GET and unsubscribes on POST, and emails carry `List-Unsubscribe` and `List-Unsubscribe-Post` headers. The subscribe response and timing are the same for new, pending and existing addresses (mail is sent from a task).
  - Throttles: dedicated DRF scopes (`changelog_read`, `changelog_react`, `changelog_feedback`, `changelog_subscribe`) keyed with `get_ident` (honours `NUM_PROXIES`), plus per-reader and per-address counters in Redis. The global 30/minute anonymous limit does not apply to changelog reads (F6).
- **Rationale**: FR-064–FR-066, FR-072, FR-074, FR-075.
- **Alternatives considered**: A bot user as creator of feedback items — rejected for now: no workspace bot concept exists in this repository.

### R16. Webhook `release.published`

- **Decision**: New boolean `release` on `Webhook` (default off). On publish, one delivery per active workspace webhook with `release=True` through `webhook_send_task`, event `release`, action `published`. Payload: release id, name, version, public address, publish time and the public (untargeted) sections only. Sent once, guarded by `webhook_sent_at`. Not sent for previews, edits or re-renders.
- **Rationale**: FR-043, FR-063, spec assumption "defaulting to no" for targeted content.

### R17. Feature switch and operator settings

- **Decision**: `plane/utils/releases/feature.py: releases_enabled(workspace)`:
  - instance setting `ENABLE_RELEASES` (`InstanceConfiguration`, default `"1"`), and
  - when env `RELEASES_ROLLOUT=allowlist` (Cloud beta), the workspace's `ChangelogSettings.is_feature_enabled`; default rollout is `all`. A management command toggles a workspace.
  - Checked first in every release, settings, public, widget and API v1 view and in the publish task; when off, internal endpoints answer 404 and public ones answer the same 404 as "no such changelog". The flag is exposed to web through the existing instance/workspace config responses so the sidebar entry and routes are hidden.
  - Operator settings (env, FR-086): `CHANGELOG_IMAGE_MAX_BYTES`, `CHANGELOG_PUBLISH_CHECK_INTERVAL_SECONDS`, `CHANGELOG_EDGE_CACHE_SECONDS`, `CHANGELOG_IMAGE_BLOCKED_NETWORKS`. Instance-admin settings (`InstanceConfiguration`, editable in the admin app): `ENABLE_RELEASES`, `CHANGELOG_INTERNAL_IMAGE_HOSTS_ENABLED`, `CHANGELOG_INTERNAL_IMAGE_ALLOWED_RANGES`.
- **Rationale**: FR-085, FR-051, F9.

### R18. Public release address

- **Decision**: The public address (`version-slug`) is assigned when a release is published: lower-cased version with characters outside `[a-z0-9.-]` replaced by `-`; reserved words (`feed.xml`, `widget`, `subscribe`, `confirm`, `unsubscribe`, `images`) and collisions get a numeric suffix. `ReleaseSlug` keeps current and previous addresses; a previous address keeps resolving until another release takes it (FR-014). Unpublished releases are addressed by id in preview only.
- **Rationale**: Assigning addresses at creation would let a suffix on a published release reveal that an unpublished release with the same version exists (FR-044).

### R19. Version parsing and ordering

- **Decision**: `^v?(\d+)\.(\d+)\.(\d+)$` (each number bounded to fit an integer column) → `version_major/minor/patch`; anything else unparsed. Patch release = parsed and patch > 0. List order: parsed versions descending by (major, minor, patch), then unparsed by target date.
- **Rationale**: FR-002, FR-032 and the edge cases.

### R20. Paste resolution

- **Decision**: At most 500 entries, checked before any lookup. Each entry is parsed as `IDENTIFIER-123` or as a work-item link of this instance and this workspace; everything else is unresolved. All parsed pairs are resolved with one query that includes the visibility rule (R1) and the workspace; entries not returned are listed as "not found" with the original text and no reason. There is no per-entry branch that distinguishes missing from hidden.
- **Rationale**: FR-007, FR-008.

### R21. Notes, assets and the release editor

- **Decision**: The Release note editor reuses `@plane/editor`'s rich-text editor with a reduced extension set (formatting, lists, links, images). Limits: 2,000 characters of text (server-checked on the stripped text) and a byte cap on the HTML. Two new asset contexts: `ISSUE_RELEASE_NOTE` (bound to the work item) and `RELEASE_CONTENT` (bound to the release, used for intros and for notes written from the release editor). In the app, images inside notes of a release are read through a release-scoped endpoint that serves an asset only when it is referenced by content currently in that release and the viewer is a Member/Admin.
- A note edited from the release editor is written by `PATCH .../items/{id}/note/`, which touches only the `IssueReleaseNote` of an item that is in the release at that moment (checked in the same transaction), and writes an `IssueActivity` row (`field="release_note"`, actor, release reference).
- **Rationale**: FR-019, FR-022, FR-023, FR-026, FR-018.

### R22. Notifications to approvers

- **Decision**: Existing in-app `Notification` rows with `entity_name="release"` and no project, created by a small task, for: submitted for review, returned to review, edited after approval, changes pending on a published release.
- **Rationale**: FR-035, FR-037. The model already allows workspace-level entries.

### R23. Measurement

- **Decision**: Counters (page views, feed fetches, widget opens, reactions, feedback, email opens via a per-delivery pixel) are incremented in Redis and flushed by a beat task into `ChangelogMetricDaily`; release-derived measures (published releases, share by paste, hand-written note share, draft-to-published time) are computed from release rows, which record `added_via` and `note_was_draft_at_publish`. Response times come from the existing request logging and OpenTelemetry instrumentation. No note text, reader email or token is recorded.
- **Rationale**: FR-087.

### R24. Tests

- **Decision**: Backend: pytest in the existing layout — unit tests for workflow, access, version parsing, rendering/sanitizing, image fetch policy, token verification; contract tests for every endpoint group with a role matrix (Admin, Member, Guest, other workspace, anonymous) and dedicated embargo, audience and cache-isolation suites. Frontend: Vitest for `packages/changelog-widget` and for new pure helpers, which are placed in `packages/services` because it already has a Vitest setup (`packages/utils` has none); `apps/web` and `apps/space` have no test runner today, so their logic is kept in tested packages where practical and checked with `pnpm check`.
- **Rationale**: `AGENTS.md` ("All features require unit tests, use existing test framework per package").

---

## C. Resolved "NEEDS CLARIFICATION"

None remain. Points to confirm with the spec/PRD author, none of which block task generation: R1, R4 (pending changes hold other edits), R7 (edge caching off by default), R13 (preview token instead of session in the widget).
