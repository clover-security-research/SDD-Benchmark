# Channel Feeds HTTP Contracts

This is the proposed application-level contract for implementation and API documentation. Routes below are proposed Zulip routes; implementation must document the final route and parameter schemas in `zerver/openapi/zulip.yaml` and the API changelog. Management operations use normal authenticated Zulip API requests. Feed-reader routes do not use a Zulip session.

## Management operations

| Operation | Request | Authorization | Result |
| --- | --- | --- | --- |
| `POST /channel_feeds/preview` | Source URL, optional Basic or header authentication, optional company-network flag and topic template | Authenticated user; organization admin required to request company-network transport | Three newest normalized items. On HTTP/non-feed failure, status and at most 2,000 response characters with credential values redacted; on connection failure, a readable error with no secret values. Does not persist a feed. |
| `GET /channel_feeds?channel_id={id}` | Optional channel ID | User must be able to see the listed channel; organization admins may list all organization feeds | Name, address host, channel, topic, interval, latest status, creator, pause state, network marker, and boolean `has_credentials`; never a username, password, token or ciphertext. |
| `POST /channel_feeds` | `name`, `source_url`, `channel_id`, `topic_template`, `polling_interval_minutes`, auth type and one-time secret fields, optional `on_company_network` | User belongs to `can_create_channel_feeds_group` and can see destination channel; admin required for network marking | Created feed metadata and ID. Secret fields are write-only and omitted from response. Baseline fetch is queued. |
| `PATCH /channel_feeds/{feed_id}` | Any editable feed fields; credential fields are optional replacements | Feed creator, organization admin, or current destination-channel subscriber; admin required to change network marker | Updated safe metadata. Unspecified credentials remain unchanged; replacement credentials are never returned. Feed ID, creator and seen-item history are retained. |
| `DELETE /channel_feeds/{feed_id}` | None | Same feed-maintenance authorization as update | Removes future polling and stored credentials; returns success. |
| `POST /feed_view_links` | A typed view descriptor and optional `public: true` | Owner must be able to open personal view; public form is limited to web-public channel/topic and uses the existing web-public policy | Atom and JSON Feed URLs shown once. Personal URL includes a high-entropy token; public URL contains no user-specific credential. Only the token digest is stored. |
| `POST /users/me/feed_view_links/reset` | None | Authenticated link owner | Revokes all current personal view links and records the reset audit event. Returns success; old URLs immediately return no content. |
| `GET /realm` and `PATCH /realm` | Add/read `can_create_channel_feeds_group` using the existing group-setting representation | Owners and administrators for update | Current or updated feed-creator group. Default is organization members. |

### Request validation

- Supported polling values are exactly 5, 15, 30 and 60 minutes; default is 15.
- Supported authentication is none, Basic, or a named header with token. Secret inputs are accepted only on create or as explicit replacements. Read operations return only the authentication type and `has_credentials`.
- The source URL must use HTTP(S). URL userinfo is rejected. Network destination rules are enforced server-side for preview and scheduled fetches; redirect targets are rechecked.
- `topic_template` accepts `{feed}` and `{author}` only. Expand and validate before posting.
- First-save baseline behavior remembers older items but posts only the newest three. Later retrievals post no more than ten individual items and one count summary for overflow.

## Feed-reader routes

| Route | Authorization | Result |
| --- | --- | --- |
| `GET /feeds/{link_id}/{token}.atom` | Token digest matches an active personal `FeedViewLink`; owner exists and is active | Atom 1.0 document for at most the 50 newest saved-view messages. |
| `GET /feeds/{link_id}/{token}.json` | Same personal-link checks | JSON Feed 1.1 document for at most the 50 newest saved-view messages. |
| `GET /public/feeds/{public_id}.atom` | Saved public link is active and its channel remains web-public | Atom 1.0 document for at most the 50 newest messages. |
| `GET /public/feeds/{public_id}.json` | Same public-link checks | JSON Feed 1.1 document for at most the 50 newest messages. |

All four routes return an empty not-found-style response for invalid, reset, deactivated or malformed links. They must not reveal whether a personal link belongs to a particular user. Feed-link identifiers and tokens are redacted from request logs. The endpoint queries current messages each time, so message edits appear and deleted messages disappear.

### Entry fields

Each feed entry/item contains:

- Stable message identity, message timestamp and Zulip permalink.
- Sender display name and avatar URL.
- Zulip-rendered message content, serialized as safe HTML using the current stored rendering.
- For Atom, an Atom entry with `id`, `updated`, `author/name`, HTML `content`, and an alternate permalink; expose the sender avatar through an explicit namespaced extension/link relation.
- For JSON Feed 1.1, an item with `id`, `url`, `date_published`, `content_html`, and an `authors` entry containing sender name and avatar URL.

The feed document includes a stable title and a self link for the requested format. Do not include private Zulip message fields that are not visible in the selected view.

## OPML transfer (GA scope)

| Operation | Request | Authorization | Result |
| --- | --- | --- | --- |
| `GET /channel_feeds/export` | None | Organization owner or administrator | OPML 2.0 attachment containing feed name, source URL, channel name, topic template, interval and non-secret auth type/header configuration. Excludes Basic username, password, all tokens and ciphertext. |
| `POST /channel_feeds/import/preview` | OPML 2.0 upload | Organization owner or administrator | Parsed entries, channel-name matches, unmatched entries and validation errors; does not create feeds. |
| `POST /channel_feeds/import` | OPML upload, confirmed channel mapping and fallback channel for unmatched entries | Organization owner or administrator | Creates feeds for validated entries. Imported authenticated feeds are marked as needing credentials and cannot fetch until a credential is re-entered. |

Import validates the XML structure and every feed URL before creation. Channel matching is by exact channel name within the destination organization; unmatched items require an explicit fallback channel. Reject malformed or unsupported entries with per-entry errors without partially creating an unreviewed import.

## Failure and secret-handling contract

- No API or feed response contains encrypted credential fields, credential plaintext, a personal token after its one-time creation response, or unsafe error bodies.
- Preview and scheduled failure excerpts redact the provided username/password/token and cap output at their specified character limit.
- Audit records identify changed fields but carry no old/new values for credential fields.
- The channel-feed feature and credentialed operations return a clear unavailable response when the instance disables the feature or lacks the credential-encryption key. Unauthenticated feeds remain available when only credential storage is unavailable.
