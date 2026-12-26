# Channel Feeds interface contracts

## Authenticated Zulip API

Proposed paths are relative to `/api/v1`. Use Zulip form parameters, typed endpoints, authenticated realm resolution and standard JSON success/error envelopes. Enforce instance enablement and realm entitlement in all actions. Ordinary bad inputs use 400, forbidden operations use the project's permission errors, and inaccessible object IDs must not reveal another realm's records. Apply rate and concurrency limits to remote work.

| Method and path | Input | Success |
| --- | --- | --- |
| GET /channel-feeds | Optional channel_id | feeds array restricted to channels the caller may read |
| POST /channel-feeds/preview | Source settings, optional destination and formatting overrides | Up to three formatted entries and resolved defaults, or bounded diagnostic status/excerpt. Creates no feed, messages or approval. |
| POST /channel-feeds | Source settings, channel_id, optional name, topic, interval, paused | Created feed ID and safe representation |
| PATCH /channel-feeds/{id} | Any subset of creation fields, explicit credential replacement or removal | Updated safe representation, unchanged omitted fields |
| DELETE /channel-feeds/{id} | No body | Success after cancellation and removal |
| POST /users/me/feed-links | Exact narrow path (without fragment prefix) | Absolute personal Atom URL and, for a currently web-public channel/topic, optional unsigned URL |
| POST /users/me/feed-links/reset | No body | All prior personal URLs revoked |
| GET /channel-feeds/opml | GA, owner/admin | OPML 2.0 XML attachment |
| POST /channel-feeds/opml | GA, owner/admin, uploaded OPML, fallback_channel_id | Created IDs and per-outline missing field names; invalid outline or destination aborts the batch |

Source input includes HTTP(S) address, auth method (none, Basic or named header), replacement credential fields, public-export designation and company-network flag. Reject reserved transport headers, invalid header names, line breaks, conflicting auth settings and incomplete replacement values. Disallow URL userinfo or translate it to explicit Basic credentials on entry before persistence. Only submit new secrets. The form distinguishes keeping, replacing and clearing existing secrets without returning them. Preview of a saved configuration accepts a scoped feed ID plus overrides, requires preview and maintenance rights, and enforces the same approval and redaction policy.

List/update payloads expose ID, channel ID, creator ID, name, topic, interval, paused/missing settings, host, auth method, credential-present flags, company designation and safe last-fetch status/time. Management events use `channel_feed` with add/update/remove, safe representation or removed ID. A move sends remove to viewers losing access, add to newly eligible viewers, update to the intersection. Subscribe/register and permission-change handling must reconcile the list, including removals when a channel becomes inaccessible.

Creation and preview check the realm group policy. Moving also requires permission to send to the new destination. Creators, owner/admins and current destination subscribers may maintain existing feeds. Recheck live channel access before exposing channel content. Ordinary maintainers may adjust interval or pause marked feeds. Reject changes that would redirect a marked source or audience without fresh admin approval. Never treat omitting the company flag as approval or declassification.

## Cookie-free reader

`GET /feed/<exact narrow path>.atom?u=<id>&sig=<signed envelope>` returns Atom with `application/atom+xml`. Substituting `.json` returns `application/feed+json` (JSON Feed 1.1). Unsigned URLs omit both query parameters and accept only current spectator-readable channel and channel/topic views. Ignore cookies on both routes. Reject partial credentials, malformed paths, invalid signatures, wrong realm, inactive accounts, disabled feature and unsigned private views with 404. Do not retry a failed signed request as public. A valid personal view with no accessible results returns 200 with valid empty metadata.

Return at most 50 newest messages in reverse chronological order, stable realm/message item ID, permalink, safe rendered HTML, published time and author name/avatar. Supply Atom author metadata and avatar extension or equivalent linked image, JSON Feed author and content_html. Build absolute URLs against the realm. Edits retain IDs, deletions disappear. Return an ETag per representation and 304 only after current validation. All responses require revalidation, including public ones.

## OPML portability

Export OPML 2.0 with nested or flat outline elements, standard text/title, type=rss and xmlUrl for shareable addresses. Use extension attributes in a documented Zulip namespace for channel name, topic template, interval, auth method, company-network designation and missing settings. Omit unsafe address/credential attributes entirely. Keep a labeled outline when xmlUrl is withheld. Import recursively accepts ordinary RSS outlines (including Atom subscriptions), skips folder nodes, maps channels within the receiving realm by name, and applies the chosen fallback and creation defaults. Bound upload size, outline count and nesting, disable DTDs, external entities and external includes. Never import remote outlines. Re-enter missing secrets and grant local approval before resume.

## Web surfaces

Use one translated form from the channel menu, organization Channel feeds settings and channel Feeds panel. Use the current channel as the menu default, list only visible destinations and validate posting rights on submission. Render the building icon with accessible text. Display only safe host/status fields. Inert diagnostics use at most 2,000 characters on preview and 500 in a channel notice; withhold the body for private/authenticated responses or uncertain disclosure. Never interpolate response HTML. Preview uses the posting renderer and topic expansion, and must suppress any echoed secret in content, diagnostics or generated links.

The view menu offers Copy feed link for supported narrows, including searches, guests and DM views. Signed-out spectators can copy an unsigned link in web-public channel/topic views. Personal Feeds settings offers Reset my feed links. The RSS integration help page offers eligible organizations a replacement flow with only known nonsecret defaults.
