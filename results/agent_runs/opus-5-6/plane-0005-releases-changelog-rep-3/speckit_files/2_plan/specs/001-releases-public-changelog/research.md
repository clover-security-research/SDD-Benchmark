# Research: Releases & Public Changelog

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Findings come from reading this repository. Nobody was available for questions, so every open point is decided here. File paths are project-relative.

## Repository facts that shape the design

| # | Fact | Where | Consequence |
|---|---|---|---|
| F1 | The site's `InstanceProvider` renders a spinner until the browser has fetched instance info. Server-rendered HTML therefore contains no content. | `apps/space/lib/instance-provider.tsx`, `apps/space/app/providers.tsx` | Changelog routes must sit outside it (R4). |
| F2 | The site's server loader builds its API address from `VITE_API_BASE_URL`, which is inlined at build time and is empty in the published images. A server-side `fetch("/api/…")` fails. | `apps/space/vite.config.ts`, `apps/space/Dockerfile.space` | A runtime API address is needed (R4). |
| F3 | The DRF default throttle is 30 anonymous requests/minute per IP. All server-rendered requests come from one IP. | `apps/api/plane/settings/common.py` | Public changelog views must declare their own throttles (R12). |
| F4 | CORS is global, uses an origin list and allows credentials. | `apps/api/plane/settings/common.py` | The widget needs its own CORS rule (R9). |
| F5 | `cache_response` returns stored data before the view body runs. | `apps/api/plane/utils/cache.py` | Not used here (R5). |
| F6 | Soft deletion cascades through every `CASCADE` relation. Deleting a work item would remove release entries. | `apps/api/plane/bgtasks/deletion_task.py` | Release items reference work items with `SET_NULL` (data model). |
| F7 | `space` `IssueCreateSerializer`/`IssueSerializer` use `fields = "__all__"`. | `apps/api/plane/space/serializer/issue.py` | A new `Issue` column would leak or become writable on boards unless excluded (FR-018). |
| F8 | `issue_activity(notification=True)` can subscribe the actor to the work item. | `apps/api/plane/bgtasks/notification_task.py` | Release edits by non-members use `notification=False`, or they would gain access (FR-019). |
| F9 | Project `PATCH` is allowed for workspace admins who are not project members, and its serializer is `"__all__"`. | `apps/api/plane/app/views/project/base.py` | `allow_in_releases` needs its own project-admin check (FR-011). |
| F10 | The notification list only returns `entity_name="issue"`. | `apps/api/plane/app/views/notification/base.py` | Must be extended for release notifications (R13). |
| F11 | `encrypt_data`/`decrypt_data` return `""` on failure and run PBKDF2 (100,000 rounds) on each call. | `apps/api/plane/license/utils/encryption.py` | An empty secret must fail closed, and decryption is memoised (R8). |
| F12 | `pinned_fetch` skips the address check for trusted hosts and turns `user:pass@` in URLs into Basic auth. | `apps/api/plane/utils/url_security.py` | R7. |
| F13 | One default Celery queue serves everything. | `apps/api/bin/docker-entrypoint-worker.sh` | A busy worker can delay publishing (R3). |
| F14 | `S3Storage.upload_file` has a mutable default `extra_args`. | `apps/api/plane/settings/storage.py` | Always pass `extra_args={}` explicitly. |
| F15 | There is no feature flag system. `IS_SELF_MANAGED` is a constant and `InstanceConfiguration` holds instance settings. | `apps/api/plane/settings/common.py`, `apps/api/plane/license/` | R14. |
| F16 | `RequestLoggerMiddleware` logs the full path with its query string. | `apps/api/plane/middleware/logger.py` | Codes and tokens go in headers or bodies, except where a link requires otherwise (R7, R11). |

## R1. Where the code lives

- **Decision**: Models in `plane.db`; rules in a new `apps/api/plane/utils/releases/` package; thin views in the existing `app`, `space` and `api` Django apps; web UI in `apps/web`, public pages in `apps/space`, and the widget in a new package `packages/changelog-widget`.
- **Rationale**: Four surfaces (app, public site, widget, public API) and the publisher must apply the same rules. Writing them once is the only practical way to meet FR-005 and FR-086. The widget needs its own bundle with no React or Plane dependencies.
- **Alternatives**: A new Django app (extra migration graph and lockfile entry, no benefit); rules in serializers and views (would be repeated for each surface); building the widget inside `apps/space` (its build only produces app chunks).

## R2. State changes and the approval rule

- **Decision**: One function per transition in `lifecycle.py`. Each opens a transaction, takes `select_for_update()` on the `Release` row, re-reads roles and settings, checks the source status, writes the change and its activity row, and queues work with `transaction.on_commit`. Every content edit takes the same lock.
- **Decision**: `content_hash` is the SHA-256 of the canonical rendered content (text, order, audiences, image ids). The approver sends the hash they were shown; a mismatch returns 409 with the new content (FR-027).
- **Decision**: `ReleaseContributor` records who owned, edited, submitted or changed content in each review round. A round starts at creation, at restore, or when an approved or scheduled release returns to `draft`. A send-back keeps the round. Work-item note edits count as content changes for every release still following that note.
- **Rationale**: The lock gives "exactly one wins". Keeping the round across send-backs prevents an author from escaping FR-026 by having a colleague send the release back.
- **Alternatives**: Version numbers with optimistic retry (harder to reason about across items and sections); deriving contributors from activity (activity is for display and would become a security input).

## R3. Publishing on time, once

- **Decision**: A beat task `publish_due_releases` runs every `RELEASE_PUBLISH_BEAT_SECONDS`, default **15** (allowed 5–30). In addition, public reads run one indexed check for a due release in that workspace and, if found, call the same `publish_release()`.
- **Decision**: "Due" is evaluated with the database clock. `publish_release()` locks the row with `skip_locked`, repeats the entitlement check (FR-038), creates the publication and commits. It makes no network calls.
- **Decision**: Side effects use an outbox. `ReleaseDelivery` rows are created in the publishing transaction with a unique key per release and target. Tasks claim a row before sending, and a sweeper queues any row left pending.
- **Rationale**: 15 s for the beat plus 30 s for shared caching leaves 15 s of margin inside 60 s. The read-time check covers F13, since a long export could otherwise hold up every worker. No single mechanism can cause an early publication because both use the same check.
- **Email semantics**: An email row is claimed before SMTP. If the process dies mid-send the row is not retried, because FR-067 says "at most one". Refusals before acceptance are retried.
- **Alternatives**: Celery `eta` tasks (lost or duplicated on restarts, and must be revoked on every reschedule); a dedicated queue (needs changes to every deployment, including ones outside this repository); computing visibility from time alone (skips FR-038).

## R4. Public pages: rendering and preview

- **Decision**: Add server-rendered routes `/:workspaceSlug/changelog`, `/:workspaceSlug/changelog/:versionSlug` and `/:workspaceSlug/changelog/feed.xml`. Move `InstanceProvider` out of `AppProviders` into a pathless layout around the existing routes; changelog routes are its siblings (F1).
- **Decision**: Server code reads `API_BASE_URL` at runtime through `import { env } from "node:process"` in a `*.server.ts` module, which the Vite `process.env` replacement does not touch. It falls back to `VITE_API_BASE_URL`, then `http://api:8000`. The compose files and the all-in-one supervisor config set it, using the name the live server already uses.
- **Decision**: The server render only ever contains public published content and never forwards cookies. After hydration, the browser asks a separate preview endpoint with credentials and merges what it returns. A missing release renders as HTTP 404 with the same preview check mounted.
- **Rationale**: Personal content never passes through anything shareable, so visiting order cannot matter (FR-056, FR-064). The 404 is identical for "unknown" and "unpublished" (FR-036).
- **Caching**: `Cache-Control: public, max-age=0, s-maxage=30` with no stale-while-revalidate. FR-046 is met without CDN purging, so self-managed and Cloud behave alike.
- **Search engines**: The root layout sets `noindex` everywhere. Published changelog pages opt out through a route `handle`; 404s, confirm and unsubscribe pages keep it.
- **Alternatives**: Forwarding the session to the server render (any proxy caching mistake would leak an embargoed release); client-only rendering (misses SC-012).

## R5. Caching in the API

- **Decision**: `ChangelogSettings.public_revision` increases in the same transaction as any change to what readers can see. Each request does one indexed query for the settings row (enabled, key, revision), then reads a Redis entry whose key contains the revision. Only the public view is stored.
- **Decision**: Reaction counts are cached separately for 30 s so they do not invalidate content. Identified, preview and error responses are `private, no-store` and never stored.
- **Rationale**: The key check happens before any cached content is touched, so an old widget key stops at once (FR-070). Content disappears on the next request. The stored copy lives until something changes, which meets SC-013 on quiet sites too.
- **Alternatives**: `cache_response` (F5); time-based expiry only (slow removal or poor hit rate); CDN caching of widget responses (an old key would keep working).

## R6. Published content and targeting

- **Decision**: `ReleasePublication` is an immutable row per revision. It stores `content` (sections and entries with their audiences) and a precomputed `public_content`. Public surfaces read `public_content` and never see the targeted parts.
- **Decision**: Visibility is a list of clauses, one for each targeted level (release, section, item). A reader needs at least one matching audience in every clause. A change widens visibility unless every old clause contains some new clause as a subset. This is exact for this kind of rule and covers moving an entry between sections.
- **Decision**: A section is shown only if it has a visible entry, and a release is public only if it has a public entry. Intros alone never make either appear.
- **Decision**: After publishing, three operations create a revision: metadata (name/version), restriction (hide/narrow) and **Update published notes**. The first two take effect at once and never carry pending wording along.
- **Alternatives**: Relational published tables (more joins for data that is only read whole); filtering at request time only (one missed filter leaks).

## R7. Images

- **Decision**: One pipeline, `ReleaseImage`, for uploads and links, with status `pending`, `ready` or `failed`. It starts when a note or intro is saved. The stored note keeps the author's reference; rendering replaces it with the copied image or its alternative text.
- **Decision**: File type comes from the leading bytes and header structure of PNG, JPEG, GIF and WebP, in a small module without a new dependency. The detected type is what gets stored and served. Uploads are read back from storage and checked the same way.
- **Decision**: Extend `url_security` with an optional per-address policy callback, applied to every resolved address on every hop. The existing `allowed_hosts` bypass is not used (F12). The policy, in order:
  1. Always refuse loopback, link-local, unspecified, multicast and transition addresses, known cloud metadata addresses, and the addresses of Plane's own database, cache, queue, storage and live services.
  2. Allow public addresses.
  3. Allow an internal address only if self-managed and the host or address is in both the workspace list and the instance list.
- **Decision**: URLs with embedded credentials are refused at every hop. No cookies, authorization or referrer are sent. `Accept-Encoding: identity`.
- **Decision**: The 30 s limit covers the whole copy: a deadline shared by all hops and the body read, backed by a Celery hard time limit.
- **Decision**: Blocked, unresolvable, refused and timed-out addresses share the reason "could not be reached" (SC-010). A response status is shown only for a final response from an allowed address.
- **Serving**: The image endpoint checks the current publication on each request, then redirects to a storage link valid for 30 s, with `no-store`. This removes images within 60 s of archiving, which the default one-hour links would not. Targeted and preview-code images use a signed token valid for up to 1 h, and the current entitlement is checked again on use.
- **Upload limit**: `RELEASE_IMAGE_MAX_BYTES` governs copying. Uploads also remain subject to the existing `FILE_SIZE_LIMIT` (5 MB by default).
- **Alternatives**: Pillow (new native dependency for a four-format check); streaming images through the API (occupies web workers); replacing links in the note itself (loses the address needed for retry and the log).

## R8. Keys, secrets and tokens

| Item | Format | Storage | Reason |
|---|---|---|---|
| Widget key | `pcw_` + 32 hex | Plain, unique | Public by design |
| Identity secret | `pcs_` + 64 hex | Encrypted with `encrypt_data` | Needed in full to verify HS256; shown once |
| Preview code | `pcv_` + 32 hex | SHA-256 | Never needed again |
| Email confirmation | 32 random bytes | SHA-256, 48 h, single use | |
| Unsubscribe | 32 random bytes | Plain, per subscriber | Goes in every email and must not expire; a `SECRET_KEY`-signed value would die on key rotation |

- **Decision**: Verify identity tokens with PyJWT (already a dependency), `algorithms=["HS256"]`, required claims `sub`, `iat`, `exp`, `aud`. `aud` is the workspace slug. Reject when `exp - iat` exceeds 24 h or `iat` is more than 60 s ahead.
- **Decision**: If the secret is missing or cannot be decrypted, every token is invalid. The decrypted value is memoised in process, keyed by ciphertext (F11).

## R9. Widget

- **Decision**: `packages/changelog-widget` is plain TypeScript built by tsdown to one IIFE file, rendered in a Shadow DOM. An `apps/space` resource route serves it at `/changelog-widget.js`, filling in the API address.
- **Decision**: A small middleware answers CORS for `/api/public/changelog/<slug>/widget/` with `Access-Control-Allow-Origin: *` and no credentials. `CORS_URLS_REGEX` excludes that prefix from the global rule. Widget views set `authentication_classes = []`, so a Plane session is never read (FR-057).
- **Decision**: All calls have a 5 s timeout and every entry point catches errors. Nothing runs before the page is idle.
- **Decision**: The preview code box appears only when the page URL ends in `#plane-changelog-preview`, or through `PlaneChangelog.preview(code)`. End users never see it.
- **Alternatives**: An iframe (no host theming, awkward sizing, third-party cookie questions); React (size).

## R10. Safe HTML

- **Decision**: A dedicated nh3 allowlist for reader-facing HTML: paragraphs, line breaks, basic marks, lists, quotes, code, `h3`/`h4`, links and resolved images. No `class`, `style`, `id` or `data-*`. Links allow `http`, `https`, `mailto` and get `rel="nofollow noopener noreferrer"`. The result is stored in the publication, so all surfaces share one output.
- **Rationale**: The editor sanitizer (`validate_html_content`) permits `style`, `class`, `id` and custom nodes, which could restyle the public page or a customer's app.
- **Feed**: Django's `Rss201rev2Feed`, which escapes content. Control characters are stripped first because the generator raises on them.

## R11. Email subscriptions

- **Decision**: The subscribe endpoint always queues one task and returns the same 202, so neither the response nor its timing reveals anything. The task sends a confirmation only to unconfirmed addresses.
- **Decision**: Confirmation and unsubscribe links open a page with a button that sends a POST, so scanners that open links change nothing. Emails also carry `List-Unsubscribe` and `List-Unsubscribe-Post` (RFC 8058). GET never unsubscribes.
- **Decision**: Opens are counted by a pixel that identifies only the release.

## R12. Rate limits

- **Decision**: New throttles in `apps/api/plane/throttles/changelog.py`. Public reads have no per-IP limit (F3) because they are served from cache. Subscribe: 5/h per IP, 3/day per address, 200/h per changelog. Reactions: 60/min per IP. Feedback: 10/h per reader and 100/h per changelog. Counters: 60/min per IP. Failed preview codes: 20/h per IP.
- **Rationale**: The per-address and per-changelog limits still hold if a client forges `X-Forwarded-For` while `NUM_PROXIES` is unset.

## R13. Notifications

- **Decision**: Reuse `Notification` with `entity_name="release"`. The list endpoint includes them outside the assigned/created/subscribed filters, and the web card gets a release variant. In-app only; the spec does not ask for email.

## R14. Feature flag and "turned off"

- **Decision**: `releases_enabled(workspace)` combines the instance setting `ENABLE_RELEASES` (default `1`) with, on Cloud only, `RELEASES_WORKSPACE_ALLOWLIST` (`*` at GA). All views and tasks call it, and disabled surfaces return 404.
- **Decision**: Turning the changelog or Releases off moves scheduled releases back to `approved` (if they were approved) or `draft`, sets `held_reason` and notifies the owner. The changelog switch does this in its own transaction. The instance switch does it in the configuration view, and the beat task repeats it as a safety net. Turning it on again finds nothing scheduled, so nothing overdue can go out.
- **Alternatives**: Leaving them `scheduled` and skipping them (they would publish when switched back on).

## R15. Addresses

- **Decision**: The address is the slugified version (`3.8.0` → `3-8-0`). If taken or reserved it becomes `name-version`, then gets a numeric suffix. Addresses are assigned at first publication and compared only with addresses already published, so a suffix never hints at a hidden release. `ReleaseSlug` keeps old addresses for redirects and never reuses them.
- **Decision**: Before publication, a release has a non-unique provisional address that works only in member previews. Links from the app add `?preview=<release id>` to tell duplicates apart.
- **Reserved**: `feed`, `feed-xml`, `confirm`, `unsubscribe`.

## R16. Counting usage

- **Decision**: `ReleaseMetricDaily` holds daily totals per workspace, release and event. A small beacon counts page views and widget opens, since cached pages never reach the API. `telemetry_metrics.py` pushes instance totals only. No reader ids or text are stored.
- **Limit**: Feed fetches answered by a shared cache are not counted, so that number is a lower bound.

## R17. Time zones

- **Decision**: Store `scheduled_at` in UTC and the chosen IANA zone. Interpret local times with `zoneinfo`: reject a time that does not survive a round trip through UTC (gap) and use `fold=0` for repeated times. The response includes the offset.

## Resolved unknowns

No NEEDS CLARIFICATION items remain. For the product owner to confirm later: rate limits (R12), RSS 2.0 as the feed format (R10), and search indexing of published pages (R4).
