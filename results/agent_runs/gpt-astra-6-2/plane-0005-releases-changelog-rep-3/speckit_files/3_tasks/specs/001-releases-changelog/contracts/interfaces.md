# HTTP and integration contracts

Proposed routes use DRF trailing slashes for JSON APIs. UUIDs identify releases and entries. All mutation responses return the committed revision. For editorial edits accept an expected revision and return 409 on stale edits. Reject invalid fields with 400, unauthorized actions with 403 and out-of-scope resources with 404. Public errors conceal whether restricted objects exist.

## Workspace and automation

Relative to `/api/workspaces/{slug}/`, require an authenticated Plane session and active Member or Admin.

| Method and suffix | Inputs and result |
| --- | --- |
| GET, POST releases/ | Filter by status, contributing project, owner and target date/range. Order parsed versions numerically descending, then target date descending, with unparsed last and UUID tie breaker. Exclude archived by default. Create from name, version, target date; 201 returns owned draft. |
| GET, PATCH releases/{id}/ | Return authorized release detail, rows and revision. Edit name/version at every status; other editorial changes apply to unpublished releases. Owner, editor or admin manages content. |
| PUT, DELETE releases/{id}/editors/{member}/; POST releases/{id}/transfer/ | Only owner; validate active eligible member, atomically replace owner on transfer. |
| GET releases/{id}/item-search/; POST releases/{id}/items/resolve/ | Search active project memberships. Resolve JSON object with values array of identifiers or Plane item URLs. Scope by workspace before matching project identifier/sequence or URL issue identity. Max 500 inputs including repeats; reject excess before writing. Return added rows, already-present/duplicate values and unresolved input positions. Unknown, malformed and foreign values share the same unresolved representation. |
| DELETE releases/{id}/items/{entry}/; PATCH releases/{id}/items/{entry}/ | Remove placement or edit section, order and audiences. Expose identifier, title, state, assignees, labels and effective note, including suggestion label. Other releases retain their own placements. |
| PUT releases/{id}/items/{entry}/note/ | Accept rich text; bind issue from authorized placement. Save canonical note, activity and revision together. Work-item detail/peek uses the existing project-scoped issue update permission for the same field. |
| POST, PATCH, DELETE releases/{id}/sections/[{section}/] | Manage ordered sections, introduction and audiences. Reorder placements atomically; deleting nonempty sections requires moving their placements. |
| POST releases/{id}/images/; GET releases/{id}/images/{image}/ | Submit multipart upload/paste or source URL; 202 returns job/asset ID. Editor polls status for ready/placeholder or actionable private failure. |
| POST releases/{id}/{action}/; GET releases/{id}/history/ | submit, approve, return (comment), schedule (local time, IANA zone, offset when ambiguous), unschedule, publish and archive follow the model transitions. Reject nonexistent wall times and inconsistent offsets. Repeated publish returns existing announcement. History paginates chronologically with actor and UTC time. |
| GET, PATCH changelog-settings/; POST changelog-settings/rotate-widget-key/ | Workspace admin manages branding, enablement, label map, approvers/policy, feedback project, audience definitions, internal source subset and embed controls. Return workspace-specific snippet on enablement; expose signing credential only through protected admin setup/rotation. |

Mirror create and bulk resolve at `/api/v1/workspaces/{slug}/releases/` and `…/releases/{id}/items/resolve/` using existing X-Api-Key authentication, throttles and effective actor checks. Apply credential workspace restrictions before lookup. Emit one logical workspace webhook event `release.published` with stable event ID, workspace/release/announcement IDs, snapshot revision, scheduled and actual instants. Delivery retries reuse the event ID.

## Public and preview

Space serves `/{slug}/changelog`, `/{slug}/changelog/{version-slug}` and `/{slug}/changelog/feed.xml`. SSR must preserve the visible canonical URL, HTTP status and cache policy. Resolve historical aliases only after visibility checks. RSS 2.0 returns full sanitized public HTML for the latest 50 eligible releases with stable announcement GUIDs and scheduled time as pubDate when applicable. Lists sort newest first. Corrections update titles, links and page/feed content in place.

Under `/api/public/workspaces/{slug}/changelog/` expose list, detail and authorized image reads. Render a path only if each restriction set is empty or intersects the current verified audience keys; anonymous page, feed and mail have an empty set. Omit empty targeted groups, fully targeted releases, hidden assets, identifiers, counts and metadata before pagination or serialization. A reader must see at least one eligible entry for an entry-bearing release to appear. Return 404 for archived, disabled or inaccessible resources. Session preview overlays permitted working revisions with a Preview ribbon on list/detail/widget only. Preview and personal responses use private no-store, including errors.

POST subscriptions/ with email returns a generic 202. Confirmation token is single-use and expires after 48 hours. One-click unsubscribe POST is idempotent and revokes pending deliveries; include an unsubscribe link and standard one-click mail headers. Feed and email always use public projections. Raw source URLs never enter reader responses.

## Widget

Admin snippet identifies Space origin, workspace and key matching `^pcw_[0-9a-f]{32}$`. Load a Plane-hosted badge and panel using host color preference. Require the current key on each workspace widget read, interaction, conditional request and widget asset fetch. On rotation discard the old panel data on its next validation. Revalidate on open/focus. Return 404 for invalid/mismatched keys. 

Customer backend signs the following claims with its workspace reader-signing secret. Supply runnable integration examples in customer setup using Node (jose) and Python (PyJWT); both use the same contract. Examples below take verified customer fields on the server.

```js
const token = await new SignJWT({ email, name, audiences })
  .setProtectedHeader({ alg: "HS256" }).setSubject(customerUserId)
  .setAudience(changelogId).setIssuedAt().setExpirationTime("1h")
  .sign(new TextEncoder().encode(process.env.PLANE_CHANGELOG_SECRET));
```

```python
now = int(time.time())
token = jwt.encode({"sub": customer_user_id, "aud": changelog_id,
                    "email": email, "name": name, "audiences": audience_keys,
                    "iat": now, "exp": now + 3600},
                   os.environ["PLANE_CHANGELOG_SECRET"], algorithm="HS256")
```

Pass assertion in memory to the expected iframe origin, then as bearer on widget API requests. Validate claim types, subject, workspace changelog audience, issue time, expiry and maximum 24-hour lifetime. Absent/invalid/expired assertions receive anonymous content and actions. Session preview uses a separately validated Plane session, with a short-lived one-time session-bound handoff through a first-party Space window when embedded cookies are unavailable.

| Widget action under changelog/widget/ | Contract |
| --- | --- |
| GET entries/ | Return latest 20 visible entries, stable IDs, allowed images/counts, personal unread count and current reaction. Filter before limit; keep personal state out of shared cache. |
| PUT entries/{entry}/read/ | Opening visible entry idempotently records receipt for current reader. |
| PUT entries/{entry}/reaction/ | Set current emoji; upsert by reader/entry. Anonymous browser identity supported. Return visible aggregate. |
| POST entries/{entry}/feedback/ | Require verified identity, visible entry, request ID and message. Create linked Intake item titled “Feedback on <release> — <entry>” in configured project. Return receipt; retry returns same receipt. Missing/disabled Intake yields an actionable unavailable response. |
