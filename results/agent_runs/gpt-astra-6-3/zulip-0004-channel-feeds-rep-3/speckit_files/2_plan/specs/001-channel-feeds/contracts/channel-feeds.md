# Proposed Channel Feeds interfaces

## Authenticated management

Use Zulip REST conventions under `/api/v1`, typed request validators, standard
success envelopes and JSON errors. Use 400 for validation, 403 for denied
operations and 404 for unavailable or inaccessible resources. Scope every ID
to the request realm. Hide disabled controls and reject disabled operations.

| Method and path | Inputs and result |
| --- | --- |
| GET /channel-feeds | Optional stream_id, returns accessible feeds only |
| POST /channel-feeds/preview | Source settings, optional destination and formatting overrides, returns up to three rendered messages or safe diagnostic, no writes |
| POST /channel-feeds | Creation fields, returns safe feed with ID |
| PATCH /channel-feeds/{id} | Partial fields including paused, returns safe state or ID only if visibility lost |
| DELETE /channel-feeds/{id} | Stops future checks and returns success |
| POST /feed-links | Narrow path and personal or public mode, returns HTTPS URL after access check. Allow anonymous public issuance for eligible spectators |
| POST /feed-links/reset | Revoke caller's entire generation immediately |
| GET /channel-feeds/opml | Admin or owner only, OPML 2.0 download |
| POST /channel-feeds/opml | Admin or owner only, XML upload, fallback_stream_id and review or apply mode, returns per-entry disposition and required actions |

Use the realm settings API for `can_add_feeds_group` (owner/admin only).
Require the configured group for preview and creation. Creation and moves
accept any currently picker-visible stream, checked again at write time.
Authorize mutation by creator, owner, admin or current destination subscriber
under lock. Recompute on every operation. Permit direct management by known
ID without listing hidden channels or returning hidden channel details.
A maintainer outside the creation group can save edits without preview.

Inputs are url (HTTP/S), name and topic (default feed title), stream_id,
interval (default 15), auth_method (none, basic or header), username/password
or header_name/token, company_network and paused. Reject unsafe header names,
transport overrides and control characters. Omission retains stored values,
explicit auth_method none clears authentication. Replace a protected URL in
full or explicitly clear it and pause. Only admins and owners toggle network
mode. Show the option after failed preview. A changed internal address awaits
fresh approval before any request. Drop old credentials on origin change.

Safe rows contain ID, stream ID, name, host, topic, interval, creator ID,
safe last status/time, pause and network states, auth method, replacement
flags and allowed actions. Never return stored credentials or protected URLs.
Use the same serializer for register state and `channel_feeds` events.
Send add/update with row and remove with ID only. Compute old and new
audiences separately on moves. Reconcile on access changes and reconnect.
Display host, creator, name, topic and status in channel menus and settings,
with a building icon and localized accessible label for marked feeds.

## Fetch and message behavior

Apply 10 seconds total, 2 MB decompressed and five redirects maximum.
Revalidate every hop. Never forward secrets or validators across origins.
Reject redirects carrying protected material to another origin. Persist only
approved 301/308 targets, never temporary hops. Use ETag and Last-Modified
on subsequent checks. Report HTTP status plus at most the first 2,000 safe
characters in preview and 500 in notices, or a sanitized connection reason.
Render diagnostics as text and omit excerpts when uncertain.

Order unique valid entries newest first by publication time with source order
as fallback. Expand `{feed}` and `{author}` with feed name as author fallback.
Use the default expanded topic for notices and overflow. Render bold linked
title (plain bold without link), italic author and UTC date line where present,
then at most 1,000 summary characters. Escape untrusted Markdown, neutralize
mentions and allow only safe HTTP/S links. First check posts three at most.
Later checks post ten at most plus one “and N more” for any excess.

## Reader HTTP

GET `https://<realm>/feed/<narrow>.atom?user=<id>&signature=<value>`.
Sign realm ID, user ID, generation, issuance ID and exact canonical narrow
path. Exclude the suffix to allow `.json`. Reject ambiguous encodings,
duplicate or partial parameters, inactive users and invalid signatures with
404. Ignore cookies. With neither parameter accept only web-public channel
or topic narrows after spectator validation. Return 404 on privacy withdrawal.

Return 200 Atom (`application/atom+xml`) or JSON Feed 1.1
(`application/feed+json`) with up to 50 newest visible matches descending,
stable realm/message IDs, rendered safe HTML, sender name/avatar, timestamp
and absolute permalink. Include edits under the same ID and omit deleted
messages. Use an empty valid personal response for lost access. Never expose
hidden destination metadata. Use private revalidation, ETag and 304 only
after fresh authorization and result comparison. Disable shared HTTP caching.

## OPML

Use outline text/title and xmlUrl plus Zulip-namespaced channel, topic,
interval, auth method, withheld fields and network-review flag. Omit unsafe
xmlUrl entirely. Never serialize credentials or approval. Traverse nested
reader folders. Resolve channel names in the importing realm, using a
required visible fallback for absent or unmatched names. Review lists mapped
destinations, errors and missing settings. Revalidate on apply. Activate
complete public entries, pause protected or internal entries for repair,
and skip invalid entries. Malformed documents create nothing.
