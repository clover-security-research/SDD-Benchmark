# Research: Releases & Public Changelog

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading this repository. Paths are relative to the repository root. No NEEDS CLARIFICATION items remain. Decisions taken because nobody was available to answer are marked **(assumed)** and are listed again in [§ Assumed decisions](#assumed-decisions-to-confirm).

## R1. Where the code lives

- **Decision**: Models go in `apps/api/plane/db/models/release.py` and `changelog.py`. HTTP layers go in the three existing surfaces: `plane/app` (web app, session), `plane/api` (API key, `/api/v1/`) and `plane/space` (public, `/api/public/`). All rules live in one package, `plane/utils/releases/`, called by all three. Views only parse, call and serialize.
- **Rationale**: FR-006 requires identical rules in the app and the automation API. The repo has separate serializers and views per surface, so rules placed in views would drift. `plane/utils/` already holds packages such as `exporters/` and `permissions/`.
- **Alternatives**: A new Django app `plane.releases`: no precedent for feature apps, and it needs its own migration graph and lockfile entry. Rules in model `save()`: cannot see the actor, and `QuerySet.update()` bypasses them.

## R2. Work-item Release note storage

- **Decision**: Separate one-to-one model `IssueReleaseNote`, with its own endpoints. No new column on `Issue`.
- **Rationale**: `Issue` is serialized with `fields = "__all__"`-style serializers, copied into versions, exported, sent in issue webhooks and shown on published boards. A new column would leak into those (FR-019). A separate model is private by default.
- **Work-item activity**: Add `release_note` to `ISSUE_ACTIVITY_MAPPER` in `issue_activities_task.py`. Record actor, time and field, **without the text**. Before and after text is kept in the release's activity feed. No `model_activity` call, so issue webhooks do not carry the note.
- **Alternatives**: `Issue.release_note_html` with exclusions in every serializer: one missed serializer is a leak.

## R3. Which work items a user may add or see in a release (FR-012 to FR-016)

- **Decision**: One queryset function, `available_issues(user, workspace)`, returns the items available to an active workspace Member or Admin. An item is available when any of these is true:
  1. The user is an active project member, and either has a role above Guest, or `guest_view_all_features` is on, or created the item (the existing rule in `issue_hidden_from_guest` and `search/issue.py`).
  2. The project is one the user may join without an invitation. `UserProjectInvitationsViewset.create` lets Members join public projects (`network=2`) and **workspace Admins join any project**, so this covers public projects for Members and all projects for Admins.
  3. The project has "Available to releases" on.
- Someone who is currently a *restricted guest* in a project is judged by rules 1 and 3 only, not 2 **(assumed)**, because a project admin has deliberately limited them. This does not apply to workspace Admins, whom the existing join rule already lets in anywhere.
- Archived projects, drafts and triage items cannot be added (`Issue.issue_objects`). A completed item that is auto-archived later stays in its release.
- Not found and not available come from the same query and go into the same list, so wording, status and query path are identical (FR-014).
- **Rationale**: Access is evaluated on each read, so losing access or turning the project setting off takes effect at once.
- **Project setting**: `ProjectReleaseSetting` with its own endpoint, not a `Project` column. `ProjectViewSet.partial_update` accepts workspace admins who are not in the project, and project serializers would expose the column. The new endpoint uses `allow_permission([ROLE.ADMIN])` at project level.

## R4. Copy, draft and suggestion model for notes (FR-020 to FR-023)

- **Decision**: `ReleaseItem.note_source` is one of `live`, `copied`, `confirmed_draft`, `release_only`.
  - `live` (before the first submission): text comes from `IssueReleaseNote`, or a draft computed at read time from the title and first paragraph.
  - On submit, or on publish or schedule without review, every `live` item is frozen into `ReleaseItem.note_html` with the source note's `revision`.
  - After freezing, a higher source revision with different text is shown as a suggestion. Accepting copies it. Dismissing records the revision.
  - A release that returns to `draft` stays frozen **(assumed)**. Unfreezing would let work-item edits flow in, against FR-023. Items added later are `live` until the next freeze.
  - `release_only` is a note written by an editor who cannot see the item (FR-022). It is stored on the release only and never written to the work item, because FR-021 allows that only for available items.
- Drafts are plain text, HTML-escaped, and never returned to a viewer without access. Once someone with access confirms a draft, it becomes the release's own text, and reviewers must be able to read it.

## R5. Review integrity (FR-037 to FR-044)

- **Decision**:
  - `ReleaseContributor` is an append-only table of (release, user, reason: `owner`, `editor`, `submitted`, `changed`). Any row makes the user ineligible to approve. Rows survive ownership transfer and editor removal.
  - `Release.content_revision` increases on every reader-visible change. Approve requires the revision that the approver was shown and returns `409 content_changed` when it differs, so nobody approves text they did not see.
  - Approval is refused while an image copy is still pending (`409 images_pending`), because the reviewed result would change.
  - Approval stores a frozen copy of the content (`ReleaseApproval.content`). "Changes since approval" is a diff against it.
- Writing a note on the work item does not by itself make someone a contributor to the release **(assumed)**. A different person must still submit that text, so two people are always involved.

## R6. Detecting a wider audience (FR-043, FR-050)

- **Decision**: After each mutation, compute the effective rule `(release, section, item)` for every entry and compare it with the previous one. Each level is either untargeted or a set of audience ids. A change is *widening* unless, at every level, the old value was untargeted or the new set is a subset of the old set. New entries always count as widening. Anything not provably narrower counts as widening.
- **Rationale**: Comparing only the edited field misses the case where an item is **moved** from an `enterprise` section to a public one. FR-043 lets moves keep approval, but not when someone new could see the content.
- **Fail closed**: Each level has an explicit `is_targeted` flag. A targeted level with no remaining audiences is visible to nobody. Without the flag, a deleted audience would leave an empty list that reads as "public".

## R7. Publishing on time, exactly once (FR-045 to FR-049)

- **Decision**: A Celery beat entry runs `release_publish_task.publish_due_releases` every 10 seconds with `expires=10`. It selects `status=scheduled AND scheduled_at <= now()` and calls `publish_release(release_id)` for each. That one service function also serves "Publish now". In a single database transaction it:
  1. locks the workspace's `ChangelogSettings` row, then the `Release` row (`select_for_update`)
  2. returns quietly if already published, and re-reads status and `scheduled_at` so that an unschedule or reschedule wins
  3. re-checks all conditions (FR-047). On failure it holds the release and notifies the owner
  4. writes the snapshot, sets the status, increments `public_revision` and adds the activity entries
- Email and webhook fan-out starts in `transaction.on_commit`. The same 10-second tick picks up publications whose fan-out has not finished, so a crash after commit loses nothing.
- **No network I/O in the transaction**: images were copied while editing.
- **Queue isolation**: The repo has one worker on the default queue, shared with exports and email. The publish task is routed to a `releases` queue. `docker-entrypoint-worker.sh` consumes `celery,releases`, so every install works. The shipped compose and AIO files add a small second worker (`docker-entrypoint-release-worker.sh`, `-Q releases`), so a long export cannot delay a launch.
- **Time budget**: at most 10 s for the tick, about 5 s to run and 15 s of shared cache on the page, so about 30 s against the 60 s limit.
- **Alternatives**: `crontab(minute="*")` uses up the whole 60 s. Celery `eta` tasks are lost or duplicated when RabbitMQ or a worker restarts, and cannot be cancelled reliably. Computing visibility from `scheduled_at` at read time skips the FR-047 re-check.

## R8. Snapshot shape

- **Decision**: Relational snapshot: `ReleasePublication`, `PublicationSection`, `PublicationEntry`, `PublicationImage`. Audience rules are stored per level as `uuid[]` columns plus `is_targeted` flags. Every public surface reads only these tables.
- **Rationale**: Reactions and feedback need stable entry ids. The widget needs "latest 20 this reader may see" in SQL, and Postgres array overlap (`&&`) does that. Snapshot rows hold no work-item id, identifier or project (FR-026). The link needed for corrections is kept on `ReleaseItem.publication_entry`.
- **One projection function**: `visible_content(publications, audience_ids)` is the only code that decides visibility. The page, feed, email, webhook and anonymous widget all call it with an empty audience set.
- **No hints (FR-057)**: Empty sections are dropped. Counts are computed after filtering. A public `updated` time changes only when the *public* projection changes. Internal revisions never appear in responses, and ETags are hashes of the response body.

## R9. Public addresses without leaks (FR-008, FR-053, FR-056)

- **Decision**: `{slugified-name-version}-{8 random base32 characters}`, for example `web-3-8-0-k7m2q9xd`. The suffix is **always** present and stays fixed for the life of the release. Renaming before publishing just replaces the slug. Renaming after publishing adds a `ReleaseSlugHistory` row that redirects.
- **Rationale**: Adding `-2` only on collision would reveal that a hidden or targeted release holds the first name.
- Redirects apply only to published releases with public content. Everything else returns the same 404 body and headers.
- `feed.xml` cannot collide, because every release slug ends in the suffix.

## R10. Caching (FR-060, FR-061, SC-008, SC-009)

- **Decision**: Separate anonymous and per-reader content by **endpoint**, not by `Vary`:

| Content | Endpoint style | `Cache-Control` |
|---|---|---|
| Page and feed on Space, anonymous | `GET` | `public, max-age=0, s-maxage=15` |
| Anonymous widget entries | `GET` | `public, no-cache` with a body-hash `ETag` |
| Identified widget, all previews, all writes, all 404s | `POST` for the widget, separate `GET` for page preview | `private, no-store` |

- The API builds each anonymous body once per `(workspace, public_revision, view)` and keeps it in Redis. The revision is read from the primary database on every request, so publish, archive and edit take effect at the origin at once, without purging. Reaction counts are cached separately for 30 s.
- Anonymous widget responses always revalidate, so a regenerated widget key is rejected immediately (FR-070).
- No `stale-while-revalidate`: it would make the limit depend on traffic.
- These views do not opt in to the read replica (`use_read_replica` stays off), because lag would break the time limits.
- **Alternatives**: One URL with `Vary: Cookie` or `Vary: X-Identity`: many CDNs ignore `Vary`, and one mistake serves targeted content to the public.

## R11. Preview (FR-058, FR-059)

- **Decision**: The Space server always renders the anonymous page and **never forwards cookies** to the API. In the browser, the page then calls `GET /api/public/changelog/{slug}/preview/` with the session cookie. Active Members and Admins get unpublished releases. Everyone else gets the standard 404, which the page ignores. The release route's 404 view makes the same attempt, so a member sees the preview at the release address.
- Preview content uses the per-viewer redaction of R3.
- **Widget preview**: A member creates a `WidgetPreviewSession` (hashed token, at most 1 hour) in Plane. Plane opens the staging app with the token in the URL **fragment**, which is never sent to servers. Membership and the feature switch are re-checked on each request. The dialog says that the staging app can read the previewed content.

## R12. Widget delivery (FR-067 to FR-077)

- **Decision**: A small loader script (new package `packages/changelog-widget`) draws the badge in a shadow root and opens an **iframe** served by Space at `/changelog-widget/frame/{widget_key}`. Loader and frame talk over `postMessage`, checking origin and source window on both sides.
- **Rationale**: Notes render in Space's origin, so they cannot touch the customer's page (FR-025) and page CSS cannot break them. The API is called only from Space's origin, which existing CORS settings allow. Opening CORS to every origin is not an option: `CORS_ALLOW_CREDENTIALS` is global here.
- Widget API views set `authentication_classes = []`, and the frame uses `credentials: "omit"`. The viewer's Plane session is never used (FR-059).
- The loader is `async`, starts when the page is idle, catches all errors and stays hidden if Space does not answer within 5 s.
- The loader is served at a stable URL by a Space resource route.
- **Alternatives**: Shadow DOM only: untrusted-ish HTML in the customer's origin and wide-open CORS. An npm SDK: customers would have to release to get fixes.

## R13. Reader identity (FR-068 to FR-070)

- **Decision**: JWT, HS256 only, through the existing `PyJWT` dependency with `algorithms=["HS256"]` and required `exp` and `sub`. `exp` must be in the future and at most 24 hours ahead. Tokens over 4 KB are rejected before parsing. Any failure means anonymous.
- The secret (`pcis_` plus 64 hexadecimal characters) must be readable by the server to verify HMACs, so it is **encrypted** with `plane/license/utils/encryption.py`, not hashed. It is shown once. Later responses give only the last four characters.
- `decrypt_data` returns `""` on failure. Verification must treat an empty secret as "no identity accepted", otherwise anyone could sign with an empty key.
- The secret is read from the database for each verification, so regeneration works at once.
- The token travels in the POST body. `RequestLoggerMiddleware` logs full URLs, so no token goes in a query string.

## R14. Copying linked images safely (FR-027 to FR-036)

- **Decision**: New `plane/utils/releases/image_fetch.py` on top of `plane/utils/url_security.py`, run by a Celery task with soft and hard time limits of 30 s and 35 s.
- The existing helper gives DNS pinning, per-hop validation and redirect handling. It is **not sufficient as is**:

| Gap in the existing helper | Needed change |
|---|---|
| `allowed_hosts` skips *every* IP check, including loopback and metadata | Never pass it. Add an `address_policy` callable to `resolve_and_validate` and pass it through `_fetch_validated_hop` |
| `allowed_ips` is checked before the block list, so an approved `0.0.0.0/0` would allow loopback | The policy checks a **never-allowed** list first: loopback, link-local, unspecified, multicast, known cloud-metadata addresses, and IPv4 addresses embedded in IPv6 |
| `user:pass@host` in a URL is sent as Basic auth, also after redirects | Refuse URLs with user information on every hop |
| `timeout` applies per hop and per read | One deadline for the whole operation, backed by the task time limit |
| Response bodies may be compressed | Send `Accept-Encoding: identity`. The size cap applies to decoded bytes |

- **Approved hosts**: The instance setting `RELEASE_IMAGE_ALLOWED_HOSTS` (host names or CIDR ranges) is edited in the admin app. Workspace admins choose a subset. The effective list is the intersection, computed at fetch time, so removing an instance approval takes effect at once. A host-name entry allows private addresses only when that exact name is contacted. When `settings.IS_SELF_MANAGED` is false the list is always empty.
- **Content check**: Add **Pillow** (not in `uv.lock` today). Open with `formats=["PNG", "JPEG", "GIF", "WEBP"]`, read dimensions from the header, refuse more than 40 megapixels per frame, 10,000 px per side or 200 frames, then `verify()`. The declared type is ignored.
- **Failure output**: Only the link, time, HTTP status and a reason category (`address_not_allowed`, `not_an_image`, `too_large`, `timeout`, `http_error`, `unreachable`, `invalid_link`). Exception text is not stored.
- **Uploads** go to a staging key by presigned POST. The task checks the bytes and writes them to a new final key. Otherwise the still-valid presigned POST could replace the object after the check.
- **Alternatives**: Hand-written header parsing: avoids a dependency, but four binary formats are easy to get wrong. Trusting `Content-Type`: excluded by FR-029.

## R15. Who may use and fetch an image

- **Decision**: `ReleaseImage` is its own model with its own storage object. It does not use `FileAsset`, whose generic endpoints serve assets by id under project rules.
- Reusing an image already in Plane (FR-035) copies the bytes after checking the same workspace and `FileAsset.is_project_accessible_to(user)`. The check runs when the reference is **written**, for each newly added reference, as the person adding it. A background job must not resolve ids with system rights, because an editor could then paste the id of an image in a secret project.
- **Public serving**: `PublicationImage.public_id` belongs to one entry. The endpoint checks that entry's visibility on each request, then redirects to a presigned URL valid for **30 seconds** (default elsewhere: 1 hour), with `no-store`. Archiving therefore takes effect within 30 s.
- **Targeted images**: `<img>` cannot send a token, so the identified response contains URLs with a signed parameter bound to the image, the reader's audience ids and the identity-secret version, valid for 5 minutes. The endpoint re-evaluates the entry's *current* rule against it, so narrowing, archiving or regenerating the secret stops access at once.

## R16. Safe public HTML (FR-025, FR-026)

- **Decision**: A strict `nh3` profile in `plane/utils/releases/public_html.py`: `p br strong em s u code pre ul ol li blockquote h3 h4 a`, with only `href` on `a`, schemes `http`, `https`, `mailto`, and `rel="noopener noreferrer nofollow"`. Image references are replaced by server-generated `<img>` tags. Mentions and embeds are removed. Control characters are removed because Django's feed generator raises on them.
- `validate_html_content` is for editor storage. It allows `style`, `class`, `id` and `input`, so it is not safe for a customer's page or an email.
- The profile runs when the snapshot is written, so all surfaces share the result. Names, versions and titles are plain text and escaped by each renderer. Accent color must match `#RRGGBB`. The "Back to product" link must be `http` or `https`.

## R17. Webhook (FR-051)

- **Decision**: New `Webhook.release` boolean, default false. A new dispatch function calls the existing `webhook_send_task`. It does not use `webhook_activity`.
- **Rationale**: `webhook_activity` filters only the events it knows, so an unknown event goes to **every** active webhook. It also adds the actor's details, which FR-051 and FR-026 exclude.
- `webhook_send_task` gets an optional `delivery_id`, so `X-Plane-Delivery` stays the same across retries, and an optional check that the release is still published before each attempt.

## R18. Email (FR-062 to FR-066)

- **Decision**: `ReleaseDelivery` has one row per release, channel and recipient, with a unique constraint. A worker claims a row (`pending` to `sending`) and commits **before** contacting the mail server. A row stuck in `sending` is marked `unknown` and is not resent.
- **Rationale**: FR-049 prefers at most one email. Mail servers cannot tell us whether a lost connection delivered the message.
- Confirmation tokens are stored hashed, used once and valid for 48 h. Links open a Space page with the token in the fragment. A button sends a `POST`, so mail scanners cannot confirm.
- The unsubscribe token is random per subscriber. `List-Unsubscribe` and `List-Unsubscribe-Post` provide one-click unsubscribe. A `GET` changes nothing.
- The subscribe endpoint always queues the same task and returns the same `202`. The task decides what to send, so neither body nor timing depends on the address.
- Subscriber rows are **hard-deleted** (`delete(soft=False)`), because the repo default is soft delete kept for 60 days.

## R19. Throttling (FR-063, FR-076)

- **Finding**: `DEFAULT_THROTTLE_CLASSES` limits anonymous callers to 30 requests per minute per address. Space's server renders all public pages from one address, and offices share one address.
- **Decision**: Public reads set `throttle_classes = []`. Writes use dedicated throttles:

| Action | Limits |
|---|---|
| Subscribe | 20/hour per source, 3/hour per address (silently absorbed, same `202`), 500/hour per workspace |
| Confirm, unsubscribe | 30/hour per source |
| Reaction | 30/minute per reader, 300/minute per source |
| Feedback | 10/hour per reader, 200/hour per workspace |
| Invalid identities | 60/minute per source, then `429` for *invalid* ones only |

- Per-reader and per-workspace limits do not depend on the client address, which can be forged when `NUM_PROXIES` is unset. The release documentation must recommend setting it.

## R20. Space rendering

- **Findings**: (1) `InstanceProvider` returns a spinner until the browser loads instance data, so server-rendered pages contain no content today. (2) `VITE_API_BASE_URL` is empty in self-hosted images, so server-side `fetch` has no absolute address. (3) `vite.config.ts` replaces `process.env` at build time.
- **Decision**:
  - Changelog and widget routes export a `handle` that makes the root layout use a light provider set without `InstanceProvider`.
  - Add a server-only runtime variable `API_INTERNAL_BASE_URL`, read through `process["env"]` in `lib/server-api.server.ts`, falling back to `VITE_API_BASE_URL`. Compose sets `http://api:8000` and AIO sets `http://localhost:3004`. It is never derived from the request's `Host` header.
  - API 5xx or timeout gives a 503 with `no-store`, never an empty changelog.
- The global `noindex` robots tag stays **(assumed)**. The spec does not ask for search indexing.

## R21. Feature switch (FR-083)

- **Decision**: Instance setting `ENABLE_RELEASES` (default `"0"` until GA, then `"1"`) plus a nullable per-workspace override `ChangelogSettings.releases_enabled`, set by Plane staff through a management command. One function, `releases_enabled(workspace)`, is used by every endpoint and by the publish task. When off, app and API endpoints return 404, public surfaces return the standard 404, nothing is published and data is kept.

## R22. Feedback to Intake (FR-074)

- **Decision**: Create `Issue` plus `IntakeIssue` as `space/views/intake.py` does (triage state, pending status), with a new source `CHANGELOG`, `source_email` from the verified identity and the release link in the description. All text is escaped, not sanitized, because feedback is plain text.
- `issue_activity` is not called: it needs a real actor, and the reader is not a Plane user.
- `<entry>` in the title is the first 80 characters of the note's plain text **(assumed)**, because work-item titles are never public.

## R23. Notifications

- **Finding**: The in-app notification list returns only `entity_name="issue"`, and its card assumes issue data.
- **Decision**: Use the existing `Notification` model with `entity_name="release"`. Extend the list endpoint and add a release card. Send email for: send-back, held release, approval request and published without review. Post-approval edits are grouped for 5 minutes per release.

## R24. Tests

- **Decision**: API: pytest unit and contract tests in the existing folders. TypeScript: Vitest exists in `packages/services`, `editor` and `blocks` but not in `apps/web` or `apps/space`. Put testable logic in packages (`services`, `changelog-widget`) and cover pages through [quickstart.md](./quickstart.md).
- Leak tests are parameterized over every public route × every status × every reader type, so a new route without coverage fails the suite.

## R25. Reader metrics (FR-084)

- **Decision**: Redis counters, rolled up daily into `ReleaseMetricDaily` (workspace, day, metric, value). No reader ids, addresses or tokens. Publish delay is stored on the publication (`published_at - scheduled_at`).

## Assumed decisions to confirm

| # | Decision | Effect if changed |
|---|---|---|
| A1 | Restricted project guests are limited to rules 1 and 3 (R3) | One condition in `available_issues` |
| A2 | A release sent back to draft keeps its copies and shows suggestions (R4) | Freeze and unfreeze logic |
| A3 | Writing a note on the work item does not block approving (R5) | One extra contributor reason |
| A4 | Public pages keep `noindex` (R20) | One meta tag |
| A5 | The entry name in feedback titles is the start of the note (R22) | One function |
| A6 | The hosted page shows reaction counts; reacting happens in the widget (FR-054, FR-073) | One more public write endpoint |
| A7 | Two releases may share name and version; their addresses differ | A uniqueness rule |
| A8 | `ENABLE_RELEASES` is off by default until GA (R21) | One default value |
| A9 | A failed publish check returns the release to `approved` if approval is still valid, otherwise to `draft`, with a hold reason | State machine |
