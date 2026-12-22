# Beta interfaces

## Authenticated management

Use Zulip JSON success and error conventions under `/api/v1`. These are proposed route names.

| Operation | Input and result |
| --- | --- |
| `POST /channel-feeds/preview` | Unsaved source, auth, designation, destination and optional name/topic, or an existing feed ID with permission-checked overrides. Returns resolved defaults and up to three rendered items. Parse errors return a status and at most 2,000 characters of safe inert text. Connection errors return a safe description. |
| `POST /channel-feeds` | Source settings plus destination stream ID and optional name, topic, interval or paused state. Returns safe feed record. Save fetches afresh, with initial delivery subject to posting eligibility and the requested paused state. |
| `GET /channel-feeds` | Optional destination filter. Returns records for visible channels only, including in the organization settings view. |
| `PATCH /channel-feeds/{id}` | Partial editable fields, including pause/resume and explicit credential replacement or clearing. Missing credential fields preserve existing credentials, subject to original origin binding. Returns updated safe record. |
| `DELETE /channel-feeds/{id}` | Removes the subscription. Previously sent messages remain. |
| `POST /feed-links` | Current narrow, format and requested personal/public mode. Validates and canonicalizes the view. Returns only the requested reader URL. |
| `POST /feed-links/reset` | Rotates the requesting user's generation and records an audit event. |

Management record fields include ID, destination, creator, name, topic template, interval, safe source host, auth mode, credential-configured flag, internal flag, activation state and safe fetch status/time. Source and credential inputs are write-only. Internal designation or source changes for designated feeds require an owner or admin. Management mutations require the spec's actor permission, current destination access and route validation. The eligible creator, admin or current subscriber can maintain a feed. Destinations the actor cannot see are omitted and inaccessible identifiers receive the same response as unknown identifiers.

Use an access-filtered `channel_feed` add/update/remove event carrying the safe record or ID as appropriate. Reconcile lists on channel visibility changes and event reconnect using the same server access rules. Audit records carry feed and actor IDs and changed field names, with designation transitions and reset recorded through dedicated audit types.

## Reader requests

- `GET /feeds/personal/{view_id}/{format}?generation=…&signature=…` uses a realm-bound signature covering owner, view, format, generation and link mode. The durable server descriptor stores the canonical narrow. Authenticate the bearer independently of cookies.
- `GET /feeds/public/{view_id}/{format}` accepts no signing parameters and always runs with anonymous web-public visibility. Both routes return 404 for mixed, incomplete or duplicated signing fields, unknown format/view, wrong organization, revoked generation or deactivated owner. Public destinations must remain web-public. Otherwise-valid personal links with lost access return a valid empty representation.
- Formats are `atom` (`application/atom+xml`) and `json` (`application/feed+json`, JSON Feed 1.1). Include up to 50 newest accessible messages, newest first. Use stable message identity, rendered HTML, sender name and avatar, message timestamp and canonical Zulip permalink. Resolve relative references for external readers and preserve safe rendering. Atom uses an updated timestamp that reflects edits when present.
- Return a representation ETag. Evaluate `If-None-Match` after authorization and current matching-message selection. Unchanged representation returns 304 with no body. Bearer responses require private revalidation and must never enter shared HTTP caches. Log route templates and safe outcomes without bearer parameters.

## Web workflows

Channel menu and organization settings open the same add dialog with an eligible destination selector, source and auth fields, preview, and save. The channel settings Feeds panel shows the safe record, status, creator and building icon for company-network feeds. Manage controls follow server permissions and display replacement inputs empty. Pasteable diagnostics render as text.

Current-view menus offer **Copy feed link** for both formats and offer the unsigned option for explicit web-public channel/topic views. **Personal settings → Feeds → Reset my feed links** confirms a global reset for that user. The RSS integration help page offers a setup action and leaves the existing integration running.
