# Releases and Changelog API Contract

This is the feature-level contract for implementation. Management routes use the existing authenticated `/api/` stack, integrations use the API-key `/api/v1/` stack, and customer-facing anonymous routes use the public `plane.space` stack under `/api/public/`. The exact route modules should follow the corresponding existing `plane.app.urls`, `plane.api.urls`, and `plane.space.urls` groupings.

All JSON requests and responses use UTF-8. UUIDs are strings. Date-times are RFC 3339 with an explicit offset and normalized to UTC for storage. List endpoints use Plane pagination conventions. All writes enforce workspace membership and feature object permissions on the server; client visibility is not an authorization boundary.

## Common response and error shape

Successful mutations return the updated resource or a documented operation result. Validation and authorization errors use DRF status codes and the Plane error envelope.

| Status | Meaning |
|---|---|
| `400` | Invalid field, transition, token claims, or batch input |
| `401` | Missing or invalid session, API key, subscription token, or widget identity |
| `403` | Authenticated user is not a workspace member/editor/approver or feature rollout is disabled |
| `404` | Resource is outside the authorized workspace, unpublished/archived public release, or unknown public slug |
| `409` | Duplicate or concurrent lifecycle transition that cannot be applied to the current state |
| `429` | Anonymous subscription, confirmation, reaction, feedback, or widget endpoint rate limit |

## Authenticated workspace management

**Authentication**: Plane session. Workspace Members and Admins may access the Releases area. Guests are denied. Owner/editor checks apply to release mutations; designated approvers and workspace admins may decide review actions, except the release owner cannot approve their own release.

### Release collection and detail

| Method and path | Behavior |
|---|---|
| `GET /api/workspaces/{workspace_slug}/releases/` | List with filters `status`, `project`, `owner`, `target_date`; semantic versions sort numerically before target-date fallback. |
| `POST /api/workspaces/{workspace_slug}/releases/` | Create draft `{name, version, target_date}`; creator becomes owner. |
| `GET /api/workspaces/{workspace_slug}/releases/{release_id}/` | Return management detail, editors, sections, items and lifecycle metadata. |
| `GET /api/workspaces/{workspace_slug}/releases/{release_id}/preview/?surface=changelog\|release\|widget` | Return an audience-filtered preview projection for the requested surface, including a Preview marker. Requires a Member/Admin who can open the release; set `Cache-Control: private, no-store`. |
| `PATCH /api/workspaces/{workspace_slug}/releases/{release_id}/` | Update name, version, target date, item order/content metadata, and release settings allowed in current state. |
| `GET /api/workspaces/{workspace_slug}/releases/{release_id}/activity/` | Paginated activity with actor and timestamp. |
| `POST /api/workspaces/{workspace_slug}/releases/{release_id}/editors/` | Add a workspace Member/Admin by `member_id`. |
| `DELETE /api/workspaces/{workspace_slug}/releases/{release_id}/editors/{member_id}/` | Remove release editor; owner cannot be removed through this route. |

Release detail returns `status`, `published_at`, `scheduled_at`, `approval_required`, and current item/section state. It may include unpublished item metadata only for authorized workspace members. Public responses use the snapshot schema below instead.

### Batch item resolution and release editing

`POST /api/workspaces/{workspace_slug}/releases/{release_id}/items/bulk/`

```json
{
  "values": ["APP-42", "https://plane.example/acme/project/issues/APP-43"]
}
```

`values` accepts 1–500 identifier/link strings. The response separates successfully added and already-present items from unresolved values while preserving input values for correction:

```json
{
  "added": [{"release_item_id": "uuid", "issue_id": "uuid", "identifier": "APP-42", "section": "Fixed"}],
  "existing": [],
  "unresolved": [{"value": "missing-value", "reason": "not_found"}]
}
```

Only issues in the release workspace resolve. Duplicate values and an item already in that release are not duplicated. Existing cross-project items can be managed without granting project membership.

| Method and path | Behavior |
|---|---|
| `PATCH /api/workspaces/{workspace_slug}/releases/{release_id}/items/{release_item_id}/` | Update section, order, audience target, or saved note. Note writes update the Issue release note and issue activity. |
| `DELETE /api/workspaces/{workspace_slug}/releases/{release_id}/items/{release_item_id}/` | Remove association before publication; does not remove the issue or its note. |
| `POST /api/workspaces/{workspace_slug}/issues/{issue_id}/release-note/` | Create/update rich-text note from work-item detail/peek for a user with issue edit rights; max 2,000 characters. |

Management item shape includes issue identifier, title, state, assignees, labels, saved `release_note`, and a `release_note_draft` when saved note is empty. Draft text is derived from title and first description paragraph and is never persisted automatically.

### Sections and workspace settings

| Method and path | Behavior |
|---|---|
| `POST /api/workspaces/{workspace_slug}/releases/{release_id}/sections/` | Create a release section with name, optional introduction and order. |
| `PATCH /api/workspaces/{workspace_slug}/releases/{release_id}/sections/{section_id}/` | Rename, reorder, edit introduction, or set audience target. |
| `DELETE /api/workspaces/{workspace_slug}/releases/{release_id}/sections/{section_id}/` | Remove section only when items are moved or mapped to another section. |
| `GET /api/workspaces/{workspace_slug}/changelog-settings/` | Read workspace changelog configuration. |
| `PATCH /api/workspaces/{workspace_slug}/changelog-settings/` | Admin-only update of enablement, branding, approval policy, section map, approvers, feedback project, image host allowlist and widget enablement. |
| `GET/POST /api/workspaces/{workspace_slug}/audiences/` | Admin-only list/create audience `{key, display_name}`. |
| `PATCH/DELETE /api/workspaces/{workspace_slug}/audiences/{audience_id}/` | Admin-only update/delete audience; keys are unique per workspace. |
| `POST /api/workspaces/{workspace_slug}/changelog-settings/widget-credential/rotate/` | Admin-only generate replacement credential. Return raw credential once; old identity tokens fail immediately. |

### Lifecycle actions

All lifecycle action routes require release owner/editor except review decisions, which require configured approver or workspace Admin.

| Method and path | Request | Result |
|---|---|---|
| `POST .../submit/` | `{}` | Draft requiring review becomes `in_review`; emits activity. |
| `POST .../approve/` | `{"comment": "..."}` | Eligible submitted release becomes `approved`; owner cannot approve own release. |
| `POST .../return/` | `{"comment": "..."}` | Submitted release returns to `draft`; comment is required and recorded. |
| `POST .../publish/` | `{}` | Publishes immediately if approval rules permit; returns every image-copy failure. Failed images are omitted from the public snapshot rather than hotlinked, and remain repairable by an editor. |
| `POST .../schedule/` | `{"publish_at": "2027-04-20T09:00:00-07:00", "timezone": "America/Los_Angeles"}` | Schedules an eligible release. Server stores an absolute instant and returns normalized `scheduled_at`. |
| `POST .../unschedule/` | `{}` | Returns to `approved` or the eligible patch-release `draft` state. |
| `POST .../archive/` | `{}` | Owner or workspace Admin archives a published release. |

Scheduled work rechecks eligibility, current workspace settings and release status before publication. Publish/edit/archive actions invalidate public caches. Publishing queues one email per confirmed subscriber; later edits to a published release do not queue another email.

Each publication also emits one workspace `release.published` notification for configured integrations after the transaction commits. The event includes release/workspace identifiers, public URL, version and publication time; it excludes audience-restricted notes and is deduplicated by release publication.

Remote image copies are prepared with bounded SSRF-safe fetches before publication. A publish/schedule request with image copies still pending returns `409` and the current preparation status. Once every copy attempt has completed, successful assets enter the snapshot; failed images are omitted rather than hotlinked, with source and response diagnostics returned to management and recorded in activity. Failed images do not prevent publication and remain repairable by an editor.

## API-key integration operations

**Authentication**: Existing `X-API-Key` authentication under `/api/v1/`. Use the same workspace and release authorization service as session endpoints, with the API key's authorized user as actor. No integration call bypasses membership or release owner/editor checks.

| Method and path | Behavior |
|---|---|
| `GET/POST /api/v1/workspaces/{workspace_slug}/releases/` | List/create release on behalf of authorized user. |
| `POST /api/v1/workspaces/{workspace_slug}/releases/{release_id}/items/bulk/` | Add/resolve up to 500 workspace work-item identifiers or links. |
| `PATCH /api/v1/workspaces/{workspace_slug}/releases/{release_id}/` | Update fields allowed to the actor for the current lifecycle state. |

Integration-created releases use identical defaults, audit activity, duplicate handling, and validation as interactive management requests.

## Public changelog and feeds

**Authentication**: Anonymous. These paths must only return a release when changelog is enabled, status is `published`, it is not archived, and the requested content is public under audience rules. Scheduled content is never exposed before publication. Preview is never accepted on the anonymous endpoints.

| Method and path | Behavior |
|---|---|
| `GET /api/public/workspaces/{workspace_slug}/changelog/` | Return branding and latest published, non-archived releases newest first. |
| `GET /api/public/workspaces/{workspace_slug}/changelog/releases/{release_slug}/` | Return a public release snapshot with public reaction counts; return `404` if unpublished, archived, disabled, or unknown. |
| `GET /api/public/workspaces/{workspace_slug}/changelog/feed.rss` | RSS 2.0 for up to 50 latest releases with full public notes. |
| `GET /api/public/workspaces/{workspace_slug}/changelog/feed.atom` | Atom 1.0 for the same release selection and content. |

Feed `pubDate`/`published` uses `scheduled_at` when the release was scheduled, otherwise its actual publication instant. XML content uses the same audience-filtered public snapshot as JSON. Public release pages and feeds omit audience-restricted sections and entries. A release with no public content may be omitted from lists/feeds while its direct page returns not found.

The public UI routes in `apps/space` render the workspace changelog and release pages from these endpoints. A signed-in Member/Admin with permission to open a release can request preview through the authenticated management API and see a visible Preview state; preview responses set private/no-store cache headers and are not reachable through feeds, emails, or anonymous public APIs.

## Email subscription endpoints

| Method and path | Behavior |
|---|---|
| `POST /api/public/workspaces/{workspace_slug}/changelog/subscriptions/` | Accept `{email}` and send a double-opt-in confirmation message; generic response avoids revealing subscriber existence. |
| `GET /api/public/changelog/subscriptions/confirm/{token}/` | Confirm an unexpired token (48-hour TTL), then show a completion page. |
| `GET /api/public/changelog/subscriptions/unsubscribe/{token}/` | One-click unsubscribe from future sends; does not require sign-in. |

Only confirmed, non-unsubscribed subscribers receive publication mail. Delivery is unique per subscriber/release and uses the public projection. Rate limits apply to subscription and token endpoints. Confirmation and unsubscribe tokens are random, expiring/rotatable as appropriate, and never logged.

## Widget API

The customer embeds the widget from `apps/space`. A time-limited signed identity JWT is supplied by the customer's server when a reader is identified. The JWT includes a stable external `sub`, `workspace`, `audience_keys`, `iat` and `exp`, with an expiry no more than 15 minutes after issue. The workspace credential is never embedded in browser code. Anonymous readers may fetch public entries and react, but cannot submit feedback.

| Method and path | Behavior |
|---|---|
| `GET /api/public/workspaces/{workspace_slug}/changelog/widget/` | Return widget branding, up to 20 visible published entries, reaction counts and personal unread count. Optional `Authorization: Bearer {identity_jwt}` enables audience personalization. |
| `POST /api/public/workspaces/{workspace_slug}/changelog/widget/read/` | Identified reader marks visible entry IDs read; returns updated unread count. |
| `POST /api/public/workspaces/{workspace_slug}/changelog/widget/entries/{entry_id}/reactions/` | Accept one reaction for the current identified subject or anonymous visitor token per entry. |
| `POST /api/public/workspaces/{workspace_slug}/changelog/widget/entries/{entry_id}/feedback/` | Identified reader only; accept feedback body, create a linked issue in the configured feedback project, and return feedback/issue references. |

Each request revalidates token signature, expiry, workspace, widget enablement, current audience keys and content visibility. Client-supplied audience arrays are never trusted without a valid token. Per-reader state uses a digest of the external subject; cache keys for personalized results include reader/audience identity or bypass shared caches. Credential rotation invalidates tokens signed with the old value.

## Public visibility invariants

1. Anonymous JSON, RSS/Atom, email, and widget responses share the same published snapshot and audience filter.
2. A release is eligible only after its lifecycle transition to `published`; a due but unapproved release remains private.
3. Archived releases and entries disappear from current pages, feeds, and widget responses; direct release pages return `404`.
4. Preview is authenticated, workspace-authorized, marked as Preview, and never shared-cacheable.
5. A containing release/section audience restriction composes with entry restrictions. Any selected audience at each restricted level is sufficient.
6. Public output never includes issue internal description, source-only fields, subscriber address/token, reader token, credential, or release activity.

