# Channel Feeds interface contracts

These are proposed routes. Register management operations in `zproject/urls.py` under `/api/v1`, using Zulip's usual parameter validation, JSON success/error envelopes and session or API-key authentication. Apply capability, realm, channel access and management checks server-side on every operation.

| Method and path | Inputs | Success |
| --- | --- | --- |
| GET /channel_feeds | Optional channel_id | feeds array restricted to visible destinations |
| POST /channel_feeds/preview | Proposed settings or authorized feed_id with a partial edit | Up to three formatted items, resolved defaults and safe fetch status. An unreachable response can enable an admin-only company-network retry. |
| POST /channel_feeds | Settings | Created feed projection after initial delivery |
| PATCH /channel_feeds/{id} | Any subset of editable settings | Updated projection. Pausing and resuming use paused. |
| DELETE /channel_feeds/{id} | Feed ID | Success after cancelling future work |
| POST /users/me/feed_links | Structured narrow, personal or web-public mode | Absolute HTTPS reader URL; spectators use POST /channel_feed_links/public with the same narrow input and no credentials. Validate spectator access before issuing a public binding. |
| POST /users/me/feed_links/reset | No parameters | Success when the new generation commits |
| GET /channel_feeds/export | Administrator session or credentials | OPML 2.0 XML download |
| POST /channel_feeds/import | OPML file, eligible fallback channel_id | Per-outline status, feed ID when created, missing field names or safe error |

Create and edit accept channel_id, name, topic, interval_minutes, source_url, auth_method (none, URL token, Basic or named header), relevant replacement fields, company_network and paused. Default interval is 15. Use `{feed_name}` and `{author}` for topic substitutions, falling back to feed name for absent authors. Apply normal channel topic requirements and length limits after substitution. Reject malformed templates, forbidden headers, mismatched credential fields and unauthorized destination changes. A URL change across origins with prior credentials requires an explicit fresh auth choice. On a company feed only an administrator may approve an origin or audience change. Preview using saved secret material follows the same restrictions as an edit.

Return id, channel_id, name, display host, topic, interval, auth method, company designation, creator ID, pause/completeness and safe health status. Never return stored username, private URL, header value or password. For parse errors include HTTP status and up to 2,000 inert characters only if safe. Use a fixed omission explanation for private or indeterminate bodies. A missing response has a connection error. Use standard validation errors for invalid inputs, permission errors for a known unauthorized operation and indistinguishable missing-object responses for inaccessible IDs.

Register data and typed `channel_feed` events use the same projection. For moves send remove (ID only) to old-only viewers, add to new-only viewers and update to continuing viewers. Resolve audience and queue after successful commit using Zulip's event machinery. Subscription and permission changes must also evict inaccessible rows or fetch newly visible state. Creators retain management rights subject to destination visibility for disclosure. An authorized creator can pause/delete by known ID without receiving an inaccessible channel's metadata. Administrative operations and current destination subscriber checks are independent of permission to create a new feed.

## Reader HTTP

A personal URL has the form `https://<realm-host>/feed/<encoded-narrow>.atom?u=<user-id>&sig=<signature>`. Use the narrow path components from Zulip's URL codec, including empty-topic escaping. Define the empty narrow as `/feed/.atom`. Use Django signing with a dedicated salt over an unambiguous tuple of realm ID, user ID, reset generation and exact immutable encoded narrow. Both suffixes use the same signature. Validate path encoding and reject duplicate/partial credentials, unknown syntax, malformed signatures and foreign or inactive identities with 404. Never log query credentials or narrow search strings, including in proxy access logs. Ignore ambient cookies on reader requests.

Unsigned GET supports exactly a positive web-public channel, optionally a topic and its validated binding. Enforce spectator access for both realm and channel on each request. A signed request may use any accessible narrow, including a guest's DM or search. Resolve the originally authorized binding to the current destination without revealing an inaccessible move. Empty accessible result sets return 200 for a valid personal URL, or 304 if that exact empty representation still matches.

Return Atom (`application/atom+xml`) or JSON Feed 1.1 (`application/feed+json`). Most recent 50 in descending message order, with stable realm/message identity, absolute Zulip permalink, sender and avatar, UTC timestamp and rendered HTML. Escape XML/JSON through their serializers. Preserve attachment access controls. A message edit replaces the same item, deletion removes it. Use a deterministic feed updated timestamp, including for empty results. Internal cache entries expire within 300 seconds. Return an ETag for the exact representation and require revalidation with private, no-cache response directives. Validate authorization and select the current representation before comparing If-None-Match.

## Web surfaces and GA interchange

Organization settings → Channel feeds exposes the group permission to owners/admins and creation to permitted members. Channel menu → Add a feed opens the same form with destination selected. Channel settings → Feeds shows the safe projection, building icon with accessible label, and authorized controls. Edit fields show replacement controls for saved secrets. The responsive message view menu offers Copy feed link and a separately labeled public link when eligible. Visitors see the public action only. Personal settings → Feeds offers Reset my feed links and explains its effect across readers.

Use OPML version 2.0 with nested outline traversal, ordinary reader text/title and xmlUrl attributes, and a documented Zulip XML namespace for the portable fields in the data model. Accept standard RSS outlines using defaults. Limit uploads to 2 MB and 1,000 entries, disallow external entities and network access during parsing. Match channel names with Zulip's realm-local case-insensitive lookup, use the chosen fallback for missing names, and reject ineligible destinations. Export XML without URLs of uncertain secrecy; retain the outline, auth method and a missing-address indicator.
