# Phase 0 Research: Releases & Public Changelog

**Feature**: `001-releases-changelog` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so every open point was decided here from the spec and from what the repository already does. Each entry records the decision, why, and what was rejected. Entries marked **⚠ confirm** change or add something a product or engineering owner should look at.

All Technical Context unknowns are resolved; none remain as NEEDS CLARIFICATION.

## Repository findings that shape the design

| Finding | Where | Consequence |
|---|---|---|
| Three API surfaces: session app API (`/api/`), public Space API (`/api/public/`), token API (`/api/v1/`) | `apps/api/plane/urls.py` | Releases get views in all three; rules live in one shared service layer so they cannot drift (FR-071, FR-072). |
| Outbound-request safeguards exist: resolve once, validate, pin the connection to the validated IP, follow redirects manually, cap the body | `plane/utils/url_security.py`, `plane/utils/ip_address.py` | Image copying reuses them. Two gaps to close: an allow-listed *host* skips every address check, and an allow-listed *range* can include loopback or link-local (R-13). |
| `cache_response` keys on path + Django user id | `plane/utils/cache.py` | A widget reader with an identity token is anonymous to Django, so this decorator would share their response with everyone. It must not be used on any changelog endpoint (R-9). |
| CORS allows only the instance's own origins, with credentials | `plane/settings/common.py` | The widget runs on customers' sites and needs its own, credential-free CORS handling (R-11). |
| `S3Storage.generate_presigned_url` pins an allow-listed image type as the response type and otherwise forces download; presigned URLs live 3600 s by default | `plane/settings/storage.py` | Reused for changelog images, with a short lifetime passed explicitly (R-14). |
| `StaticFileAssetEndpoint` serves any asset of four entity types to anyone | `plane/app/views/asset/v2.py` | Release images must not be added to that list; they get their own guarded endpoint (R-14). |
| No feature-flag system exists in the backend; instance switches are `InstanceConfiguration` rows seeded from env | `plane/utils/instance_config_variables/core.py` | The `releases` flag is built from those parts (R-17). |
| Celery beat with a static schedule; smallest interval today is 5 minutes | `plane/celery.py` | A one-minute sweep is added (R-7). |
| Webhooks: one boolean per event family on `Webhook`, envelope `{event, action, ...}` | `plane/db/models/webhook.py`, `plane/bgtasks/webhook_task.py` | `release.published` is sent as event `release`, action `published` (R-8). |
| Space app is server-rendered (`ssr: true`) under base path `/spaces/` and fetches the API from loaders | `apps/space/react-router.config.ts`, `apps/space/app/issues/[anchor]/layout.tsx` | The server render only ever fetches public data, with no cookies forwarded; preview is fetched in the browser (R-10). |
| `nh3` sanitiser and `validate_html_content` exist | `plane/utils/content_validator.py` | Reused with a narrower allow-list for published content (R-6). |
| `PyJWT` and `cryptography` are already dependencies; `encrypt_data`/`decrypt_data` exist | `apps/api/pyproject.toml`, `plane/license/utils/encryption.py` | Identity tokens and secret storage need no new dependency (R-12). |
| Tests: pytest (`unit`, `contract` markers) in the API; vitest in `packages/services`, `packages/editor`, `packages/blocks`; no unit-test runner in `apps/web` or `apps/space` | `apps/api/pytest.ini`, package manifests | Rules are tested in the API; widget logic in its own package with vitest; app UIs are covered by lint, types and the quickstart. |

## Decisions

### R-1 Where the code goes

- **Decision**: Models in `plane/db/models/release.py` and `changelog.py`; one migration in the `db` app. Domain rules in a new package `plane/utils/releases/` (permissions, workflow, versioning, paste, rendering, snapshot, images, identity, cache). Thin views in `plane/app/views/release/`, `plane/space/views/changelog.py`, `plane/api/views/release.py`. Background work in `plane/bgtasks/release_*.py`.
- **Rationale**: Matches the existing layout. Putting every rule in one service package is what makes FR-071 ("enforced identically in the app and the programmatic API") true by construction.
- **Alternatives**: A separate Django app (`plane/releases`): cleaner boundary, but the migration lockfile and every model import assume the single `db` app.

### R-2 Release note storage

- **Decision**: A separate table `WorkItemReleaseNote`, one row per work item, holding `note_html` and `note_stripped`. It is written through one function, `set_release_note(issue, html, actor)`, used by the work-item endpoint and by the release editor.
- **Rationale**: FR-017 lets a release editor who is not a project member change *only* the Release note. With its own table and its own write function, that path cannot reach any other field of the work item. It also avoids rewriting the `issues` table and leaves description versioning untouched.
- **Alternatives**: Columns on `Issue`: simpler reads, but the release editor's write would go through the general work-item serializer, where one missed read-only field becomes a privilege escalation.
- **Details**: Limit is 2,000 characters of text after stripping markup, plus a 20,000-byte cap on the stored HTML. Each change creates an `IssueActivity` row (`field="release_note"`) with the acting user.

### R-3 Version parsing, sorting and public address

- **Decision**: Parse with `^v?(\d+)\.(\d+)\.(\d+)$` (each part at most 9 digits) into three nullable integer columns. Sort by those descending, nulls last, then target date. The public address is `slugify(version)` (`3.8.0` → `3-8-0`), must be non-empty, at most 60 characters, and not one of the reserved words `feed`, `subscribe`, `unsubscribe`, `preview`, `assets`.
- **Rationale**: FR-002, FR-011, FR-013. Replacing dots means no address can collide with `feed.xml`.
- **Old addresses**: Renames write a `ReleaseSlugHistory` row; the public API answers an old address with the current one. A new address is refused if it matches the current *or a historical* address of another non-archived release, so an old link can never be taken over by a different release.
- **Alternatives**: Using name + version in the address: avoids `Web 3.8.0` / `iOS 3.8.0` collisions, but the spec defines the address by version and says the second is refused.

### R-4 Who may add a work item (FR-007, FR-008)

- **Decision**: One function `addable_issues(user, workspace)` returns work items in projects where the user is an active project member with role Member or Admin, or the project is public (`network=2`) and the user is an active workspace Member or Admin. It starts from `Issue.issue_objects`, so archived, draft and intake-pending items are excluded. Picker, paste, links, and the token API all call it.
- **⚠ confirm**: Project *Guests* are not counted as "members of the item's project" here. A restricted project guest can only see work items they created; counting them would let the paste box confirm the existence of items they cannot see.
- **Paste response**: `{added, not_added}` only. `not_added` contains the raw entries as typed. Unknown identifier, private project, other workspace, archived item and malformed entry are all the same outcome with no further detail. Duplicates and items already in the release are silently accepted, but only after the access check, so "already there" is never an answer for an item the user cannot add.
- **Limit**: More than 500 distinct entries → the whole request is refused before any lookup.
- **Links**: Only links whose host is this instance's web address and whose path is `/{this-workspace}/browse/{IDENT-N}` or `/{this-workspace}/projects/{uuid}/issues/{uuid}` are parsed. They are parsed as text; nothing is fetched.

### R-5 What each person sees of an item (FR-016, FR-018)

- **Decision**: Release item rows are built by a dedicated serializer with a fixed field list, chosen by the viewer's relationship to the release, never by reusing a work-item serializer.
  - Owner, editor, workspace admin: identifier, title, state, assignees, labels, note or draft.
  - Any other workspace Member with access to the item's project: the same.
  - Any other workspace Member without access: identifier and rendered note only.
- **Rationale**: A general work-item serializer would expose description, attachments, comments and links to release editors who are not in the project.

### R-6 Safe rendering (FR-021)

- **Decision**: One function `render_safe(html)` used for every stored and published fragment. It runs `nh3.clean` with a narrow allow-list: `p, br, strong, b, em, i, u, s, code, pre, blockquote, ul, ol, li, a, img, h3, h4`; `a[href]` limited to `http`, `https`, `mailto` with `rel="noopener noreferrer nofollow"` forced; `img[src, alt, width, height]` where `src` is rewritten by the image step (R-14) and any other `src` is dropped. Names, versions, titles, intros and branding text are stored as plain text and escaped by each renderer. The accent color must match `^#[0-9a-fA-F]{6}$`. The "Back to product" link and logo link accept `http`/`https` only.
- **Sanitise on write and on publish**: Notes are sanitised when saved and again when the snapshot is built, so a later change to the allow-list or data written before it cannot reach readers.
- **Email and feed**: Built from the snapshot with Django templates (auto-escaping on) and the already-sanitised fragments. The feed is Atom 1.0 generated with `django.utils.feedgenerator`, entry content typed `html`.
- **Alternatives**: Reusing the editor's full allow-list (`ALLOWED_TAGS` in `content_validator.py`): it permits custom components and many attributes that make no sense on a public page or in email.

### R-7 Scheduling and embargo (FR-030 – FR-032, FR-037)

- **Decision**: `publish_at` is stored in UTC with the chosen IANA zone alongside. Input is a local date-time plus zone, converted with `zoneinfo`. A time that does not exist in that zone (daylight-saving gap) or is in the past is refused; an ambiguous time takes the earlier instant and is shown back.
- **Firing**: A Celery beat entry runs `publish_due_releases` every minute and publishes every release with `status=scheduled` and `publish_at <= now`. Scheduling also enqueues the same publish task with `eta=publish_at` as a fast path. Both go through one idempotent function (R-8). If the worker was down, the sweep catches up when it returns.
- **Never early**: The public query is `status = published` and reads only the snapshot, which does not exist before publication. No public endpoint takes any parameter that widens this.
- **Slow steps are done beforehand**: Images are fetched when an editor asks for the pre-publish check and when the release is scheduled (R-14), so the publish step itself is a short database transaction.
- **Re-check at fire time**: If approval has been turned on since a release was scheduled without it, or the release no longer qualifies for the patch exemption, the release is unscheduled to `draft` and the owner notified instead of published. **⚠ confirm** (the spec covers the version-change case in FR-027; this extends the same rule to a settings change).
- **Indistinguishable "not found"**: Unknown address, unpublished release, archived release, changelog off and feature off all return the same status and body from the same code path.

### R-8 Publishing exactly once (FR-033 – FR-035)

- **Decision**: `publish_release(release_id)` runs in one transaction: lock the row (`select_for_update`), verify the status allows publishing, build the snapshot, set `status=published`, `published_at`, write the activity entry, and insert one `ReleaseEmailDelivery` row per confirmed subscriber (unique on release + subscriber). After commit it bumps the cache generation (R-9), queues the email sender and queues the webhook. A second trigger finds the release already published and does nothing.
- **Email**: The sender claims each delivery row with a conditional update (`sent_at IS NULL` → claimed) before sending, so two workers cannot both send it. Only first publication inserts delivery rows; edits and re-snapshots never do (FR-050).
- **Webhook**: Sent once, guarded by `published_event_sent_at` on the release. Envelope follows the existing format: `event: "release"`, `action: "published"`, with a new `release` boolean on `Webhook` to opt in. The payload carries ids, name, version, address and the *public* part of the snapshot only.
- **Snapshot**: A `ReleaseSnapshot` row with a revision number; the release points at the current one. Editing a published release creates a new revision in a transaction and bumps the cache generation.

### R-9 Caching without cross-reader leaks (FR-039, FR-040, SC-007)

- **Decision**: Public and personalised content are served by **different endpoints**, not by one endpoint that varies its answer.
  - Public endpoints (`GET`, no authentication classes, ignore cookies and any token): changelog list, release, feed, widget entries. Their payload is built from public snapshot content only and cached in Redis under `changelog:{workspace_id}:{generation}:{surface}:{args}`. They send `Cache-Control: public, max-age=30`.
  - Personalised endpoints: preview (`GET`, session cookie) and identified widget entries (`POST`, identity or preview token in the body). They are never written to or read from the cache and send `Cache-Control: private, no-store`.
- **Rationale**: The decision to cache is made by which endpoint was called, before any reader-specific data is loaded. An identified widget request is a `POST`, which shared caches do not store, so a CDN that ignores `Vary` still cannot hand one reader's entries to another. This is the structural fix for the PRD's address-only cache.
- **Freshness**: Publish, edit, unpublish, archive, key regeneration and settings changes increment the workspace's generation counter, which orphans every cached payload at once. Redis entries also expire after 60 s. With `max-age=30` downstream, every surface reflects a change well inside one minute.
- **Not used**: `plane.utils.cache.cache_response` (see findings).
- **Alternatives**: One endpoint with `Vary: Authorization, Cookie`: correct in theory, but safety would depend on every intermediary honouring `Vary`.

### R-10 Preview on the changelog page (FR-047)

- **Decision**: The Space server render fetches only the public endpoint and forwards no cookies. After hydration, the page calls `GET /api/public/workspaces/{slug}/changelog/preview/` from the browser with credentials. That endpoint uses the existing session authentication and returns unpublished releases only to an active workspace Member or Admin; everyone else gets an empty list with the same shape. Preview entries are merged in on the client with a "Preview" ribbon.
- **Rationale**: The HTML produced by the server is identical for every reader, so it is safe to cache anywhere. Guests, non-members and signed-out readers cannot tell whether unpublished releases exist.
- **Images in preview**: served by the image endpoint to the same session check (R-14).

### R-11 Widget delivery and cross-site access (FR-053 – FR-055, FR-048)

- **Decision**: A new package `packages/changelog-widget` (plain TypeScript, no framework, built with `tsdown` to one script) is copied into the Space app's public directory and served at `/spaces/changelog-widget.js`. It renders inside a shadow root so the host page's styles do not affect it. The snippet shown in settings is:

  ```html
  <script async src="https://{space-host}/spaces/changelog-widget.js"
          data-workspace="{slug}" data-key="{widget_key}"></script>
  ```

  The customer's page may then call `PlaneChangelog.identify(token)`.
- **Cross-site rules**: Widget endpoints live under one path prefix, `/api/public/workspaces/{slug}/changelog/widget/`. A small middleware placed before `CorsMiddleware` answers preflights for that prefix and sets `Access-Control-Allow-Origin: *` **without** `Access-Control-Allow-Credentials`. The widget views declare no authentication classes, so a Plane session cookie has no effect even if a browser sends one. The widget calls `fetch` with `credentials: "omit"`.
- **Rationale**: With no credentialed cross-site access and no cookie-based authentication on these views, a third-party page cannot use a visitor's Plane sign-in for anything (FR-048), and cross-site request forgery has nothing to act on.
- **To verify during implementation**: that `django-cors-headers` 4.9.0 does not add `Access-Control-Allow-Credentials` to responses the new middleware has already handled; a contract test asserts the header is absent.
- **Widget key**: 32 random bytes, URL-safe, prefixed `plane_clw_`. It selects the changelog and nothing else. Lookups compare it in constant time and a wrong key gives the same empty answer as a disabled changelog.
- **Widget preview** (FR-048): A Member clicks "Preview in widget" in Plane and enters the address of a page that embeds the widget. Plane issues a preview token (Django `signing`, 15 minutes, bound to workspace and user) and opens that address with the token in the URL fragment. The widget moves it to `sessionStorage`, removes it from the address bar and sends it with the personalised `POST`. Every use re-checks that the user is still an active Member or Admin. The token is read-only.
  - **Residual risk, accepted**: the page the Member chose can read the token for its 15-minute life. It is the Member's own deliberate choice of destination, which is what FR-048 asks for.
- **Alternatives**: An iframe served from the Space host: strong isolation, but the unread badge must sit in the host page and third-party cookies are increasingly blocked, so it would not have given preview "for free" either.

### R-12 Reader identity (FR-056 – FR-058)

- **Decision**: A JWT verified with `PyJWT` using `algorithms=["HS256"]` only, `options={"require": ["exp", "iat", "sub"]}`, small leeway (30 s), and an extra check that `exp - iat <= 24h` and `iat` is not in the future. The key is the changelog's **identity signing secret**: 32 random bytes, prefixed `plane_cls_`, stored encrypted with the existing `encrypt_data`, returned only by the admin-only settings endpoint, regenerated independently of the widget key.
- **Claims**: `sub` (reader id, ≤ 128 chars), `email`, `name`, `audiences` (list of keys). Unknown audience keys are dropped; more than 50 keys or oversized values make the token invalid.
- **Failure mode**: Any verification failure returns "anonymous" — never an error that distinguishes why. A token signed with the widget key fails like any other wrong key (acceptance 7.4), and a test asserts it.
- **Rationale**: Pinning one algorithm closes `alg: none` and key-confusion attacks. Requiring `exp` and bounding lifetime is FR-058.
- **Alternatives**: Asymmetric keys (customer publishes a public key): better separation, heavier setup than design partners asked for; can be added later without changing the token shape.

### R-13 Image copying: where Plane may connect (FR-066, FR-069)

- **Decision**: A fetcher in `plane/utils/releases/images.py` built on `pinned_fetch_following_redirects` (`max_redirects=5`, `stream=True`), with these additions:
  1. **Hard block**: `resolve_and_validate` and the fetch helpers gain an optional `hard_block` predicate that is applied to every resolved address of every hop and cannot be overridden by an allow-list. For images it rejects loopback, link-local (`169.254.0.0/16`, `fe80::/10`, which covers cloud metadata services), unspecified, multicast, broadcast, and the IPv6 forms that embed such IPv4 addresses. Existing webhook callers pass nothing and keep today's behaviour.
  2. **Internal hosts**: New settings `RELEASE_IMAGE_ALLOWED_HOSTS` and `RELEASE_IMAGE_ALLOWED_IPS`, parsed like `WEBHOOK_ALLOWED_*`, read from the environment only and ignored unless `IS_SELF_MANAGED` is true. They are deliberately separate from the webhook lists.
  3. `http` and `https` only; addresses containing user-info (`user:pass@`) are refused; no ambient proxy (already enforced).
- **Rationale**: Today an allow-listed *host name* skips all address checks and an allow-listed *range* may include `127.0.0.0/8` or `169.254.0.0/16`. The spec says local, link-local and infrastructure-service addresses are never contacted, even for allowed internal hosts.
- **Who sets it**: Environment variables are controlled by whoever operates the instance, which is the "instance administrator" on a self-managed install, and no workspace admin can change them. **⚠ confirm**: this is not exposed in the instance admin UI; it follows how the webhook allow-lists are configured today.
- **Alternatives**: A new fetcher from scratch: would duplicate the DNS-rebinding protection that already exists and is tested.

### R-14 Image copying: what is kept and how it is served (FR-041, FR-065, FR-067, FR-068, FR-070)

- **Decision — verification**: Read at most `RELEASE_IMAGE_MAX_BYTES` (default 10 MB) with a 30-second overall deadline across all redirects, enforced while streaming, plus a Celery time limit. The declared content type is ignored. The bytes must start with a PNG, JPEG, GIF or WebP signature and have a parseable header with sane dimensions; the stored type is the detected one. Anything else is "not an image".
- **Decision — storage**: Copies become `FileAsset` rows with a new entity type `RELEASE_NOTE_IMAGE`, uploaded with `S3Storage.upload_file` and the detected content type. This type is **not** added to `StaticFileAssetEndpoint`'s public list.
- **Decision — which Plane images a note may use**: When a snapshot is built, each image reference must resolve to an asset in the same workspace that was uploaded for *that* work item's Release note or *that* release's intro. Any other internal asset id is dropped and logged as "not allowed". Without this, an editor could publish any attachment in the workspace by typing its id.
- **Decision — serving**: `GET /api/public/workspaces/{slug}/changelog/assets/{asset_id}/` redirects to a presigned URL valid for 60 seconds, inline with the pinned image type, only if one of these holds:
  - the asset is in the *public* image set of the current snapshot of a published release and the changelog is on;
  - the request carries a valid short-lived image token (issued inside a personalised widget response for audience-targeted images or widget preview);
  - the caller has a Plane session as an active workspace Member or Admin (preview on the page).

  Otherwise it returns the standard "not found". The redirect itself is `no-store`.
- **Decision — timing**: Images are fetched during the pre-publish check and at scheduling into assets that are not yet servable, and the result is listed for the editor (FR-070). At publish only images not already copied are fetched.
- **Decision — failures**: A failed image is removed from the published fragment. The publish log stores `{url, reason, http_status?}` with `reason` one of `not_allowed`, `too_large`, `not_an_image`, `timed_out`, `error_status`, `unreachable`, `too_many_redirects`. It never stores headers or body. It is returned only to the owner, editors and workspace admins.
- **Rationale**: Nothing from the fetched response other than a verified image can reach a reader or an editor, so the fetch cannot be used to read internal content.
- **Alternatives**: Adding Pillow to fully decode images: stronger format validation, but a new native dependency with its own decompression-bomb surface; the signature and header check plus a pinned response type gives the property the spec asks for. Serving bytes through Django: simpler authorisation, but it would move image traffic onto the API workers.

### R-15 Audience targeting (FR-062 – FR-064)

- **Decision**: Targeting is stored as a list of audience **keys** on the release, section and item. An entry is visible if, at each of the three levels, the list is empty or shares a key with the reader's verified audiences. The snapshot stores the keys next to each entry and pre-computes the public subset.
- **Deleting an audience**: The key stays in the stored lists. Since no reader can present a key that is not currently defined (R-12), content targeted only to a deleted audience becomes visible to nobody; it can never become public by deletion. Editors see a warning.
- **Rationale**: "Empty list = public" is the dangerous direction, so nothing ever removes keys automatically.
- **Changes after approval** (FR-029): On `approved`/`scheduled` releases a targeting change sends the release back to review. On a `published` release that required approval the new targeting is stored as a pending change and applied (new snapshot) only when an eligible approver approves it.

### R-16 Review rules (FR-022 – FR-029)

- **Decision**: All status changes go through `plane/utils/releases/workflow.py`, each under a row lock, each writing an activity entry. The release records how it became publishable in `review_route` (`approved`, `patch_exempt`, `not_required`), which drives unscheduling (FR-032) and the version-change rule (FR-027).
- **Who may not approve** (FR-024): the current owner, the owner at submission, the submitter, any current editor, **and any editor at submission** (stored with the submission). **⚠ confirm**: the last group is an addition; without it an editor could be removed from the release and then approve their own work.
- **Approvers**: workspace admins plus Members listed in settings, evaluated against current, active workspace membership at the moment of the action.
- **Patch exemption**: evaluated from the parsed version columns at the moment of publish or schedule, only when the workspace setting is on.

### R-17 The `releases` feature flag (FR-073)

- **Decision**: `releases_enabled(workspace)` is true when the instance configuration `ENABLE_RELEASES` is `"1"` (default, editable by instance admins like other instance switches) **and** the workspace is allowed by `RELEASES_ENABLED_WORKSPACES` (environment; empty means every workspace, which is the self-managed default and the Cloud general-availability value; during Cloud beta it lists workspace slugs). Every release and changelog view checks it first; when off, app endpoints return "not found" and public endpoints return the standard public "not found". The value is exposed to the web app through the existing instance and workspace payloads so the sidebar item and settings page are hidden.
- **Alternatives**: A general flag service: nothing in this repository would use it yet.

### R-18 Reactions, unread counts and feedback (FR-059 – FR-061)

- **Decision — reactions**: One row per (release, entry, reader key), replaced on change. The reader key is an HMAC of the verified `sub` for identified readers, or of a random id the widget keeps in local storage for anonymous ones. Emoji must be from a fixed list of six. The entry must be visible to that reader. Counts are part of the public payload.
- **Decision — unread**: Identified readers get a server-side "last seen" per reader key; anonymous readers keep it in local storage.
- **Decision — feedback**: Requires a verified identity and a configured feedback project with Intake on. Creates a work item and an `IntakeIssue` the way the public intake form does, with `source="CHANGELOG"`, requester email in `source_email`, name and reader id in `extra`, and a link to the release. The title is `Feedback on <release> — <entry>` built from snapshot text and truncated; the body is the reader's text, length-limited and escaped into a paragraph.
- **Throttling**: New DRF throttle classes in `plane/throttles/changelog.py`, keyed per client address and per reader key (reactions, feedback) or per client address and per email address (subscribe).

### R-19 Subscriptions and email (FR-049 – FR-052)

- **Decision**: `ChangelogSubscriber` per workspace and lower-cased address, with status `pending`, `confirmed`, `unsubscribed`. Subscribe always answers `202` with the same body. Confirmation and unsubscribe tokens are random, stored hashed; confirmation is single-use and expires after 48 hours. Links open a Space page that submits the token with a `POST`, so mail scanners that fetch links do not consume it. Release emails carry `List-Unsubscribe` and `List-Unsubscribe-Post` headers for one-click unsubscribe, plus a visible link.
- **Sending**: Uses the existing email configuration (`get_email_configuration`) and the HTML-to-text helper in `plane/utils/email.py`. If email is not configured, subscription is not offered.
- **Privacy**: Subscriber addresses are returned only by an admin-only endpoint.

### R-20 Activity and settings audit (FR-074, FR-075)

- **Decision**: One table `ReleaseActivity` with a nullable release; rows without a release are settings changes. Secrets are never written to it — key and secret regeneration are recorded as events with no values.

### R-21 Measurement (FR-076)

- **Decision**: Per-row facts are stored where they arise (`added_via` on items, `note_source` per snapshot entry, timestamps on the release). Reach counters go to `ChangelogDailyStat` (workspace, release, day, metric) through a small Celery task, so public requests do not write to the database inline. Email opens use a transparent image whose address carries an opaque per-delivery token.

### R-22 Frontend placement

- **Decision**:
  - Web: routes `/:workspaceSlug/releases`, `/:workspaceSlug/releases/:releaseId`, `/:workspaceSlug/settings/changelog`; components under `apps/web/components/releases/`; MobX store under `apps/web/store/release/`; a sidebar entry; the Release note field in work-item detail and peek views using the existing rich-text editor.
  - Space: routes `:workspaceSlug/changelog`, `:workspaceSlug/changelog/feed.xml` (resource route that relays the API's feed), `:workspaceSlug/changelog/:versionSlug`, plus subscribe-confirm and unsubscribe pages. Because `:workspaceSlug/:projectId` already exists, the changelog routes are declared before it.
  - Shared types in `packages/types/src/release/`, constants in `packages/constants/src/release.ts`, strings in a new `release.json` namespace for every locale (using the `translate` skill).
- **Rendering published HTML**: The Space page and the widget insert the snapshot's sanitised fragments. They never render raw note HTML from a work item.

## Risks carried into implementation

| Risk | Mitigation |
|---|---|
| A later endpoint adds caching or session authentication to a widget view | Contract tests assert headers and that a session cookie changes nothing on widget endpoints. |
| A new field is added to a release item response | Serializer field lists are explicit; a contract test compares the exact key set per viewer type. |
| Allow-list or redirect handling regresses | Unit tests for the fetcher cover every blocked range, redirects to blocked targets, allowed hosts resolving to hard-blocked addresses, oversize and slow bodies, and wrong content. |
| Beat sweep drifts or stalls | The `eta` task is the fast path; the sweep is the catch-up; both are idempotent. |
| Wording changes after approval (accepted in the spec) | "Edited since approval" marker, activity entries, approver can withdraw. |
