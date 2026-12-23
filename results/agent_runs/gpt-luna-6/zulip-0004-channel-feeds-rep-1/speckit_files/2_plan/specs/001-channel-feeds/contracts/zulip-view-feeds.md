# Zulip View Feed Contract

## URLs and access

The app creates stable per-view URLs in two formats:

- `GET /feeds/{route_id}/{credential}.atom` — personal capability link.
- `GET /feeds/{route_id}/{credential}.json` — personal capability link in JSON
  Feed 1.1 format.
- `GET /feeds/public/{route_id}.atom` — web-public channel/topic Atom feed.
- `GET /feeds/public/{route_id}.json` — web-public channel/topic JSON Feed 1.1.

No Zulip session is required. Personal URLs are bearer capabilities bound to
one persisted view and owner. The route does not accept a reader-provided
channel, topic, search, or narrow. A link stops working after its owner resets
links or is deactivated. A copied link cannot select another user's view or
another view owned by the same user. Personal-link path secrets are compared
to a stored digest and are re-displayable only after decrypting their
application-key-protected value for the link-copy UI.

Public routes need no personal credential and are available only for a
currently web-public channel/topic. Recheck the saved channel/topic visibility
for each request; return no content once it is private or archived in a way
that disables public access. Private channel/topic routes are never available
through the public route.

## Returned messages

Both formats contain at most the 50 newest messages in the exact saved view.
Each item contains the current message content, sender name and avatar URL,
timestamp, and a Zulip link to the message. The response reflects current
message state: edits change the next response and deletions remove the entry.
The body does not contain a Zulip API key, password, or another feed
credential.

Supported saved view kinds are channel, topic, mentions, starred, direct
message, group direct message, and search. A personal link uses stable
organization/channel/recipient identifiers and a canonical saved search or
narrow. Zulip topics do not currently have durable IDs, so topic rename/move
actions update matching saved topic selectors in the same database transaction
as the message move/rename. This keeps the link on the same topic. View
definition remains fixed; message membership is evaluated against that
definition as current messages change.

## Atom representation

- Media type: `application/atom+xml; charset=utf-8`.
- One Atom 1.0 `<entry>` per message; stable message URL is `<id>`.
- `<title>` identifies the sender and the channel/topic context.
- `<author><name>` contains the current sender name; author profile and avatar
  are represented by links on the entry.
- `<published>` and `<updated>` use the message's UTC timestamp and current
  edit time when available.
- `<link rel="alternate">` points to the Zulip message URL; an avatar link
  points to the current Zulip avatar URL.
- `<content type="html">` contains Zulip-rendered message content, HTML
  escaped/serialized as Atom content. Do not render untrusted source markup as
  executable HTML.

## JSON Feed representation

- Media type: `application/feed+json; charset=utf-8`.
- `version` is `https://jsonfeed.org/version/1.1`.
- Each `item.id` is a stable Zulip message identifier/URL; `item.url` is the
  Zulip message URL.
- `item.content_html` is current Zulip-rendered content; include
  `item.content_text` where a plain-text representation is available.
- `item.date_published` and `item.date_modified` are UTC ISO 8601 values.
- `item.authors` contains sender name, profile URL, and `avatar` URL.
- Channel/topic context is included in item title and feed-level title.

## Validators, caching, and limits

- Support conditional GET with an ETag derived from the selected message IDs,
  current message content/modified state, and the saved view identity. Return
  `304 Not Modified` only after authorization and visibility checks.
- Personal responses use `Cache-Control: private, no-store` and do not vary
  across unrelated users. Do not place personal URL credentials in feed body,
  response headers, analytics, logs, or error reporting.
- Public responses use revalidation (`public, max-age=0, must-revalidate`) so
  current visibility is checked by the server. Do not promise revocation of
  content already downloaded by a reader.
- Rate-limit and bound serialization work. Errors use ordinary HTTP statuses;
  malformed, revoked, unknown, inactive-owner, or unauthorized personal links
  return a non-revealing not-found/unauthorized response without feed content.
- No cookie, CSRF token, or Zulip API authentication is needed for a reader
  request.
