# Phase 0 Research: Releases & Public Changelog

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Every decision below was made from the specification and from reading this repository; nobody was available to consult. Each entry gives the decision, why, and what else was considered. File references are to the repository as checked out.

## 1. Stack and placement

**Decision**: Build entirely with what the repository already uses — Django/DRF/Celery in `apps/api`, React Router apps in `apps/web`, `apps/space`, `apps/admin`, shared code in `packages/*` — and add no third-party dependency.

**Rationale**: Everything needed is present: `nh3` (sanitising, already used by `plane/utils/content_validator.py`), `PyJWT`, the pinned SSRF-safe fetcher (`plane/utils/url_security.py`), `S3Storage` with content-type pinning (`plane/settings/storage.py`), Celery beat (`plane/celery.py`), Redis cache, and Django's built-in `django.utils.feedgenerator.Atom1Feed`.

**Alternatives considered**: `feedgen` for the feed (unneeded); `Pillow` or `python-magic` for image verification (see §10); a separate service for the widget (unneeded — the Space app can serve it).

**Decision**: Put every rule in a new package `apps/api/plane/utils/release/` and keep views thin.

**Rationale**: The same action is reachable from `/api/` (session), `/api/v1/` (API token), `/api/public/` (anonymous/reader) and Celery. FR-064 requires every rule on every route; one implementation called from all four is the only arrangement where that holds by construction. A parity contract test (modelled on `tests/contract/api/test_api_permission_parity.py`) asserts it.

**Alternatives considered**: Logic in views as most existing features do — rejected because it would be written at least twice (app and v1) and drift.

## 2. Roles and permission enforcement

**Decision**: Resolve a person's standing **on every request** from `WorkspaceMember` (`is_active=True`, `role`), never from anything stored on the release alone:

- *viewer* — active workspace member with role ≥ Member (15). Guests (5) get the same response as a non-member.
- *owner* — `release.owner_id == user.id` **and** viewer.
- *editor* — a `ReleaseEditor` row **and** viewer.
- *workspace admin* — role Admin (20).
- *approver* — workspace admin, or a `ChangelogApprover` row **and** viewer.

**Rationale**: FR-065 requires rights to end the moment someone leaves or becomes a Guest; checking membership live means no clean-up job has to win a race. `ReleaseEditor`/`ChangelogApprover` rows of a demoted person simply stop counting.

**Decision**: Do **not** reuse the existing workspace permission classes for this feature.

**Rationale**: Two of them do not mean what their names suggest — `WorkSpaceAdminPermission` (`plane/app/permissions/workspace.py`) admits Members as well as Admins, and `WorkspaceEntityPermission` admits Guests on safe methods. Admin-only endpoints (changelog settings, identity secret, audiences, approvers, subscribers) use a new `ChangelogAdminPermission` (role == 20); release endpoints use `ReleaseViewerPermission` plus an explicit per-action check in `utils/release/roles.py`. Both are covered by contract tests for Admin, Member, Guest, non-member and anonymous.

**Alternatives considered**: `allow_permission([ROLE.ADMIN, ROLE.MEMBER], level="WORKSPACE")` — correct for the workspace gate and used as the model, but the per-release roles still need their own resolver, so one module does both.

**Decision**: When the feature is off, or the caller is not a viewer, release endpoints answer `404` with the generic body the codebase already uses, not `403`.

**Rationale**: Guests "have no access through any surface" (FR-003); a uniform 404 also avoids confirming release ids.

## 3. Adding work items, and what a release row exposes

**Decision**: A single predicate, `viewable_issues(user, workspace)`, defines "work items this person may view" and is the only way items enter a release — picker, paste, and token API alike. It is the rule the global search already applies (`plane/app/views/search/base.py::filter_issues`): `Issue.issue_objects` in non-archived projects where the user is an active project member and either has a role above Guest, or the project has `guest_view_all_features`, or the user created the item.

**Rationale**: FR-007. Reusing the existing visibility rule means releases cannot become a wider window than search. Workspace admins get no shortcut: in this codebase an admin who is not a project member cannot see that project's items either.

**Decision**: Paste resolution (`utils/release/items.py`):

1. Split the text on whitespace, commas and semicolons; refuse more than 500 tokens before doing anything else.
2. Recognise `IDENT-123` and work-item links. A link counts only if its host is one of this installation's own origins and its path names the **current** workspace slug; anything else is unresolved.
3. Resolve all candidates in **one** query against `viewable_issues`, joined on `(project.identifier, sequence_id)` or id.
4. Answer with three lists: `added`, `already_present`, `unresolved`. `unresolved` contains only the caller's own input strings.

**Rationale**: A non-existent identifier and an existing-but-inaccessible one take the same code path, the same query and the same response slot, so neither content nor shape nor (to a first order) timing distinguishes them (FR-007, acceptance 1.3). Refusing foreign hosts and slugs prevents cross-workspace probing.

**Alternatives considered**: The PRD's behaviour (resolve across the whole workspace) — rejected in the spec's Assumptions. Per-token lookups — rejected; they leak through timing and cost 500 queries.

**Decision**: A release row is produced by one allow-list serializer: project identifier + sequence number, title, state (name, group, colour), assignees (id, display name, avatar), labels (name, colour), and the effective note. It never nests the issue serializer and takes no `expand`/`fields` parameters.

**Rationale**: FR-008 limits what the release reveals. A dedicated serializer cannot pick up new issue fields by accident.

**Decision**: The add dialogs show the FR-008 notice ("these details become visible to workspace members through this release"), and add requests must carry `acknowledge_visibility: true`; the API refuses without it.

## 4. Release note storage, drafts and pinning

**Decision**: Add `release_note_html`, `release_note_stripped` and `release_note_updated_at` to `Issue`. The 2,000-character limit applies to the stripped text; the HTML is sanitised with the existing `validate_html_content` on write and has a byte cap. Ordinary editing goes through the existing issue serializers (app and v1) and a new `track_release_note` entry in `ISSUE_ACTIVITY_MAPPER`.

**Rationale**: FR-013 — same permission as editing the work item, activity recorded the usual way.

**Decision**: Editing from the release editor uses a dedicated endpoint that (a) requires owner/editor/admin on the release, (b) requires the item to be in that release now, (c) writes only the three release-note columns with `save(update_fields=…)`, and (d) writes the `IssueActivity` row itself with the editor as actor.

**Rationale**: FR-015 grants exactly one field of exactly the items in the release; the endpoint cannot touch or return anything else.

**Decision**: The **effective note** of a row is the first of: the pinned note (see below); the work item's Release note if non-empty; the accepted draft stored on the release item; otherwise a generated draft flagged `draft_from_work_item`. The generated draft is deterministic: the item title plus the plain text of the first non-empty paragraph of `description_html`, truncated to 500 characters, with no images, mentions or links.

**Decision**: Accepting a draft stores the generated text on the `ReleaseItem` (`accepted_draft_html`, who, when). It does not write to the work item.

**Rationale**: FR-016 wants a human to have looked at that exact text — so the text is frozen at acceptance, and later description edits do not change what was accepted. Keeping it off the work item preserves the SC-012 distinction between hand-written notes and accepted drafts.

**Decision**: Submitting, scheduling or publishing a release with unaccepted drafts is refused with the list of items unless the request carries `confirm_unaccepted_drafts: true`; a confirmed request accepts them in bulk under the requester's name and records it.

**Decision — pinning**: When a release becomes `approved`, or is scheduled/published without approval, each item's effective note is copied to `ReleaseItem.pinned_note_html`. From then on the release reads the pin. Editing through the release editor updates the pin and the work item together. Editing on the work item updates only the work item; the row then reports `pending_update` (work-item note ≠ pin and ≠ the last ignored value) for an owner or editor to accept (a wording edit, recorded) or ignore. Pins are cleared when the release returns to `draft`.

**Rationale**: FR-029. Comparing against the pin needs no extra event plumbing, and "ignore" is one stored digest.

**Alternatives considered**: Copying the note into the release when the item is added — rejected because edits made on the work item during drafting must flow in (User Story 2).

## 5. Workflow, approval and the patch exemption

**Decision**: All transitions go through `utils/release/workflow.py`, which locks the release row (`select_for_update`) and writes the `ReleaseActivity` entry in the same transaction. Views never set `status`. The full table is in [data-model.md](./data-model.md#state-transitions).

**Decision — who may approve (FR-023)**: approver (as in §2) **and** not in `ReleaseOwnerHistory` for this release **and** not `release.submitted_by`. `ReleaseOwnerHistory` gets a row at creation and at every transfer or admin reassignment and is never deleted.

**Decision — approving what was read**: the review screen receives a `content_digest` (hash of name, version, sections, effective notes, intros and targeting). The approve request must return it; if the release has changed, the API answers `409` and the approver reloads.

**Rationale**: Notes are live during `in_review`; without the digest an edit made seconds before the click would be approved unread.

**Decision — wording vs. scope (FR-027/FR-028)**: classification is code, not UI:

- *Wording* (approval kept, recorded with old and new value): note text, intros, section titles, release name, reordering, removing an item, narrowing targeting.
- *Scope* (approval lost): adding an item; any targeting change where some content unit could reach a reader it could not reach before. `utils/release/audience.py` computes, for every item, the triple (release audiences, section audiences, item audiences) before and after, with "untargeted" as the universal set; the change is wording only if every level's new set is a subset of its old set. Moving an item between sections is evaluated the same way.

On `approved`/`scheduled` releases that needed approval, a scope change returns the release to `draft`, clears the schedule and pins, and records why. On `published` releases a scope change sets `update_review = required`; **Update** (snapshot refresh) is refused until an eligible approver approves the update. The item list of a published release cannot change at all (FR-009).

**Decision — patch exemption (FR-025/FR-026)**:

- `is_patch` is derived from the parsed version (`patch > 0`); unparsed versions are never patch.
- Publishing/scheduling from `draft` under the exemption sets `published_under_patch_exemption` (or `scheduled_under_patch_exemption`) and records it.
- Changing the version of an unpublished release so it is no longer a patch release, when it has no approval, withdraws any schedule and returns it to `draft`.
- Changing the version of a release published under the exemption to a non-patch (or unparsed) version requires the actor to pass the full FR-023 approver test; the change is recorded as an approval and clears the flag.
- Every version change is recorded with old and new value.

**Decision — approval setting changes**: eligibility is evaluated at the moment of publish/schedule **and again by the publisher task**. A scheduled, unapproved, non-exempt release whose workspace has since turned *Require approval* on (or the exemption off) is not published; it is returned to `draft` and its owner notified.

**Rationale**: "Approval setting changed mid-flight" edge case; closes the gap where a schedule made under looser rules fires later.

## 6. Scheduling and exactly-once publishing

**Decision**: Store `publish_at` (UTC) and `publish_timezone` (IANA name). `utils/release/schedule.py` converts a local date-time and zone with `zoneinfo`: a non-existent local time moves forward to the first valid instant; an ambiguous one takes the earlier occurrence. A `schedule/resolve` endpoint returns the instant and offset for the confirmation dialog, and the schedule request echoes that instant; a mismatch is `409`. Instants not in the future are refused.

**Decision**: A Celery beat entry runs `publish_due_releases` every minute. For each release with `status = scheduled` and `publish_at <= now()` it enqueues `publish_release(id)`, which:

1. finishes image staging for anything still missing, within a fixed time budget (§10);
2. in one transaction: locks the row, re-checks status, time, feature switch, changelog-on and eligibility, builds the snapshot, assigns the public address, sets `status = published`, `published_at = now()`, bumps the changelog cache generation, inserts one `ChangelogEmailDelivery` row per confirmed subscriber, writes the activity entry;
3. `transaction.on_commit`: enqueue email sending and the `release.published` webhook.

**Rationale**: FR-031/FR-033. The status re-check under the row lock makes a second attempt a no-op, so publication, email-row creation and the event happen once. A minute-granular beat with catch-up semantics satisfies "within one minute, never before, as soon as possible after a missed minute". Email rows have a unique `(release, subscriber)` constraint and are claimed with a conditional update before sending.

**Alternatives considered**: `apply_async(eta=publish_at)` per release — rejected as the only mechanism (lost on broker flush, awkward to cancel on unschedule); not needed in addition. Publishing lazily on first read — rejected; email and the event must not depend on traffic.

**Decision**: If the changelog is off at the scheduled time the release stays `scheduled`, the owner gets an in-app notification once, and the task retries each minute.

## 7. Published snapshot, sanitising and public address

**Decision**: `ReleaseSnapshot` holds one JSON document per published release: name, version, publish time, release-level audiences and intro, and an ordered list of sections, each with title, intro, audiences and entries (`entry_id`, note HTML, audiences). Customer-facing code reads **only** this document; there is no code path from a public view to `Issue`.

**Rationale**: FR-032 and FR-020 by construction — identifiers, assignees, states and labels are never put in the snapshot, so they cannot be leaked from it.

**Decision**: `utils/release/sanitizer.py` runs at snapshot build with a strict `nh3` allow-list: `p br strong b em i u s code pre blockquote ul ol li h2 h3 h4 a img`; `a[href]` limited to `http`, `https`, `mailto` with `rel="noopener noreferrer nofollow"`; `img` only with a `src` the image step produced; no `style`, `class`, `id`, `data-*`, event handlers, forms, iframes, SVG or MathML. Mention nodes are removed; links whose host is a Plane origin are unwrapped to their text. Names, versions and titles are stored as plain text and escaped by the renderers. Accent colour must match `#RRGGBB`; the back link must be `http(s)`.

**Rationale**: FR-019/FR-020. The existing `validate_html_content` allow-list is intentionally wide for the editor (`style`, `class`, custom nodes) and is not suitable for an unauthenticated surface, so a second, narrower one is used at the trust boundary.

**Decision — what "editing a published release" does**: name and version edits update the snapshot header immediately (subject to §5). Changes to notes, intros, arrangement and targeting change the working copy and go public when an owner or editor presses **Update**, which rebuilds the snapshot and re-runs the image step. Refresh never sends email or the event.

**Rationale**: FR-011 says name/version changes show in place; FR-062 says the editor "can fix it and update the release". An explicit action also gives FR-028 a place to require approval.

**Decision — public address**: `public_slug` is allocated in the publish transaction from the name and version (`web-3-8-0`), made unique in the workspace with a numeric suffix, and never changes. Route words (`feed.xml`, `widget`, `subscribe`, `unsubscribe`, `images`) are reserved.

**Rationale**: Stable links after rename; two releases with the same version get distinct addresses; nothing is reserved before publication, so no address can be probed in advance.

## 8. Embargo, caching and response isolation

**Decision**: Public endpoints (`/api/public/workspaces/{slug}/changelog/…`) set `authentication_classes = []`. They do not read cookies, sessions, API keys or identity tokens, and return the anonymous projection of published snapshots only. They are the only responses cached in Redis and the only ones sent with `Cache-Control: public, max-age=30`.

**Decision**: Preview and audience-targeted content come from **different URLs**: preview from the session app API (`/api/workspaces/{slug}/changelog-preview/…`), targeted entries from `POST …/widget/identified/`. Both send `Cache-Control: private, no-store`. The Space page loads the public JSON first, then — only if a Plane session exists — asks the preview endpoint and merges the result client-side under a "Preview" ribbon.

**Rationale**: FR-042 and SC-005. A shared cache keyed by URL cannot serve one person's response to another when personalised responses never share a URL with public ones and are never storable. The PRD's single cached address for all variants is the design the spec rejected. The existing `cache_response` decorator is not used: it is keyed by user and path and switched off under `DEBUG`, which is not the contract needed here.

**Decision**: Redis keys carry a per-workspace **generation** number stored on `ChangelogSettings` and incremented in the same transaction as publish, refresh, archive, name/version change, branding change, changelog on/off and key regeneration. TTL is 60 s as a backstop.

**Rationale**: FR-043 / SC-009 — invalidation is immediate on the server and bounded by `max-age=30` downstream. A response cached just before a scheduled time expires well inside the minute.

**Decision**: Every "not available" case on public endpoints — unknown workspace, feature off, changelog off, unknown or unpublished or archived release, wrong widget key — returns the same status and body from one helper.

**Rationale**: FR-034, FR-071, acceptance 4.7.

**Decision**: The Space routes use `clientLoader`/store fetches like the existing Space pages; the HTML document never depends on release data.

**Rationale**: The document for an unpublished release address is byte-identical to the one for a made-up address, and no server-rendered HTML can be cached with someone's preview in it.

**Alternatives considered**: Server `loader`s for faster first paint — rejected for now: the Space server has no established internal API base URL (deployments route `/api` at the proxy), and it would reintroduce a per-request HTML variant.

**Decision — feed**: the API renders Atom 1.0 at `/api/public/workspaces/{slug}/changelog/feed.xml` (50 newest snapshots, anonymous projection, actual publish times, absolute image addresses, cached as above). The Space resource route `/{slug}/changelog/feed.xml` answers every slug with the same redirect to it.

**Alternatives considered**: Proxying inside the Space server — same missing-base-URL problem; a redirect is transparent to feed readers.

**Decision — throttling**: the global `AnonRateThrottle` (30/minute per address, `settings/common.py`) would throttle a whole office behind one NAT, so changelog endpoints declare their own scoped throttles in `plane/throttles/changelog.py`: generous for reads, strict for subscribe, reaction and feedback (§11, §12). `NUM_PROXIES` already controls client-address extraction.

## 9. Widget embedding and reader identity

**Decision**: The snippet loads `changelog/widget.js` from the Space host. The loader adds a badge button inside a closed shadow root (text set with `textContent`) and, on open, an `<iframe sandbox="allow-scripts allow-popups allow-popups-to-escape-sandbox">` pointing at the Space route `/{slug}/changelog/widget`. Notes are rendered only inside that iframe. Loader and iframe talk with `postMessage`, each checking `origin` and `source`; the only values the loader takes from the iframe are an integer unread count and open/close/resize signals.

**Rationale**: FR-019 — a sandboxed, cross-origin frame cannot script, restyle or navigate the host; no sanitised HTML is ever inserted into the host DOM, so a sanitiser bug cannot become XSS in a customer's app. The frame has an opaque origin, so it has no cookies and no storage.

**Alternatives considered**: Shadow DOM only — rejected; it isolates styles, not script. Rendering HTML in the host — rejected for the reason above.

**Decision**: Widget endpoints ignore Plane sessions entirely (no authentication classes; requests sent with credentials omitted). In-app widget preview is a web-app component fed by the session API.

**Rationale**: FR-041 — the widget key is public, so any site can embed the widget; it must never act with the visitor's Plane sign-in.

**Decision — two credentials**:

- *Widget key* `plane_cl_pub_…`: public, in the snippet, identifies the changelog, compared in constant time against the current value only.
- *Identity secret* `plane_cl_sec_…`: 32 random bytes, stored encrypted with the existing `plane.license.utils.encryption` helpers, revealed only by an admin-only `no-store` endpoint, never included in any other payload.

Both are generated when the changelog is first turned on; regenerating either takes effect on the next request and is audited (without values).

**Decision — identity token**: a JWT signed HS256 with the identity secret, verified with `PyJWT` with `algorithms=["HS256"]` fixed and `exp`, `iat`, `sub` required. Rejected if the signature fails, `exp` has passed, `exp` or `iat` is missing, `exp − iat > 24 h`, or `exp` is more than 24 h ahead. Claims used: `sub`, `email`, `name`, `audiences` (array of keys; unknown keys dropped). A rejected token is treated exactly like no token — public entries, no error detail. The host passes the token to the loader, which forwards it to the iframe by `postMessage`; it travels to the API in a request body, never in a URL.

**Rationale**: FR-049/FR-050; the widget key cannot mint tokens because it is not the signing secret.

**Decision — reader data (FR-054)**: Plane stores `reader_key = SHA-256(workspace_id ‖ sub)` for unread state and reactions; name and email are read from the verified token only when feedback is sent and are stored only on that Intake item.

## 10. Image copying

**Decision — which references are accepted** (`utils/release/images.py`), evaluated per image at stage/publish:

| Reference in a note or intro | Accepted when | Action |
|---|---|---|
| Plane asset uploaded into the release (`RELEASE_NOTE_IMAGE`, `entity_identifier` = this release) | it belongs to this release and workspace | storage-side copy |
| Plane asset uploaded into a work item's Release note (`ISSUE_RELEASE_NOTE`, `issue` = that item) | the item is in this release and the reference is in that item's note | storage-side copy |
| `http(s)` link | passes the fetch rules below | fetch, verify, store |
| anything else (other asset ids, `data:`, other schemes) | never | dropped, logged as *not allowed* |

**Rationale**: Asset ids are guessable to a member who has seen them; without the ownership rule an editor could publish any attachment in the workspace by pasting its id into a note. Giving Release-note uploads their own entity type also lets non-member release editors see those images through a release-scoped endpoint without opening description assets.

**Decision — fetch rules**: use `pinned_fetch_following_redirects` (`max_redirects=5`, `stream=True`) and `read_capped_body`, so each hop is resolved, validated against `is_blocked_ip`, and connected by IP literal. In addition: no credentials in the URL; ports 80/443 only unless the host is on the internal list; no cookies or authorisation headers; a 30-second deadline per image; a byte cap of `RELEASE_IMAGE_MAX_BYTES` (default 10 MB).

**Decision — internal image hosts**: the list is the instance configuration value `RELEASE_IMAGE_INTERNAL_HOSTS` (hostnames and CIDR ranges), honoured only when `IS_SELF_MANAGED` is true. Entries that are, or fall inside, loopback, link-local/metadata, unspecified or multicast ranges are refused when saved. At fetch time the existing `allowed_hosts` behaviour (skip validation entirely) is **not** used as is: `resolve_and_validate` gains an optional hard-block predicate, applied even to trusted hosts and allowed ranges, so an allowed hostname that resolves to `127.0.0.1` or `169.254.169.254` is still refused. Existing callers (webhooks, link unfurling) pass nothing and are unchanged.

**Rationale**: FR-059/FR-061 — "loopback and infrastructure-service addresses MUST NOT be allowable" has to hold for what a name resolves to, not only for what is typed into the list.

**Decision — verification and serving**: the type is determined from the bytes (PNG, JPEG, GIF, WebP signatures); the declared `Content-Type` is ignored in both directions, so mislabelled real images succeed and everything else is discarded. Stored objects get a generated name, the verified type and a new `FileAsset` (`RELEASE_PUBLISHED_IMAGE`). They are served by a public endpoint that checks the release is currently published and the image is in the current snapshot, then redirects to a presigned address with a 60-second lifetime, `inline` disposition and the verified type pinned (the existing `generate_presigned_url` behaviour). SVG is not supported.

**Rationale**: FR-060, FR-063, FR-012. Sixty-second links keep archived images from being retrievable after a minute.

**Alternatives considered**: Decoding/re-encoding with Pillow — stronger against polyglot files but adds a native dependency and a decoder attack surface; with the type pinned at serving time a polyglot is still only ever interpreted as an image. Recorded as a possible later hardening.

**Decision — targeted images**: an image referenced only by audience-targeted content is served only with a short-lived HMAC-signed query (`exp`, `sig`) that the identified-entries response adds to its addresses.

**Rationale**: Otherwise a targeted image's address, once seen, would work for anyone; consistent with FR-038/FR-042.

**Decision — timing**: images are staged (copied into non-public assets) when a release is scheduled or approved and again when its content changes; the publish task only finishes what is missing within a 40-second total budget, in parallel, and records the rest as *timed out*. A failed image is omitted from the snapshot.

**Rationale**: FR-062 — publishing proceeds on time; FR-063 — staged assets are unreachable until publication because the public endpoint requires a published snapshot.

**Decision — publish log**: `ReleaseImage` rows store the source address, a reason code (`not_allowed`, `not_found_or_refused`, `not_an_image`, `too_large`, `timed_out`) and timestamps. No response bytes, headers or redirect targets are stored or returned.

## 11. Subscriber email

**Decision**: `ChangelogSubscriber` keeps a lower-cased address, status (`pending`, `confirmed`, `unsubscribed`), and SHA-256 hashes of a confirmation token (48 h, single use) and an unsubscribe token. The subscribe endpoint always answers `202` with the same body and does its work in a Celery task: new or unsubscribed address → pending + confirmation email; pending → resend at most once per 24 h; confirmed → nothing.

**Rationale**: FR-044–FR-046 — identical response and timing regardless of state; resend limiting stops the form being used to mail-bomb a third party. Throttles: 5/hour per client address and 3/day per target address.

**Decision**: Links in email open Space pages that then `POST` to the API: the confirmation page needs a click; the unsubscribe page posts on load, and release emails carry `List-Unsubscribe` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click`.

**Rationale**: Mail scanners follow `GET` links and would otherwise consume single-use confirmation tokens; one-click unsubscribe without sign-in is FR-045.

**Decision**: Release emails are rendered from the snapshot's anonymous projection, sent only after the publish transaction commits, once per `(release, subscriber)`, and not at all for releases targeted as a whole. If SMTP is not configured (`get_email_configuration`), the public settings report subscriptions as unavailable and the form is hidden.

## 12. Reactions and feedback

**Decision — "entry"**: an entry is one note inside a published release, identified by an opaque `entry_id` generated for the release item. The widget lists the 20 most recent entries the reader may see, grouped under their release; reactions and feedback attach to entries; the changelog page shows per-entry counts.

**Rationale**: The spec titles feedback `Feedback on <release> — <entry>`, so an entry is smaller than a release. The entry title used in that string is the first 80 characters of the note's plain text.

**Decision — reactions**: `ChangelogReaction` is unique on `(release, entry_id, reader_key)`; a second reaction replaces the first. Identified readers use the reader key from §9. Anonymous readers use a random id the loader keeps in the host page's storage, and are limited per client address (default 30 reactions/hour). Emoji come from a fixed allow-list.

**Decision — feedback**: available only with a valid identity token and a configured feedback project. It creates an `Issue` in the project's triage state plus an `IntakeIssue` in its default intake with `source = "CHANGELOG_WIDGET"`, `source_email` = verified email, and `extra = {release_id, entry_id, reader_name}`; the body is the reader's text, HTML-escaped, at most 2,000 characters, and an issue link points to the release in the app. Limits: 5/hour per reader, 30/hour per client address.

**Rationale**: FR-053. This edition has no "requester" field on Intake items; `source_email` plus `extra` is how existing code records an external origin. Name and email come from the token, never from the request body.

**Decision**: the feedback project must be in the same workspace and have Intake enabled; this is validated when the setting is saved and again when feedback arrives.

## 13. Feature switch and instance settings

**Decision**: `utils/release/feature.py::releases_enabled(workspace)` is the one switch, consulted by a view mixin on every release/changelog endpoint, by the beat task and by the public "not available" helper.

- Self-managed (`IS_SELF_MANAGED = True`, which is what this repository ships): instance configuration `ENABLE_RELEASES`, default on, edited by instance admins on a new admin-app page.
- Otherwise: additionally requires `ChangelogSettings.is_feature_enabled` for the workspace, default off, settable only through an instance-admin endpoint.

**Rationale**: FR-067. The repository has no feature-flag service to hook into; `InstanceConfiguration` is the existing mechanism for installation-level switches, and the instance payload already exposes `is_self_managed` to the front end.

**Alternatives considered**: An environment variable — rejected, since instance admins must be able to switch it off at runtime.

## 14. Activity, audit and product measures

**Decision**: `ReleaseActivity` (verb, field, old/new value, work-item identifier text, comment, actor, time) is written by `workflow.py` and the item/note/people services in the same transaction as the change. `ChangelogSettingsActivity` records settings changes; credential regenerations are recorded without values.

**Decision**: When a work item in an unpublished release is deleted, the issue-delete paths (app and v1) call a helper that removes its release items and records the identifier in each release's activity. Snapshots are unaffected.

**Decision — measures (FR-070)**: release facts (assembled by paste or not, share of hand-written notes, draft-to-publish time) are stored in `ReleaseSnapshot.stats` at publish. Reach counters (page views, feed fetches, widget opens, email opens, reactions, feedback) are incremented in Redis by the endpoints and flushed every five minutes by a beat task to `ChangelogMetricDaily`. Surface speed comes from the existing request logging.

**Rationale**: This edition has no product-analytics pipeline; daily counters satisfy the PRD's measures without a new system and without a database write on the public read path.

## 15. Front-end placement

**Decision**: Web: routes `/:workspaceSlug/releases` and `/:workspaceSlug/releases/:releaseId` in `apps/web/app/routes/core.ts`; a "Releases" workspace sidebar item (`packages/constants/src/workspace.ts`) hidden for Guests and when the switch is off; a "Changelog" entry in workspace settings visible to admins. The Release note field sits under the description in `issue-detail/main-content.tsx` and `peek-overview/issue-detail.tsx`, using the existing rich-text editor with images enabled and a character counter.

**Decision**: Space: `/:workspaceSlug/changelog`, `/:workspaceSlug/changelog/:releaseSlug`, `/feed.xml`, `/subscribe/confirm`, `/unsubscribe`, `/widget`. The static `changelog` segment outranks the existing `:workspaceSlug/:projectId` route. The widget route uses a minimal layout that mounts no user store and makes no credentialed request, and is the only Space route that allows framing.

**Decision**: The read-only renderer for a release (sections, entries, reactions) lives in `@plane/blocks/changelog` and is used by the Space page, the widget frame and the in-app preview, so preview is the same code readers get (User Story 9).

**Decision**: Strings go in a new `release` namespace under `packages/i18n/src/locales/<lang>/`, added to every locale with the `translate` skill and checked with `pnpm --filter=@plane/i18n sync:check`.

**Decision — tests**: API behaviour is tested with pytest (unit for `utils/release/*` and tasks; contract for every endpoint and role). Front-end unit tests go where a runner exists: `packages/services` (public changelog service) and `packages/blocks` (renderer, including "renders nothing it was not given"). No runner is added to the apps.

## Outstanding items for human confirmation

None block planning. The choices in *Decisions made without a human available* in [plan.md](./plan.md) and the spec's own Assumptions section should be confirmed before or during task generation.
