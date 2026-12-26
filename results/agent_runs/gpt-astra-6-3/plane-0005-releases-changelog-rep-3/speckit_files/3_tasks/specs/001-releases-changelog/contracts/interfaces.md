# Release interfaces

Proposed DRF JSON routes use UUID IDs, ISO dates and UTC timestamps. Apply feature availability before all operations. Use Plane session and CSRF handling for authenticated browser writes, existing API token principal for v1. Return 201 on creation, 200 on reads/updates, 204 on deletion, 400 with field errors, 401 missing authentication, 403 denied action, 404 hidden or foreign resource, 409 conflicting transition and 429 throttled.

## Workspace

Base /api/workspaces/{slug}/releases/ requires active Member or Admin. Mirror creation and batch addition under /api/v1/workspaces/{slug}/releases/ with identical actor checks.

| Relative path and method | Payload and result |
| --- | --- |
| GET or POST root | Filter status, project_id, owner_id, target_from/to with cursor. Return summaries sorted descending numeric tuple then target date, free text last by date, stable ID tie-break. POST name, version, target_date returns owned draft. |
| GET or PATCH {id}/ | Detail includes people, permissions, times, sections, ordered rows, image results and review. Content editors patch name, version, target_date, audience_keys and ordered sections with intro, item IDs and audience assignments subject to lifecycle. Validate complete reorder atomically. |
| POST {id}/editors/ or {id}/transfer/ | Owner supplies user_id of current eligible member. |
| GET search/?q= | Joined-project results only. Extend authorized issue search to release note text. |
| POST {id}/items/ | Content editor sends references array of identifiers or Plane links. Reject over 500 before writes. Return added rows, duplicate indexes and unresolved indexes with original input. Foreign and missing share one result. |
| DELETE {id}/items/{row}/ or PATCH same path | Before publication remove link or update release_note_json only. Return identifier, title, state, assignees, labels, effective note and is_fallback on update. Ordinary issue detail/update exposes same field under issue rights. |
| POST {id}/images/ | Multipart file or source URL with document node. Return 202 with copy ID. Poll detail for safe status and corrective action. |
| POST {id}/{action}/ | submit, approve, return (comment), schedule (local_minute, IANA zone, offset when ambiguous), unschedule, publish, archive. Return updated state. Reject gaps and past times, offer valid offsets for folds and Publish now for past times. Duplicate publish returns original edition to authorized caller. |
| GET {id}/activity/ | Cursor history with actor and initiator. |
| GET or PATCH settings/ and POST settings/rotate/ | Admin only. Settings fields per data model including audiences and source grants. Enable or rotate returns new public key and embed configuration. Deliver private signing secret separately to admin only. |

Content editors are owner, invited editors and admins. Admin alone cannot submit, schedule, cancel or publish. Apply [transition rules](../data-model.md) server-side.

## Space and embed

Space serves /{workspace_slug}/changelog with /{version_slug} and /feed.xml below it. Reserve feed.xml. SSR list/detail use GET /api/public/workspaces/{slug}/changelog/ and {version_slug}/ beneath that base. Return branded settings, stable URL, name, version, publication date, visible section intros, entries with sanitized HTML, authorized image paths and emoji totals. Newest publication first. Serve feed.xml as application/rss+xml with RSS 2.0 stable GUID, absolute links, full public HTML and scheduled or actual pubDate for latest 50 visible releases. No previews in feed.

- GET preview/ under authenticated releases base returns accessible unpublished projections for Space and widget with Preview ribbon. Use Plane sign-in, private no-store responses and explicit session-bound requests. Never expose preview through customer identity.
- Public base POST subscriptions/ accepts email and returns generic 202. POST confirm/ consumes single-use token within 48 hours. POST unsubscribe/ accepts opaque token idempotently without login. Include direct unsubscribe control and one-click mail headers. Rate-limit signup and renewal.
- Loader takes Space origin, workspace slug and pcw_ plus 32 lowercase hex digits. Mount isolated iframe. Pass optional token by origin-checked postMessage. Admin settings provide copyable loader and Node jose SignJWT and Python jwt.encode examples using HS256 on customer server with separate secret. Require sub, email, name, audiences array, workspace ID, aud matching current widget key, iat and exp within 24 hours of issuance. Reject future issuance, expiration and mismatches. Invalid proof resets to anonymous.
- GET widget/entries/ requires X-Widget-Key and optional Bearer proof on every request. Return latest 20 eligible items ordered by publication then section/item rank, entry IDs, reader state and unread count (anonymous computed locally). Opening posts to widget/entries/{entry}/read/ for identified readers. PUT reactions/{entry}/ with emoji replaces reaction for verified subject or browser ID. POST widget/entries/{entry}/feedback/ with message and request_id returns 201 on Intake creation or 409 when unavailable. Retain text for retry. Require current key for all widget operations, recheck visibility and reject anonymous feedback.
- At each level allow empty audience rules or intersection with verified keys. Prune invisible children then empty parents before serializing any counts, metadata or assets. Public readers have no keys. GET assets/{id}/ checks live visible references or preview rights before streaming private bytes. Use authenticated blob fetch for restricted widget images. No external image sources or durable public storage URLs.
- Return no-store for reader responses. On user change, expiry, logout or key replacement clear rendered content and local in-memory state, abort stale requests and reload. Revalidate on reopen and page restoration.

## Workspace event

Emit release.published once per edition with event_id, workspace_id, release_id, edition_id, published_at and stable URL. Consume by event_id in workspace notification handling. Exclude restricted content and subscriber information.
