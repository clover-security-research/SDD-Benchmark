# Interface Contracts

Paths below are proposed under existing Plane mounts. Workspace permission and feature availability are checked on each request.

## Web API

| Interface | Behavior |
|---|---|
| `GET/POST /api/workspaces/{slug}/releases/` | Active members/admins list or create. List accepts status, project, owner and target date filters, with paginated parsed-version and target-date ordering as specified. Create accepts name, version and target date and assigns ownership to caller. |
| `GET/PATCH /api/workspaces/{slug}/releases/{id}/` | Detail returns status, permissions, ordered sections, issue projections, approval and schedule metadata. Owners, editors and admins edit content. Published changes are limited to name/version. |
| `GET .../{id}/item-search/`, `POST .../{id}/items/paste/` | Search respects active project membership. Paste takes an array of input strings, rejects more than 500 before writing and returns added entries, already-present entries and input-indexed errors for malformed, unresolved and out-of-workspace entries. Report the latter without returning foreign issue fields. |
| `DELETE .../{id}/items/{placement}/`, `PATCH .../{id}/items/{placement}/` | Remove from unpublished release or update placement, audiences and note. Shared note writes include work-item and release activity. Work-item detail and peek use the existing issue mutation with the added note field. |
| `PATCH .../{id}/sections/`, `PATCH .../{id}/editors/`, `POST .../{id}/transfer/` | Validate ordered sections and introductions, editor membership and new owner. Ownership and editor management belong to owner. |
| `POST .../{id}/actions/{action}/` | Submit, approve, return, publish, schedule, unschedule or archive using lifecycle rules. Return requires a comment. Schedule takes local date, time, IANA zone and DST occurrence when ambiguous. Return updated state and UTC minute. Repeated publication returns the existing result. |
| `GET .../{id}/activity/`, `GET .../{id}/publish-log/` | Activity is available to eligible workspace release viewers. Diagnostics are restricted to owner, editors and workspace admins. |
| `GET/PATCH /api/workspaces/{slug}/changelog-settings/` | Workspace admin manages branding, enablement, review, mapping, approved image sources, audiences and feedback project. Credential actions create/copy embed setup and rotate keys. Instance controls use the existing `/api/instances/` surface. |
| `POST /api/v1/workspaces/{slug}/releases/`, `POST .../{id}/items/` | Automation authenticates via existing API-key conventions and uses the acting user's release permissions and the shared workspace item resolver. |

Use Plane error conventions. Validation errors identify the field or paste input. Conflicting state, schedule generation or slug returns a conflict. Requests crossing workspace boundaries return 404. Release permission failures return 403.

## Space and Widget

- Under the Space base path, `/{slug}/changelog`, `/{slug}/changelog/releases/{versionSlug}` and `/{slug}/changelog/feed.xml` deliver public content newest first. Historical version slugs redirect to the current public URL. Archived, embargoed, targeted-only and disabled releases return 404 on public detail. Empty projections for releases containing only targeted notes do not expose their metadata. RSS includes full public notes for up to 50 releases and a stable GUID.
- Widget embed loads in a Space iframe and uses Space API calls scoped to the workspace and current embed key. Entries return up to 20 visible items, visible reaction counts, an unread count and whether feedback is configured. Keep view and read acknowledgement separate so displaying the badge preserves unread counts. Anonymous unread state may remain browser-local.
- The host backend signs reader ID, email, name, audience keys, issued-at and expiry plus workspace and credential generation. Setup docs show Node and Python backend signing and iframe initialization. Send the assertion through an origin-checked iframe handshake and an authenticated API request, keeping it out of URLs. Invalid identification with a valid embed key falls back to public visibility. An obsolete embed key fails authorization.
- Every targeted ancestor level must match at least one of its audience keys. Apply the same projection to entry lists, counts, reactions, feedback and asset requests. Reaction is an idempotent put for one emoji on a visible entry. Feedback accepts text from identified readers and creates a linked Intake item with verified requester details.
- Preview uses an explicit session-authorized route and release ID, renders a Preview ribbon on page, detail and widget, and has private no-store responses. Sessions lacking access receive no preview metadata. Preview assets follow the same authority.
- Subscription accepts an email, returns a generic acknowledgement, and dispatches a time-limited confirmation. Announcements include public content and an opaque one-click unsubscribe action. Use a public projection and current release URL at dispatch.
- Public cache keys include workspace generation. Any cached reaction counts must update through a consistent count projection or targeted invalidation. Identified and preview payloads and protected assets use private no-store responses. Asset access is resolved anew against current release and changelog state.
