# Contract: Release Management API (internal, web app)

**Feature**: `001-releases-changelog` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Used by `apps/web` through `packages/services`. Session-authenticated, workspace-scoped, mounted under `/api/workspaces/{workspace_slug}/`. All responses are `private, no-store`.

## Permissions

| Action | Allowed to | Spec |
|---|---|---|
| Any read of releases | Members and admins. Guests get **403** (no access in any form) | FR-059 |
| Create release | Members and admins (creator becomes owner) | FR-003 |
| Edit name, version, items, sections, notes, audiences | Owner, editors, admins | FR-060 |
| Invite or remove editors, transfer ownership | Owner | FR-004 |
| Submit for review | Owner and editors (approval on, minor or major) | FR-062 |
| Approve or send back | Approvers (admins and listed approvers) who are not the owner | FR-022, FR-062 |
| Publish, schedule, unschedule | Owner and editors, when approved, or a patch release in draft or approved | FR-063, FR-023 |
| Archive | Owner and admins | FR-013 |
| Edit a work item's release note | Anyone who can edit that work item, from the work item | FR-061 |
| Edit a release note from the release editor | Owner and editors, regardless of project membership | FR-016 |
| Read publish log | Owner, editors, admins | FR-058 |
| Changelog settings, widget key, identity secret, audiences, approvers, feedback project, image hosts | Admins only | FR-064 |

## Releases

### GET `/releases/`

Query: `status`, `project`, `owner`, `target_date_from`, `target_date_to`, `cursor`.
Sort: parsed version descending, then target date. Unparsed versions sort after parsed ones (FR-002, FR-011, US11-1).

### POST `/releases/`

Body: `{ "name": string, "version": string (<= 40 chars), "target_date": date }`.

- **201** with `status: "draft"` and the caller as owner (FR-003).
- **409** if the version slug clashes with another release in the workspace; the message names the clash (FR-032).

### GET | PATCH | DELETE `/releases/{release_id}/`

- PATCH may change `name` or `version` in any status (FR-012). A change to a published release does not send email (FR-012).
- DELETE is not offered; archive is the only removal path (FR-013).

### POST `/releases/{release_id}/transitions/`

Body: `{ "action": "submit" | "approve" | "send_back" | "schedule" | "unschedule" | "publish" | "archive", "comment"?: string, "publish_wall_time"?: "YYYY-MM-DDTHH:MM", "publish_timezone"?: string }`.

- **200** with the new state.
- **409** if the transition is not valid from the current status, or if the caller is not allowed (approver owns the release, or publish before approval).
- `schedule` requires `publish_wall_time` and `publish_timezone`; the server resolves the UTC instant with `zoneinfo`.
- `publish` returns **202** with the publication id. Publishing completes asynchronously in the copy phase (D7); the status becomes `published` when the publication is `ready`.
- A repeated `publish` for a release already published or publishing returns **200** with the existing publication and does nothing (FR-027).

### Items

#### POST `/releases/{release_id}/items/`

Body: `{ "issue_ids": [uuid] }` (picker) or `{ "identifiers": [string] }` (paste, at most 500, FR-005) or `{ "links": [string] }` (paste of work-item links).

- **201** with `{ added: [...], duplicates: [...], unresolved: [{ input, reason }] }`.
- **413** if more than 500 entries are submitted, with the message "The limit is 500 identifiers per paste." Nothing is added (US1-3).
- Unresolved entries are returned with a reason so the user can correct and re-submit (FR-006).
- Duplicates are added once and reported (FR-010).
- **409** after the release is published (FR-009).

#### DELETE `/releases/{release_id}/items/{release_item_id}/`

- Blocked after publish (FR-009). Removal is logged with the identifier (FR-030).

#### PATCH `/releases/{release_id}/items/{release_item_id}/`

Body: `{ "section_id"?: uuid, "sort_order"?: int, "audience_ids"?: [uuid] }`.

- Moves an item between sections (FR-017) and sets item audiences (FR-051). Allowed after publish for sections and audiences, since those remain editable (Assumptions).

### Sections

- `POST /releases/{id}/sections/`, `PATCH /releases/{id}/sections/{section_id}/`, `DELETE ...`.
- Body fields: `title`, `intro_html` (sanitised; at most 2,000 characters of text), `sort_order`, `audience_ids`.
- Reordering is a PATCH on each section's `sort_order` (FR-017).

### Editors

- `POST /releases/{id}/editors/` body `{ "member_id": uuid }` (owner only, FR-004).
- `DELETE /releases/{id}/editors/{member_id}/` (owner only).

### Activity

- `GET /releases/{id}/activity/` returns entries with actor, time, and verb (FR-030, SC-011). Includes note edits made from the release editor and comments from approve or send-back.

### Publish log

- `GET /releases/{id}/publications/{publication_id}/log/` returns `ReleasePublishLog` rows: image address, status, HTTP status or reason, and the first 200 bytes of the response on failure (FR-057, FR-058).

### Preview

- `GET /releases/{id}/preview/` returns the release in its public shape with `preview: true`. Responses are `private, no-store` (FR-037).

## Release notes on work items

### GET | PUT `/workspaces/{slug}/projects/{project_id}/issues/{issue_id}/release-note/`

- PUT body `{ "html": string }`. The server sanitises it, computes the plain text, rejects more than 2,000 characters with **400** and keeps the caller's text on the client (US2-4).
- Anyone who can edit the work item may PUT (FR-061). Creates an `IssueActivity` row (FR-016).

### Release-editor note edit

- `PUT /releases/{id}/items/{release_item_id}/release-note/` with the same body and limits. Owner and editors may use it for any item in the release, regardless of project membership (FR-016). Writes the same `IssueReleaseNote` row and the same activity entry.

### Draft

- Item responses include `release_note: { html, text, source: "hand_written" | "draft" }`. For `draft`, `text` is the title plus the first paragraph of the description, labelled "Draft from work item" by the UI (FR-015, SC-002).

## Changelog settings (admins)

- `GET | PATCH /changelog/settings/` covers `enabled`, branding, `require_approval`, `section_map`, `feedback_project`, `internal_image_hosts` (FR-031, FR-056, FR-017, FR-048).
- `POST /changelog/settings/rotate-widget-key/` (FR-041). The old key stops working at once.
- `POST /changelog/settings/rotate-identity-secret/` returns the new secret once (FR-043).
- Audiences: `GET | POST /changelog/audiences/`, `PATCH | DELETE /changelog/audiences/{id}/` (FR-050). Deleting an audience removes it from every target and notifies the owner (Edge Cases).
- Approvers: `PUT /changelog/settings/approvers/` (FR-021).
- Non-admins get **403** on every route in this section (FR-064, US11-3).
