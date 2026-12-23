# Feed and Management Contracts

This document defines the proposed external reader formats and the browser-facing operation boundary. The exact Zulip endpoint names and payload schemas must receive the usual API design review before implementation is finalized.

## Reader Feed URLs

Each link is available in Atom and JSON Feed 1.1. The browser receives the URL when the user chooses **Copy feed link** for a supported view.

| Link type | Authentication | Target restriction |
|---|---|---|
| Private view | Opaque, high-entropy bearer token in the URL; no Zulip session or API key required by a reader. | Fixed view descriptor bound to the link owner; no caller-supplied narrow or view parameters. |
| Web-public channel/topic | No token. | Existing web-public access guard must accept the exact channel/topic target on every request. |

The path includes an opaque link identifier and a format suffix, for example `/feeds/<opaque-id>/<token>.atom` or `/feeds/<opaque-id>/<token>.json` for private links. Public links omit the token. Tokens must be redacted from application, proxy, analytics, and error logs. Responses use `Cache-Control: private, no-store` for private links; public responses may use a short cache, never longer than the freshness budget.

## Atom Response

- Media type: `application/atom+xml; charset=utf-8`.
- One `<feed>` per view; each `<entry>` represents one currently matching Zulip message.
- Return no more than the newest 50 entries, newest first.
- Each entry has a stable message permalink as `id` and `link`, a plain-text `title`, message HTML as escaped Atom `content type="html"`, a `published` timestamp, and an `updated` timestamp when the message was edited.
- Author metadata contains the sender display name and avatar URL when available.
- Deleted messages are omitted on the next uncached response. Message edits update the entry content and `updated` timestamp.
- The feed-level title identifies the channel/topic or personal view without including the private token.
- Provide an ETag derived from the current item IDs and revisions; honor conditional GET.

## JSON Feed Response

- Media type: `application/feed+json; charset=utf-8`.
- Top-level `version` is `https://jsonfeed.org/version/1.1`; include `title`, `home_page_url`, and `feed_url` where available.
- Return no more than the newest 50 items, newest first.
- Each item has a stable message permalink `id` and `url`, plain-text `title`, rendered message content in `content_html`, `date_published`, `date_modified` when edited, and `authors` with sender name and avatar URL when available.
- Deleted messages are omitted on the next uncached response. All timestamps are UTC.
- Honor conditional GET with the same ETag semantics as Atom.

## Web Application Operations

These operations are authorized and validated on the server. They are intended for Zulip's web app; they do not grant a feed creator or channel member additional message permissions.

| Operation | Required behavior |
|---|---|
| Preview source | Check feature and allowed-group policy; validate URL; fetch through `OutgoingSession`; return up to three normalized items in the channel-message presentation form. For non-feed responses, return status plus at most 2,000 response characters. Never return credentials or a credential-bearing URL. |
| Create feed | Check feature/policy and destination membership/admin rules; persist feed and seed only the newest three items as messages while recording older items as seen. Do not return saved secret values. |
| List channel feeds | Return name, safe host, topic, interval, status, creator display name, company-network designation, and authentication type/presence. Never return source URL userinfo/query values or credentials. |
| Update/pause/resume/delete feed | Authorize creator, destination channel member, or organization administrator. Secret updates are replacement-only. Preserve item records and feed identity on ordinary edits. Record audit events without secrets. |
| Create private view link | Require current user access to the selected view; canonicalize the descriptor server-side; create a new random bearer token and return its URL once. Store only its digest. |
| Reset private view links | Owner/admin action as specified by the product surface; revoke the acting user's private links only and audit the reset. Never return deleted tokens. |
| Import/export OPML (GA) | Owner/admin only. Export name, redacted source, channel name, topic, interval, and authentication type; omit all secrets. Import validates the document, matches channels by name, and requires a fallback for unmatched feeds. |

## HTTP Outcomes

- `200`: feed response or successful read/preview.
- `400`: malformed or unsupported request/feed configuration; preview includes the bounded source status/excerpt where applicable.
- `403`: authenticated user lacks the required organization or channel permission.
- `404`: unknown, reset, deactivated-owner, or otherwise invalid private link. Do not reveal whether a token was once valid.
- `503`: operator has disabled the feature or required credential protection is unavailable; web UI receives an actionable explanation.

## OPML 2.0 (General Availability)

The export document contains one outline per feed and carries only non-secret feed settings: feed name, source address with userinfo/query secrets redacted, channel name, topic, polling interval, and authentication type. The import accepts Zulip-produced and standard feed-reader OPML, maps exact channel names first, asks an administrator to select a fallback for unmatched entries, and creates authenticated feeds without credentials until an authorized user re-enters them.
