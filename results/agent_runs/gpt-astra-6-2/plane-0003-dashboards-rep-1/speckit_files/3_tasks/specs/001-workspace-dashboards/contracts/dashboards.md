# Interface contracts: Workspace dashboards

Proposed first-party DRF routes. Below, W is `/api/workspaces/{slug}`, D is `W/dashboards/{id}`. JSON uses Plane's snake_case convention and UUIDs. Resolve every child through its workspace and dashboard. Return 401 for unauthenticated workspace calls, 404 for invisible or revoked resources, 403 for a disallowed action on a visible resource, 400 for invalid input or limit violations and 409 for revision conflicts. Never partially apply a rejected collection update.

| Operation | Request and result |
| --- | --- |
| GET / POST W/dashboards/ | List visible summaries with capabilities for the sidebar. Admin/member creates from name, description and icon. Return 201 private dashboard. |
| GET / PATCH / DELETE D/ | Authorized viewer gets safe definition and capabilities. Owner/editor patch details and defaults with expected revision. Owner/admin delete returns 204. |
| PUT D/sharing/ · POST D/transfer/ | Owner/admin set audience and grants or supply eligible new owner ID. Admin settings can identify managed reports via a metadata-only management list, without granting data access. |
| POST D/duplicate/ | Any admitted viewer gets 201 and new private dashboard ID. Copy server-side. |
| GET D/project-options/ · POST D/preview/ | Owner/editor gets owner's projects for configuration. Preview validates proposed configuration and uses editor's own scope. |
| POST D/widgets/ · PATCH or DELETE D/widgets/{wid}/ · PUT D/layout/ | Owner/editor writes a type-specific widget or submits all widget IDs with rectangles and expected revision. Return updated revision. |
| POST D/results/ | Batch widget IDs and optional session filters. Return definition revision and ordered typed results. Missing access never provides hidden labels. Use saved defaults when filters are omitted. |
| POST D/widgets/{wid}/{table,drill,csv,png}/ | Accept identical filter context. Drill also takes validated bar/slice selection and a cursor. Selection can only narrow the original relation. Return paginated rows, text/csv or image/png as appropriate. |
| POST D/external-test/ | Owner/editor supplies draft source configuration, or widget ID with retained credential. Return status if available, selected number or failure and redacted first 4 KiB. Never return the saved header value. |
| GET or POST D/digests/ · PATCH or DELETE D/digests/{did}/ | Owner/editor manages schedules and destinations. Return next UTC occurrence and last-send status. |
| POST D/digests/{did}/send/ | Idempotency key identifies a manual invocation. Return 202 with run ID. Send to all subscribed destinations. |
| GET / POST /api/dashboard-subscriptions/{token}/unsubscribe/ | Signed-out confirmation then idempotent unsubscribe for precisely one digest and recipient. |
| POST D/publication/{publish,rotate,disable}/ | Owner/admin, subject to settings. Publish/rotate return fresh public address. Disable revokes prior addresses. |
| GET D/publication/link/ · POST D/publication/embed/ | Published owner/editor can copy page URL or request fresh expiring token and iframe snippet. |
| GET / PATCH W/dashboard-settings/ | Workspace admin manages local switch, internal destinations and sender name. Instance admin manages both instance switches through existing configuration API. |

## Result types

Number carries value and unit. Bar, line and pie/donut carry ordered buckets with display label and numeric value. Interactive bar/slice buckets also have an opaque selection key. Tables carry selected columns and up to 50 matching rows. External results carry number, unit, optional dated numeric history and last-attempt warning, or unavailable if never successful. Editor diagnostics require a separately authorized read. In-app Plane CSV streams underlying accessible items with ID, title, state, assignee and due date. Table and CSV actions for external metrics expose numeric samples. Escape CSV values for spreadsheet use.

## Signed-out contract

GET `/dashboards/{anchor}` and `/embed/d/{token}` render the same aggregate projection. Space calls anonymous read-only endpoints under `/api/public/dashboards/{page|embed}/{credential}/` for report, widget, aggregate table, CSV or PNG. Every operation independently validates current gates, credential, owner scope and widget association. Return 404 on revoked, unknown, expired or disabled access, even on warm assets. Mark responses no-store. Only the embed surface permits framing by the intended wiki hosts.

Anonymous payloads allow only presentation metadata, sanitized chart labels, numeric buckets, totals, units and table counts. Project public-safe category labels server-side and use anonymous buckets for contact-derived labels. A Table with ten reported rows returns a count of ten across JSON, HTML, CSV and PNG. The public serializer accepts no row, item identifier, contact, comment, source, diagnostics, filter or drill fields. Use it before rendering or caching any export.

## Mail contract

Use the workspace display name with the existing sender address. Each destination receives its own message with the same light-mode widget PNGs, inline numbers and one CSV per Table containing its reported rows. The per-digest recipient unsubscribe URL varies by envelope. Preserve opt-outs in scheduled and manual runs. A personal preview uses a digest addressed only to the editor.
