# Research: Releases & Public Changelog

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Every decision below was made without stakeholder input, from the specification and the code in this repository. Paths are relative to the repository root. No `NEEDS CLARIFICATION` items remain; points that still need a human are in [Open points](#open-points).

## R1. Where the Release note is stored

- **Decision**: A separate model, `IssueReleaseNote` (one per work item), not a column on `Issue`. It is read and written only through new, dedicated endpoints.
- **Rationale**: `plane/space/serializer/issue.py` and `plane/space/serializer/intake.py` serialize `Issue` with `fields = "__all__"`, and so do the app and `api/v1` serializers and the `issue` webhook. A new `Issue` column would appear on public project boards and in webhooks at once, breaking FR-016 and FR-032. A separate table is private by default. It also keeps issue lists the same size.
- **Alternatives considered**: A column plus an exclusion in every serializer (one missed serializer leaks). `Description` model (has no link to an issue and no revision number).

## R2. Images inside Release notes

- **Decision**: Images uploaded into a note use a new `FileAsset` entity type, `ISSUE_RELEASE_NOTE`, bound to the work item and its project. It is accepted by the project-scoped asset endpoint and refused by the workspace-scoped one. Release editors who are not project members upload and view through endpoints under the release.
- **Rationale**: The public board endpoint (`plane/space/views/asset.py`) serves `ISSUE_DESCRIPTION` and `COMMENT_DESCRIPTION` assets to anonymous callers, so reusing `ISSUE_DESCRIPTION` would make unpublished note images public on projects with a board. A new type is outside that allow-list. Binding to the work item lets a second release reuse the note (FR-042).
- **Alternatives considered**: `ISSUE_DESCRIPTION` (leak above). An asset with no project: `FileAsset.is_project_accessible_to` returns `True` for those, so Guests could read it.

## R3. Storage of copied and published images

- **Decision**: `ChangelogImage` rows with their own storage key (`changelog/<workspace>/<uuid>`), not `FileAsset` rows. Uploads for section introductions and the changelog logo use the same table.
- **Rationale**: The generic asset endpoints accept every value in `EntityTypeContext` and let any workspace role, including Guest, fetch an asset by id. A separate table means those endpoints cannot reach these objects.
- **Alternatives considered**: New `FileAsset` types with special cases in seven endpoints (easy to miss one).

## R4. Fetching image links safely

- **Decision**: Reuse `pinned_fetch_following_redirects` and `read_capped_body` from `plane/utils/url_security.py`, adding an optional `address_policy` callable that is checked for each resolved address on every hop. Existing callers do not pass it and keep today's behaviour. The new policy lives in `plane/utils/release_image_policy.py`:
  1. **Never allowed, even if listed**: loopback, link-local, unspecified, multicast, cloud metadata addresses (including `fd00:ec2::254`, `100.100.100.200` and `168.63.129.16`), the worker's own addresses, and the resolved addresses of the configured database, Redis, RabbitMQ and object-storage hosts. IPv4 embedded in IPv6 is unwrapped first.
  2. **Allowed**: addresses for which `is_blocked_ip` is false.
  3. **Allowed if permitted**: other addresses, only when the hostname or address matches an entry that the instance admin listed *and* the workspace admin enabled.
- Only `http` and `https`, no credentials in the URL, ports 80 and 443 unless a permitted entry names a port, at most 5 redirects, at most 30 seconds in total.
- **Rationale**: The existing `allowed_hosts` option skips the address check altogether, and `allowed_ips` would let an operator range cover loopback. The spec forbids reusing them unchanged. IP pinning already prevents DNS rebinding.
- **Log reasons**: A name that does not resolve and an address that is refused give the *same* reason, `address_not_available`. Otherwise the log would reveal which internal names exist (FR-041, SC-010). A status code is stored only when the final host was public.
- **Alternatives considered**: A separate egress proxy (better isolation, but new infrastructure for self-managed users). `WEBHOOK_ALLOWED_*` settings (different purpose, weaker checks).

## R5. Deciding what is an image

- **Decision**: Check the leading bytes for PNG, JPEG, GIF and WebP, ignore the reported type, and store and serve only the detected type. This applies to uploads too, because presigned uploads trust the browser's declared type.
- **Rationale**: Four signatures need no dependency. `S3Storage.generate_presigned_url` already pins the response type for allow-listed types and forces a download for anything else.
- **Alternatives considered**: Pillow (new native dependency, and decoding untrusted images adds risk).

## R6. Serving images

- **Decision**: Public HTML contains only Plane URLs: `/api/public/changelogs/<slug>/images/<id>/`. Each request re-checks that the changelog is on, the release is published and the image is in an entry the caller may see. It then redirects to a presigned storage URL valid for 60 seconds, as existing asset endpoints do. Targeted and preview images also need a signed `token` (Django `signing`), valid 1 hour for readers and 10 minutes for previews, bound to the image and to the audiences or user it was issued for.
- **Rationale**: Stored HTML stays free of storage addresses, and archiving takes effect at the next request. The default presign lifetime of 1 hour would outlive an archive, so 60 seconds is passed explicitly.
- **Note**: With external S3, the final bytes come from Plane's own bucket host. This is treated as "Plane's address" in FR-037.
- **Alternatives considered**: Streaming through Django (10 MB responses would occupy API workers). Public bucket objects (cannot be withdrawn in 60 seconds).

## R7. Publishing on time

- **Decision**: One idempotent service, `publish_release()`, with three triggers:
  1. "Publish now" in the app.
  2. A Celery beat entry every 10 seconds that publishes due releases.
  3. **Publish on read**: public endpoints first check whether the workspace has a due release and, if so, publish it before answering.
- The service locks the release row, returns if it is already `published`, compares `publish_at` with the *database* clock, re-checks approval (FR-028), writes the published version and increments the changelog's `content_revision`, all in one transaction. It does no network calls.
- **Rationale**: Existing beat jobs run every 5 minutes, and all tasks share one Celery queue, so a backlog of image copies or emails could delay publishing beyond 60 seconds. Publish on read removes the queue from the guarantee: whoever looks after 09:00 sees the release. Using the database clock avoids skew between servers.
- **Alternatives considered**: Celery `eta` tasks (lost or duplicated on broker restarts, and stale after rescheduling). A dedicated queue (needs changes to every deployment type, and self-managed users would miss it). Treating "scheduled and due" as published at read time without a transition (skips the approval check and side effects).

## R8. Exactly one email and one webhook event

- **Decision**: Publishing sets `announce_email` and `announce_webhook` to `pending` in the same transaction. A dispatcher, run on commit and swept every minute by beat, does the work. Emails go through `ChangelogEmailDelivery`, unique on (release, subscriber); a row is claimed as `sending` before the SMTP call. A definite SMTP rejection may be retried, but a row left in `sending` by a crash is not.
- The webhook uses the existing `webhook_send_task`. Its HTTP retries repeat the same event, and `data.event_id` is the same each time so receivers can de-duplicate.
- **Rationale**: "On commit" alone loses the announcement if the broker is down. SMTP has no exactly-once delivery, so the plan prefers a rare missed email over a duplicate (FR-034, FR-052).
- **Alternatives considered**: Retry on any failure (duplicates after timeouts).

## R9. Shared copies and freshness

- **Decision**:

  | Response | `Cache-Control` |
  |---|---|
  | Hosted page, release page, feed, and the public JSON behind them | `public, max-age=0, s-maxage=20` plus `ETag` |
  | Widget entries, any caller | `private, no-cache` plus `ETag` for anonymous callers, `private, no-store` for identified or preview callers |
  | Page previews, reader actions, all in-app endpoints | `private, no-store` |
  | Untargeted public image redirect | `public, max-age=20` |
  | Targeted or preview image redirect | `private, no-store` |

  No `stale-while-revalidate` anywhere. `max-age` is constant and never derived from a schedule, because a shorter value would hint at an embargoed release.
- Rendered content is kept in Redis under `changelog:<workspace_id>:<content_revision>`. Every publish, edit, archive or settings change increments the revision, so a change is visible at the next origin read. The blob contains targeting rules and is filtered per reader in the API; it is never sent out whole. Reaction counts are cached separately for 20 seconds.
- **Rationale**: The worst case is 20 seconds of shared cache plus the origin read, well inside 60 seconds (FR-050). Anonymous and identified readers use the same Redis blob, which meets SC-008 without sharing responses between readers.
- **Why the widget is not cached at the edge**: FR-057 says a regenerated widget key stops working immediately. A shared copy would keep answering the old key.
- **Alternatives considered**: The PRD's 5-minute shared cache (rejected in spec D3). `plane/utils/cache.py` (keys on the full path and clears with a Redis `KEYS` scan).

## R10. Hosted page and previews at the same address

- **Decision**: The server-rendered document contains only published, untargeted content, whoever asks. After it loads, the page makes a separate signed-in request for previews and merges unpublished releases in place with the ribbon. An unknown or unpublished address renders the same 404 document for everyone; the browser then makes the same preview request.
- **Rationale**: If the document never varies, no cache can leak a preview (FR-049). It also stays shareable, which SC-007 needs.
- **Alternatives considered**: Varying the document on `Cookie` (one misconfigured cache leaks a draft).

## R11. Making the Space app render on the server

- **Decision**: Two changes to `apps/space`:
  1. Move `InstanceProvider` from `app/providers.tsx` into a layout route around the existing routes. The changelog routes use only the theme, translation and toast providers.
  2. Read the API address for server loaders at run time from `API_BASE_URL` (via `node:process`, in a `.server.ts` file), and set it in the compose, swarm and all-in-one deployments.
- **Rationale**: `InstanceProvider` shows a spinner until a browser request completes, so today's server HTML has no content. `vite.config.ts` also replaces `process.env` at build time with `VITE_API_BASE_URL`, which is empty in self-managed images, so a server-side `fetch` has no host. Without both fixes the page and feed cannot work on self-managed instances. The CLI compose file already uses the name `API_BASE_URL` for the live server.
- **Alternatives considered**: Rendering HTML from Django (a second front-end stack). Client-side rendering only (misses the 200 ms goal and cannot serve the feed).

## R12. Widget delivery

- **Decision**: A new package, `packages/changelog-widget`: plain TypeScript, no React, one self-contained script built with `tsdown`, rendering in a Shadow DOM. Space serves it at `/changelog/widget.js` through a resource route. It loads `async`, fetches when the browser is idle, uses `credentials: "omit"`, and catches all its own errors.
- **Rationale**: It runs in other companies' pages, so it must be small, isolated from their styles, and unable to break them (FR-058, FR-023). Shipping it with Space needs no new deployment.
- **Alternatives considered**: An iframe (stronger isolation, but badge and sizing need messaging, and embedding Space pages in arbitrary sites weakens its framing rules). A React bundle (much larger).

## R13. Cross-origin access for the widget

- **Decision**: Exclude `/api/public/changelogs/<slug>/widget/` from `django-cors-headers` with `CORS_URLS_REGEX`. The widget views answer `OPTIONS` themselves with `Access-Control-Allow-Origin: *` and never send `Access-Control-Allow-Credentials`. They set `authentication_classes = []`.
- **Rationale**: The middleware answers preflight requests before the view runs and adds the credentials header on instances with configured origins. With no session authentication and a wildcard origin, a browser cannot use a visitor's Plane sign-in here (FR-048). All other endpoints keep the current origin list.
- **Alternatives considered**: Adding customer origins to `CORS_ALLOWED_ORIGINS` (would open the whole API to them with credentials).

## R14. Reader identity

- **Decision**: A JWT signed with HS256 by the customer's server using the identity signing secret (`pcs_` + 64 hex characters). `PyJWT` is already a dependency. The algorithm is fixed in code. Required claims: `sub`, `aud` (the workspace slug), `iat`, `exp`; optional: `email`, `name`, `audiences`. Rejected if `exp - iat` or `exp - now` is over 24 hours. Sent in the `X-Changelog-Identity` header.
- The secret is stored with `encrypt_data` from `plane/license/utils/encryption.py`. That helper returns an empty string on failure, so an empty result must be treated as "no secret" and every identity rejected. An empty key must never reach the verifier.
- **Alternatives considered**: A bespoke HMAC format (every customer would need custom code).

## R15. Preview pass

- **Decision**: A random token (`pcp_` + 64 hex), stored only as a SHA-256 hash, with release, creator, expiry (24 hours at most) and revocation time. Sent in `X-Changelog-Preview`. Each use re-checks that the creator is still an active Member or Admin.
- A pass reveals the release as the current widget reader would see it, so targeted parts still need a matching identity.
- **Alternatives considered**: A signed token (cannot be revoked without a table).

## R16. Targeting and "more readers"

- **Decision**: Targeting is a list of clauses, one per targeted level (release, section, item). A reader must match every clause; an audience that no longer resolves matches nobody. A change **broadens** visibility unless every old clause contains some new clause as a subset.
- **Rationale**: This test is exact for "any of" within a level and "all of" across levels. One function then covers audience edits, moving items between sections, and removing targeting (FR-027, FR-029, edge case "Item moved out of a targeted section").
- Public output drops sections with nothing visible left in them, and releases with nothing visible at all, so an empty heading cannot hint at targeted content (FR-045).

## R17. Public addresses

- **Decision**: The address is the slugified name, with the version added if the name does not already contain it (`Web 3.8.0` → `web-3-8-0`). `ReleaseSlug` reserves addresses per workspace when a release is first published and after each rename. All earlier ones redirect to the current one. Unpublished releases have a calculated address that is not reserved.
- **Rationale**: Reserving earlier would add a suffix such as `-2` to another release's address and hint that an unpublished one exists.

## R18. Work-item identifiers in public text

- **Decision**: Public HTML is rebuilt with a strict allow-list: no classes, styles, ids, mentions or embeds. Links into the workspace are reduced to their text. If the text itself still contains an identifier that matches an existing work item in the workspace, submitting, scheduling, publishing or editing a published note is refused with a list of the matches.
- **Rationale**: FR-023 forbids identifiers in public output. Removing them silently could change the meaning of a sentence, and a match against real work items avoids false alarms such as `UTF-8`.
- **Alternatives considered**: `validate_html_content` for public output (it allows `style`, `class`, `id` and form inputs).

## R19. Feedback and public boards

- **Decision**: Feedback creates a triage work item and an `IntakeIssue` with `source = "CHANGELOG"`. The verified email goes in `source_email` and the name in `extra`, never in the title or description. Text is escaped. The public Intake list excludes this source, and the space `IntakeIssueSerializer` changes from `"__all__"` to an explicit field list.
- For targeted content the title is `Feedback on a targeted changelog entry` and the details go in `extra`. Accepted Intake items can appear on a public board, and the normal title would reveal the targeted release there (FR-062 over the FR-065 title format).

## R20. Rollout switch

- **Decision**: Instance configuration key `ENABLE_RELEASES` (default `1`), shown in the admin app, plus a per-workspace flag `is_rollout_enabled` that applies only when `settings.IS_SELF_MANAGED` is false. The flag is changed with a management command. One helper, `releases_enabled(workspace)`, is used by every endpoint and task.
- While the switch is off, the beat task marks due schedules as lapsed. A lapsed schedule is not published until an owner or editor confirms it again.
- **Alternatives considered**: A generic feature-flag system (nothing else needs one yet).

## R21. Rate limits

- **Decision**: New throttles in `plane/throttles/changelog.py`. Every public view names its throttles explicitly.

  | Action | Per client address | Extra limit |
  |---|---|---|
  | Public and widget reads | 120/minute | - |
  | Subscribe | 5/hour | 3 confirmation emails per address per day; 500 per workspace per day |
  | Reactions | 30/minute | - |
  | Feedback | 10/hour | 10/hour per identified reader; 200 per workspace per day |

- **Rationale**: The project default is 30 anonymous requests a minute per address. All server-rendered pages come from the Space server's one address, so the default would block the changelog. Space therefore forwards `X-Forwarded-For`. With `NUM_PROXIES` unset, clients can forge that header, so the per-recipient and per-workspace limits do not depend on it.

## R22. Tokens in links

- **Decision**: Confirmation and unsubscribe links open a Space page with the token in the URL fragment (`#token=`), and the reader presses one button that sends it in a `POST` body. Emails also carry `List-Unsubscribe` and `List-Unsubscribe-Post` headers for one-click unsubscribe in mail apps. `RequestLoggerMiddleware` logs full paths, so it will redact `token` parameters and unsubscribe tokens on changelog routes.
- **Rationale**: Scanners follow links but do not press buttons (FR-053). Fragments never reach server logs.

## R23. Work-item activity

- **Decision**: A note change adds an `IssueActivity` with `field = "release_note"` and no old or new text, written directly by the note service with the editor as actor.
- **Rationale**: `issue_activity` in `plane/bgtasks/issue_activities_task.py` looks up fields that belong to `Issue` and can trigger notifications containing the values. Unpublished text should not be copied there.

## R24. Usage measurement

- **Decision**: Counters in Redis, rolled up hourly into `ChangelogMetricDaily` (workspace, date, metric, count), and totals added to `plane/license/bgtasks/telemetry_metrics.py`, which already respects the telemetry opt-out. Speed is taken from the existing request log's `duration_ms` and edge metrics. No content, reader ids or emails are recorded.
- The PRD is not in this repository, so the metric list in [data-model.md](./data-model.md#changelogmetricdaily) is derived from the success criteria.

## R25. Front-end testing

- **Decision**: Put logic that can go wrong (widget client, unread count, version parsing, preview merging, paste parsing) in packages with `vitest`. `apps/web` and `apps/space` have no unit test runner, so their components are covered by the scenarios in [quickstart.md](./quickstart.md).
- **Rationale**: `AGENTS.md` asks for the existing test framework per package. Adding runners to two apps is a separate decision.

## Open points

| # | Point | Used in this plan | Who should confirm |
|---|---|---|---|
| O1 | Departures D1 to D12 in the spec | As written in the spec | PM and engineering lead, before 2027-01-12 |
| O2 | SC-007 (150 ms at the edge) for widget reads, which R9 does not cache at the edge | Fast origin reads from Redis; measure in the Cloud beta. If distant regions miss the target, check the key at the edge | Engineering lead |
| O3 | PRD §11 metrics | Derived from success criteria (R24) | PM |
| O4 | Search engines: Space sends `noindex, nofollow` on every page | Unchanged for the changelog, as no requirement covers it | PM |
| O5 | Plane's subscriber emails are in English, like all existing Plane emails | FR-071 applied to the web app, Space and the widget only | PM |
| O6 | A note containing a real work-item identifier blocks publishing (R18) | Blocked, with the matches listed | PM |
