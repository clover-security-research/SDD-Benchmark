# API Contracts: Releases and Public Changelog

The contract is additive to the existing Django REST API. Authenticated authoring uses the `plane.app` route family (`/api/`); public changelog and widget delivery use the `plane.space` family (`/api/public/`). Route names and payload fields below are the feature-level contract; serializers should follow existing Plane response conventions.

## Authentication and Common Rules

- Authenticated workspace operations require the existing Plane session and an active workspace Member/Admin. Guests receive `403` for all Releases operations. Owners, invited editors, and workspace Admins may edit a release; only Admins configure workspace-wide settings and approvers.
- Public page, release, and feed reads do not require authentication and return published public content only. Anonymous readers never receive targeted data, previews, scheduled releases, or archived releases.
- Preview is a separate session-authenticated read that verifies workspace and release permissions and marks the response `preview: true`. The public read path never accepts a client-supplied preview flag.
- Widget identity exchange is server-to-server: customer backend supplies the workspace widget key and reader claims; API returns a signed, short-lived token (maximum 24 hours). The browser sends that token to widget endpoints. Invalid, expired, or rotated-generation tokens are treated as anonymous and cannot read targeted entries or identified unread state.
- Use `400` for invalid payload/transition, `401` for missing/invalid required authentication, `403` for insufficient workspace/release permissions, `404` for unknown or intentionally hidden public resources, `409` for duplicate/conflicting state, and `429` for throttled public actions.
- Public responses must be safe for CDN caching with bounded freshness and invalidation on publication/edit/archive. Preview, identity exchange, reader-specific entries, subscriptions, reactions, and feedback use private/no-store cache policy.

## Authenticated Workspace API

| Method and path | Purpose | Key contract |
|---|---|---|
| `GET, POST /api/workspaces/{slug}/releases/` | List/create releases | List accepts status, project, owner, target date, and sort filters. Create assigns caller as owner. Ordering is parsed semantic version descending, target date ascending, then unparsed versions. |
| `GET, PATCH, DELETE /api/workspaces/{slug}/releases/{release_id}/` | Read/update/archive release | `DELETE` is not a hard delete; owner/Admin archive action hides the release publicly. Patching published details refreshes its snapshot without resending email. |
| `POST /api/workspaces/{slug}/releases/{release_id}/items/` | Add one or more issues | All issues must belong to the workspace. Same issue may be included in another release. |
| `POST /api/workspaces/{slug}/releases/resolve-items/` | Resolve pasted IDs/links | Accepts 1–500 entries; returns `resolved[]`, `unresolved[]`, and `duplicates[]`. Does not add unresolved or cross-workspace items. |
| `PATCH, DELETE /api/workspaces/{slug}/releases/{release_id}/items/{item_id}/` | Edit order/section/audience/note override or remove | Note edits update the shared Issue Release note and write Issue and Release activity. |
| `POST /api/workspaces/{slug}/releases/{release_id}/sections/` and `PATCH, DELETE .../sections/{section_id}/` | Manage sections and introductions | Section and item ordering is stable and included in preview/snapshot. |
| `POST /api/workspaces/{slug}/releases/{release_id}/editors/` and `DELETE .../editors/{member_id}/` | Invite/remove editors | Only active workspace Members/Admins can be assigned. |
| `POST /api/workspaces/{slug}/releases/{release_id}/transfer-ownership/` | Transfer ownership | Target must be active workspace Member/Admin; records actor and timestamp. |
| `POST /api/workspaces/{slug}/releases/{release_id}/submit/` | Submit for approval | Allowed when approval applies; enters `in_review`. |
| `POST /api/workspaces/{slug}/releases/{release_id}/approve/` | Approve | Approver only; owner cannot approve own release. |
| `POST /api/workspaces/{slug}/releases/{release_id}/return/` | Return to draft | Approver supplies a comment. |
| `POST /api/workspaces/{slug}/releases/{release_id}/schedule/` | Schedule publication | Accepts local date/time and IANA timezone; stores UTC instant. Validates approval/patch policy. |
| `POST /api/workspaces/{slug}/releases/{release_id}/publish/` | Publish now | Applies lifecycle eligibility and creates/refreshes snapshot; first publication queues email and event work once. |
| `POST /api/workspaces/{slug}/releases/{release_id}/unschedule/` | Cancel scheduled publication | Returns to approved, or draft for a parsed non-zero patch release. |
| `GET, PATCH /api/workspaces/{slug}/releases/settings/` | Read/update changelog settings | Admin-only writes. Read returns public widget key and generation, never the private identity key. Key generation returns the embed snippet and new private identity key once. |
| `GET, POST, DELETE /api/workspaces/{slug}/releases/audiences/` | Manage audiences | Admin-only create/update/delete; refuses deletion while referenced or explicitly clears references in a validated transaction. |
| `GET /api/workspaces/{slug}/releases/{release_id}/activity/` | Release audit history | Returns actor, action, time, and safe details in reverse chronological order. |
| `GET /api/workspaces/{slug}/releases/{release_id}/preview/` | Authorized unpublished preview | Session-only, checks release access, and returns visible `preview: true` state. |

The existing issue detail/update API is extended with `release_note_json`/`release_note_html` fields, validated against the 2,000-character limit and normal Issue edit permissions. The editor-facing release-item representation includes issue identifier, title, state, assignees, labels, stored note or a clearly flagged generated draft.

## Public Changelog and Feeds

| Method and path | Purpose | Key contract |
|---|---|---|
| `GET /api/public/workspaces/{slug}/changelog/` | Public changelog listing | Branding plus published, non-archived releases newest first. Excludes every targeted release, section, and item. |
| `GET /api/public/workspaces/{slug}/changelog/releases/{release_id}/` | Public release detail | `404` for scheduled, archived, targeted-only, or unknown release; returns public snapshot, sections, images, and reaction counts only. |
| `GET /api/public/workspaces/{slug}/changelog/feed.rss` | RSS 2.0 | Up to 50 public published releases with full public notes; no scheduled release or targeted content. |
| `GET /api/public/workspaces/{slug}/changelog/feed.atom` | Atom | Same eligibility and content rules as RSS. |
| `POST /api/public/workspaces/{slug}/changelog/subscriptions/` | Start double opt-in | Accepts email; response does not disclose whether an address already exists. Sends confirmation URL expiring after 48 hours. |
| `POST /api/public/workspaces/{slug}/changelog/subscriptions/confirm/` | Confirm subscription | Accepts one-time token; expired/used token does not confirm. |
| `POST /api/public/workspaces/{slug}/changelog/subscriptions/unsubscribe/` | Unsubscribe | Accepts one-click token and suppresses future announcement sends. |

RSS/Atom are XML with the workspace changelog title, canonical release URL, publication timestamp, and full sanitized public body. Reactions expose aggregate counts, never reader identities.

## Widget API

| Method and path | Purpose | Key contract |
|---|---|---|
| `POST /api/public/workspaces/{slug}/widget/identity/` | Customer backend identity exchange | Requires current public widget key plus private identity key, customer user ID, optional name/email, audience keys, and expiry. Rejects expiry beyond 24 hours; responds with Plane-signed token and expiry. Rate limited. |
| `GET /api/public/workspaces/{slug}/widget/entries/` | Widget feed | Requires current public widget key in `X-Plane-Widget-Key`; accepts optional identity token and `after` cursor; returns up to 20 eligible published entries, aggregate reaction counts, unread count for identified readers, and appearance configuration. Anonymous readers receive only untargeted content. |
| `POST /api/public/workspaces/{slug}/widget/read/` | Advance unread watermark | Requires current public widget key and valid identity token; idempotently advances reader `last_seen_at`. |
| `PUT /api/public/workspaces/{slug}/widget/entries/{item_id}/reaction/` | Set/change reaction | Requires current public widget key; accepts one reaction value; identified or anonymous scoped reader key is unique per entry. |
| `POST /api/public/workspaces/{slug}/widget/entries/{item_id}/feedback/` | Send feedback | Requires current public widget key, valid identity token, and configured destination. Creates configured feedback Issue with release association and supplied requester details. Anonymous request returns `403`. |

The public key in the embed snippet is an access identifier, not an identity credential. A rotated key immediately invalidates requests from the old embed key. Widget entries include untargeted records and records whose targeting is satisfied by the verified reader's audience keys, subject to any parent Release/Section targeting. Token audience keys are authoritative; client query parameters cannot add audiences. When identity is missing or invalid, the request follows anonymous eligibility and returns no identified unread count. A rotated identity key or key generation immediately invalidates outstanding identity tokens.

## Publication Event and Email Contract

- On the first committed publication, emit the configured workspace `release.published` integration event with workspace/release identifiers, version, canonical URL, and publication time. Do not include targeted content in the event payload.
- Queue one announcement per confirmed subscriber through Celery. Each email contains the sanitized public rendering and one-click unsubscribe link. A unique release/subscriber delivery record makes retries idempotent.
- Editing a published release refreshes public/feed/widget rendering and invalidates public caches; it does not enqueue another release announcement.
