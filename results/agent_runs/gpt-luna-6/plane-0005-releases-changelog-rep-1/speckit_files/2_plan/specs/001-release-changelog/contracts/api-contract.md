# API Contracts: Releases & Public Changelog

These contracts describe behavior and payload boundaries for implementation. They extend the existing Django URL namespaces: authenticated app APIs under `/api/`, versioned integration APIs under `/api/v1/`, and public reader APIs under `/api/public/`. Use UUIDs for internal record identifiers. All timestamps are ISO-8601 UTC; schedule requests also carry an IANA timezone.

## Authenticated workspace release APIs

Authenticated as a Plane user. Resolve workspace membership on every request. Members and Admins can use Releases; Guests are denied. Mutation permissions are owner/editor/admin-specific as defined in the feature spec.

| Method and path | Contract |
|---|---|
| `GET /api/workspaces/{workspace_slug}/releases/` | List workspace releases; filter by `status`, `project`, `owner`, and `target_date`; sort by parsed version then target date and stable fallback order. Paginate. |
| `POST /api/workspaces/{workspace_slug}/releases/` | Create a draft from `{name, version, target_date?}`. Authenticated creator becomes owner. |
| `GET /api/workspaces/{workspace_slug}/releases/{release_id}/` | Return release, editor/approver workflow data, sections, items, and activity visible to caller. |
| `PATCH /api/workspaces/{workspace_slug}/releases/{release_id}/` | Update editable release properties/content. Published edits refresh the active snapshot atomically. |
| `POST /api/workspaces/{workspace_slug}/releases/{release_id}/items/resolve/` | Accept `{entries: string[]}` with at most 500 identifiers/links. Return successful associations and indexed per-entry errors. Successful entries persist despite malformed/unknown/cross-workspace entries. |
| `DELETE /api/workspaces/{workspace_slug}/releases/{release_id}/items/{item_id}/` | Remove an item only before publication. |
| `PATCH /api/workspaces/{workspace_slug}/releases/{release_id}/items/{item_id}/` | Update section, order, audience targets, or release-item presentation settings. |
| `PATCH /api/workspaces/{workspace_slug}/issues/{issue_id}/release-note/` | Set or clear a rich-text Release note; caller needs issue edit permission or release edit permission for a containing release. Return validation error when normalized text exceeds 2,000 characters. Record issue activity. |
| `POST /api/workspaces/{workspace_slug}/releases/{release_id}/editors/` | Add a workspace Member/Admin editor or transfer owner. Owner/admin permission applies; Guests are rejected. |
| `POST /api/workspaces/{workspace_slug}/releases/{release_id}/submit/` | Submit for review if the release requires approval. |
| `POST /api/workspaces/{workspace_slug}/releases/{release_id}/review/` | Approver submits `{decision: "approve" | "return", comment?}`. Reject approval by the release owner. |
| `POST /api/workspaces/{workspace_slug}/releases/{release_id}/schedule/` | Accept `{publish_at, timezone}`. Require approved status unless the direct-publish patch exception applies. Reject invalid/past schedule values. |
| `POST /api/workspaces/{workspace_slug}/releases/{release_id}/unschedule/` | Restore approved state for review-required releases or draft for eligible direct patch releases. |
| `POST /api/workspaces/{workspace_slug}/releases/{release_id}/publish/` | Publish immediately when eligible. Return 409 for invalid workflow state. Dispatch side effects only after commit. |
| `POST /api/workspaces/{workspace_slug}/releases/{release_id}/archive/` | Owner or Admin only. Remove public availability and append activity. |
| `GET/PATCH /api/workspaces/{workspace_slug}/changelog-settings/` | Get or update branding, approval, section map, feedback project, audiences, trusted internal image hosts, and widget configuration. Admin only for mutation. The private identity key is returned only during initial generation/rotation. |
| `POST /api/workspaces/{workspace_slug}/changelog-settings/widget-credential/rotate/` | Rotate embed identifier and identity verification key pair; invalidate the prior pair immediately. Return the new private signing key once over an authenticated Admin response. |
| `POST /api/workspaces/{workspace_slug}/changelog-settings/audiences/` | Create/update workspace audiences with unique key and display name; Admin only. |

### Resolve response

```json
{
  "added": [
    { "entry_index": 0, "release_item_id": "uuid", "issue_id": "uuid", "identifier": "ENG-42" }
  ],
  "errors": [
    { "entry_index": 1, "entry": "UNKNOWN-8", "code": "not_found", "detail": "Work item was not found in this workspace." }
  ],
  "duplicates": [{ "entry_index": 2, "issue_id": "uuid", "code": "already_in_release" }]
}
```

The API must distinguish malformed input, unknown work item, cross-workspace reference, and duplicate in a stable machine-readable `code`; user-facing text may be localized by the client.

## Public changelog APIs

Anonymous responses require changelog enabled and only serialize published, non-archived, due releases. They contain no audience-targeted content, subscriber information, draft data, or internal image source metadata.

| Method and path | Contract |
|---|---|
| `GET /api/public/changelog/{workspace_slug}/` | Return branding and the latest page of publicly visible releases, newest first, with sections and reaction counts. Exclude targeted release/section/item nodes. |
| `GET /api/public/changelog/{workspace_slug}/releases/{public_slug}/` | Return the active public snapshot for the stable canonical release slug. Return 404 when disabled, not yet published, archived, or otherwise unavailable. |
| `GET /api/public/changelog/{workspace_slug}/feed.xml` | RSS 2.0 feed of latest 50 due published releases with full untargeted notes. Scheduled and audience-targeted content is absent. |
| `POST /api/public/changelog/{workspace_slug}/subscribe/` | Accept `{email}`; create or reuse a pending subscription and send a 48-hour confirmation link. Response does not reveal whether an address is already subscribed. |
| `POST /api/public/changelog/{workspace_slug}/confirm/` | Accept `{token}`; confirm only an unexpired token and return a generic result. |
| `GET /api/public/changelog/{workspace_slug}/unsubscribe/{token}/` | One-action unsubscribe; use a single-use or signed token that does not disclose the address. |
| `GET /api/public/changelog/{workspace_slug}/widget/` | Public widget data for a valid embed identifier; return latest 20 eligible public entries and aggregate public unread/reaction data. |
| `POST /api/public/changelog/{workspace_slug}/widget/identity/` | Accept `{widget_id, identity_token}`; validate signature, workspace binding, expiry (maximum 24 hours), reader ID, and audience keys. Return eligible widget entries and reader-specific unread count. |
| `POST /api/public/changelog/{workspace_slug}/widget/read/` | Accept a valid widget identity and entry IDs to update that reader's read markers. Reject entries outside the reader's audience set. |
| `POST /api/public/changelog/{workspace_slug}/widget/reactions/` | Accept an entry ID and emoji; enforce at most one reaction per reader/entry. Anonymous browser identity uses an opaque client key; identified identity uses the signed reader ID. |
| `POST /api/public/changelog/{workspace_slug}/widget/feedback/` | Identified readers only. Accept `{release_id, entry_id?, message, request_id}` and create an issue in the configured feedback project with reader name/email and release link. Require request idempotency. |

An identified widget request is audience-filtered on the server. A target at the release, section, or item level applies to that content and descendants; where multiple target levels apply, the reader must satisfy each target level. Anonymous widget requests receive only untargeted content. Do not place personalized widget responses in a shared cache; public responses may use a cache key that includes workspace and snapshot revision.

## Preview API behavior

Signed-in Members/Admins with permission to open a release may request a preview representation through the changelog, release page, or widget data path with an authenticated preview context. The response includes `preview: true` and a visible preview state. Preview lookup must bind to an explicit release ID, verify workspace access, and never be returned to an anonymous request. The normal public slug endpoints do not expose draft/in-review/approved/scheduled records.

## Identity token contract

The customer application signs a short-lived JWT server-side with the private RS256 widget identity key. Plane stores and uses the matching public key. The private key must not appear in browser code or the iframe URL. Set the JOSE header to `alg: RS256` and `kid: {widget_id}` so Plane can select the active public key. Required claims:

```json
{
  "iss": "customer-application-id",
  "sub": "stable-customer-reader-id",
  "workspace": "workspace-slug",
  "name": "Reader Name",
  "email": "reader@example.com",
  "audiences": ["beta-customers"],
  "iat": 1797969600,
  "exp": 1798056000
}
```

Verify signature, workspace binding, required fields, and `exp`; reject expiration more than 24 hours after issuance. Treat audience keys as untrusted claims and resolve them only against the workspace's configured audiences. Never return token claims beyond the reader display/contact details needed for an authorized feedback operation.

The iframe loader uses only the public `widget_id`. The customer's backend uses the private key to mint identity tokens; Plane retains only the public verification key. Rotation invalidates existing identity tokens and embed identifiers.

## Release-published event

Extend the existing signed workspace webhook subscription with event name `release.published`. Emit after commit with an idempotency/event ID and a minimal payload:

```json
{
  "id": "event-uuid",
  "type": "release.published",
  "occurred_at": "2026-12-22T18:30:00Z",
  "workspace_id": "workspace-uuid",
  "release": {
    "id": "release-uuid",
    "name": "Winter release",
    "version": "3.4.1",
    "public_url": "https://plane.example/acme/changelog/releases/3-4-1"
  }
}
```

Do not include audience-targeted item content in webhook payloads. Use Plane's existing webhook signing, delivery logs, retry, and secret rotation behavior.

## Common errors and privacy requirements

- `400`: malformed field, more than 500 references, invalid date/timezone, or note over limit.
- `401`: missing/invalid user authentication or invalid/expired widget identity token.
- `403`: workspace role, release role, approver, or audience authorization failure.
- `404`: unavailable public release, disabled public changelog, unknown workspace-scoped object, or cross-workspace object.
- `409`: duplicate/state transition conflict, owner approving own release, or mutation blocked after publication.
- Resolution entries return per-entry errors rather than failing the complete paste request.
- Public/email serializers have explicit allow-lists based on `ReleaseSnapshot`; never serialize ORM models directly.
