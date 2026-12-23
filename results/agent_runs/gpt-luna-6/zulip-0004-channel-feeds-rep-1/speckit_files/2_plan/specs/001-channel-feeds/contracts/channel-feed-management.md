# Channel Feed Management Contract

This contract describes the proposed JSON endpoints used by the Zulip web app
to preview and manage inbound channel feeds. They follow Zulip's existing
`rest_path` conventions and require authentication except where noted. These
are application APIs and should be documented in `zerver/openapi/zulip.yaml`
and `api_docs/changelog.md` when implemented.

## Preview a source

`POST /channel_feeds/preview`

Request fields:

- `url`: HTTP or HTTPS feed address.
- `interval_minutes`: optional; one of 5, 15, 30, or 60.
- `auth_type`: `none`, `basic`, or `header`.
- `username`, `secret`: Basic credentials; `header_name`, `secret`: custom
  header credentials.
- `company_network`: optional boolean; true only for an owner/administrator.
- `stream_id`, `topic_template`: optional preview destination/format settings.

Success returns the source title and up to three newest normalized items,
formatted with the same title, author/date, and summary rules as posted
messages. An unreadable/unsupported response returns a structured error with
the HTTP status when available and at most 2,000 characters of redacted body
excerpt. Network errors identify the error class without returning secret
values or full request headers.

## Create and list feeds

- `POST /channel_feeds`: create a feed after applying organization policy and
  destination-channel permission checks. Save credentials only from request
  fields; immediately post the three newest items and mark the rest of the
  fetched entries seen.
- `GET /channel_feeds`: list feeds visible to the current user. Organization
  administrators may list all organization feeds; channel subscribers see the
  feed records for channels they can access. Responses include feed id/name,
  address host, channel/topic, interval, company-network marker, creator
  attribution, state, and bounded fetch status. Responses contain only a
  `has_credentials` boolean and never a secret, ciphertext, or full credential
  header.
- `GET /channels/{stream_id}/channel_feeds`: list feed records for one channel
  in the channel settings context, with the same no-secret response shape.

The default creation policy permits all organization members. An organization
owner/administrator may choose a user group that can create feeds. Creation is
also limited to a channel the creator may access. A company-network feed may
only be previewed/saved/edited as such by an owner/administrator.

## Update, pause, resume, and delete

- `PATCH /channel_feeds/{feed_id}`: update name, address, destination, topic,
  interval, authentication, company-network designation, or state. Replacing
  auth requires a new `secret`; omit it to retain the configured secret. The
  response never returns it. Editing keeps the feed row and item history.
- `DELETE /channel_feeds/{feed_id}`: remove the feed and its future polling.
  Existing posted messages remain in channel history.

The feed creator, destination-channel subscribers, and organization owners or
administrators can maintain feeds, subject to organization and channel
membership. Every write is audited; audit payloads omit credentials and
personal feed URLs.

## Copy and reset reader links

- `POST /feed_links`: validate a requested current view and create or return
  its stable link. The request contains a view kind and canonical view
  selectors; the response contains Atom and JSON Feed URLs. The server decides
  whether the link is personal or public; clients cannot assert public access.
- `POST /users/me/feed_links/reset`: revoke all personal links for the caller.
  It does not revoke public links. Record the reset in organization audit
  history.

Feed URLs are the reader-facing interface documented in
[`zulip-view-feeds.md`](zulip-view-feeds.md). Personal credentials must be
redacted from HTTP access logs, application logs, analytics, referrer data, and
error reporting. The web UI must not emit the credential in third-party
requests.

## General-availability OPML

At GA, add an administrator-only export and import flow. Export OPML 2.0 with
feed definitions and non-secret auth metadata only. Import validates entries,
matches channels by name, routes unmatched entries to the chosen fallback
channel, reports invalid/duplicate entries, and requires secret re-entry.
These operations are not part of beta.

## Error and privacy behavior

- Disabled feature: return the standard Zulip unavailable/disabled error.
- Unauthorized operation: return the standard permission error without
  revealing whether an inaccessible feed id exists.
- Invalid format, URL, or interval: return a field-level validation error.
- Source fetch/parse failure: return a bounded status and excerpt as above.
- Never include saved source secrets in returned data, logs, audit history,
  exceptions, analytics, or exports.
