# Versioned API Contract

Proposed routes extend Zulip `/api/v1` using existing REST authentication, JSON success/error envelopes and feature-level discovery. The server supplies beta and transfer capability flags. Apply identical authorization to requests from web settings and API clients.

| Method and path relative to /api/v1 | Request and outcome |
| --- | --- |
| GET /channel-feeds | Optional channel ID filter. Return safe projections for accessible channels only, including a channel-filtered list for subscribers. |
| POST /channel-feeds | Accept complete settings. Requires configured creation permission and destination eligibility. Return created feed after initial fetch and transactional delivery. |
| POST /channel-feeds/preview | Accept proposed settings for a new feed or `feed_id` plus edits. For existing feeds authorize maintenance, then apply the same field and destination checks as update. Return up to three rendered items or controlled fetch status and diagnostics. Preview has no persisted effects. |
| PATCH /channel-feeds/{feed_id} | Accept changed settings including pause or resume. Revalidate new destinations, company-network changes and resulting credentials. Return updated safe projection. |
| DELETE /channel-feeds/{feed_id} | Stop and delete the feed, returning standard success. |
| POST /feed-links | Accept backend narrow operators, format (`atom` default, `json`), and scope (`personal` default, `public`). Require an active authorized user including guests for personal scope. Public issuance requires a web-public channel or topic. Return reader URL. |
| POST /feed-links/reset | Advance caller's personal generation and audit the reset. |
| GET /channel-feeds/export | GA, owner or administrator. Return OPML 2.0 attachment with safe definitions. |
| POST /channel-feeds/import | GA, owner or administrator. Accept bounded OPML upload and optional fallback channel ID. Return indexed results with created ID and state or a typed per-entry error. Invalid documents fail before creating entries. |

Settings include `name`, `url`, `channel_id`, `topic`, `interval_minutes`, `auth_method` (none, URL userinfo, Basic, named header token), method-specific write-only fields, `company_network` and `paused` where applicable. Name and topic default to parsed feed title. Private settings omitted from a patch are retained. Validate allowed header names and values, and disallow overriding transport or routing headers. Operators alone configure approved internal destinations. Realm owners and administrators may set or clear company mode within that approval.

List and mutation responses expose feed ID, display name, source host, safe address where useful, channel ID, topic, creator, interval, auth method/configured indicators, company-network flag, pause status and safe last-fetch status. Serialize no query values, Basic username/password, header value or address credentials. Preview returns status and a controlled error, with up to 2,000 characters of permitted plain-text excerpt when safe. Notices use the same policy with a 500-character limit. Unknown or inaccessible identifiers use Zulip's access error conventions without disclosing hidden entries.

The maintainers are the creator, current destination subscribers and realm owners/administrators, subject to active-user and applicable channel access checks. Destination changes independently check new-channel access and whether Feed Bot delivery can be established. Event payloads invalidate affected channel lists by channel ID for currently eligible recipients. Publish independently to each destination audience after commit. Refresh or clear open lists when permissions change.

OPML uses standard outline `text`/`title` and `xmlUrl` attributes where present and Zulip namespaced destination/settings attributes. Accept nested feed-reader outlines without Zulip metadata, applying the chosen fallback and standard defaults. Mark private settings for restoration with no inherited approvals or credentials. Reject unresolved destinations per entry. Import each valid entry independently so an invalid entry cannot roll back unrelated entries.
