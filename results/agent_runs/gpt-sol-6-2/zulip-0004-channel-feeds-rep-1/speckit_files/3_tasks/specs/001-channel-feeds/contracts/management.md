# Management and web UI contract

The following proposed endpoints sit under `/api/v1` and use Zulip's authenticated request and error conventions. Document request and response schemas in OpenAPI and the API changelog during implementation.

| Interface | Input | Result |
| --- | --- | --- |
| GET /channel_feeds | Optional channel ID | Current content-access-filtered summaries |
| POST /channel_feeds/preview | Creation fields or proposed edit fields with a feed ID | Source title, defaults and up to three rendered samples, or structured fetch error with HTTP status when available and up to 2,000 safe text characters |
| POST /channel_feeds | Source, destination, optional display and auth fields | Created safe summary after verified seed delivery |
| PATCH /channel_feeds/{id} | Changed fields, revision, explicit credential clear or replacement | Updated safe summary, or conflict for stale settings |
| DELETE /channel_feeds/{id} | Feed ID | Removes subscription and schedules authorized removal events |
| GET /channel_feeds/export | Administrator request at GA | OPML 2.0 attachment |
| POST /channel_feeds/import | Administrator uploads OPML and chooses eligible fallback channel | Created, pending and duplicate counts with safe per-entry outcomes |

Creation and edit fields include channel ID, name, address, topic template, interval, authentication mode, write-only Basic username/password or header name/value, and company-network mark. Defaults are source title for name and topic, fifteen minutes and no authentication. Require an eligible visible destination and existing actor send authorization for creation and moves. Current content access is mandatory for list and maintenance. Creators, administrators and destination subscribers can maintain, with owners/administrators alone allowed to set or clear the company-network mark. Treat missing or blank credential fields on edit as retain. Require explicit removal or replacement for an incompatible authentication mode or new origin. Preserve existing settings when verification fails.

Summaries include feed ID, revision, name, host, destination, topic, interval, sanitized fetch status, creator, auth mode, credential presence flags and pause/company-network status. Deliver events after commit to current authorized recipients. On a move, recipients who can see only the old channel get a removal containing the feed ID. Users losing access must remove the row on their existing channel access update. Exclude source credentials from all payloads except authorized write requests.

Provide **Add feed** from the channel menu and organization settings. Link **Feeds** to channel settings. The organization page includes the creation-group setting for owners and administrators. Show a building icon on marked entries, rendered preview samples and safe plain-text errors. Source edits use the same modal and indicate when credentials are already configured. RSS integration help opens that modal with available authorized defaults for a recognized active RSS bot. Confirmation follows ordinary creation and leaves the old poller running.

OPML uses standard outlines and Zulip-specific portable attributes for channel, topic, interval and auth mode. Parse and validate the entire upload before writing; map matching eligible names and apply fallback otherwise. Exact duplicates are skipped, including repeated entries in one file. Missing credential-bearing addresses have an explicit replacement-required marker. Re-establish network approval locally.
