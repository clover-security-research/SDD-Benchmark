# Channel feeds interface contract

## Authenticated API

Proposed paths relative to /api/v1 on the realm host. Use Zulip's existing request validators, JSON-encoded structured parameters, session/CSRF or API authentication, standard result and msg envelope and documented error codes. Return 200 on success, 400 for invalid fields or stale revision, 403 for forbidden actions and 404 for unavailable or invisible resources. Apply rate limits, particularly to preview, import and link creation.

| Method and path | Input | Result |
| --- | --- | --- |
| GET /channel-feeds | optional channel_id | feeds visible to actor, filtered by destination |
| POST /channel-feeds/preview | source and optional draft settings | up to three prospective messages, defaults, skipped count or safe diagnostic |
| POST /channel-feeds | draft with channel_id | feed with ID and initial status |
| PATCH /channel-feeds/{id} | revision and changed fields only | updated feed |
| DELETE /channel-feeds/{id} | revision | success |
| POST /channel-feeds/export | optional channel_id | OPML 2.0 text in opml |
| POST /channel-feeds/import | opml, dry_run, optional fallback_channel_id | per-outline status, missing fields, destination and created ID on commit |
| POST /channel-feeds/links | view_path, format (atom default or json), public (default false) | absolute url |
| POST /channel-feeds/reset | none | success, all personal formats revoked |
| PATCH /realm | can_add_feeds_group | existing group setting response |

Draft fields are url, auth_type (none, url_token, basic, header), username/password or header_name/token, internal (default false), channel_id, name, topic, interval_minutes (default 15) and paused (default false). Require title-derived defaults or explicit nonblank name and topic. Permit only {feed} and {author} substitutions with feed name fallback. Enforce channel topic policy after expansion. Reject unsafe or reserved header names and control characters. Omitted auth means retain on unchanged source, explicit none removes, replacement requires complete fresh material. Never echo credentials. Return only id, revision, channel_id, name, host, topic, interval_minutes, auth_type, internal, paused, pause_reason, creator attribution, last_fetch, status, skipped_count and permitted actions.

Require add permission for creation and preview. Validate current channel visibility and posting rights on assignment. Allow active creator, realm admins/owners and current subscribers to manage ordinary fields. Restrict lists to those managers and redact inaccessible destination details. Admins/owners alone set network designation, approve internal source or audience changes, configure permission and transfer lists. Recheck at commit. Expose capabilities in registration. Send targeted channel_feed add/update/remove events after commit with safe feed or removed ID. Recompute old and new recipients on moves and access changes. Refetch on reconnect.

Preview distinguishes connection failures from unreadable HTTP responses. Return status and at most 2,000 safe inert characters for the latter. Omit uncertain text. Notices use at most 500. Never include raw exception strings.

OPML uses outline text/title and xmlUrl plus a Zulip namespace for channel, topic, interval, auth kind, incomplete address and internal review markers. Walk nested reader folders, disable entities and external references, bound size, depth and entry count. Match a unique channel name or require an authorized fallback before commit. Report invalid rows individually. Apply ordinary defaults to reader entries. Pause incomplete or internal entries pending replacement or approval.

## Sessionless readers

Use GET /feeds/{format}/{encoded_view_path} with format atom or json and a single encoded canonical view path segment. Personal URLs append view_id and signature covering realm, user, view ID, original path, format and generation. Any partial, duplicate, invalid or expired-by-reset personal parameters return 404. Ignore browser identity. Reject inactive accounts and wrong realms. Without parameters accept only exact spectator-visible web-public channels or topics, otherwise 404.

Resolve the same narrow grammar as the web client, including guest searches, flags, mentions and one-to-one or group DMs. A valid personal binding with no remaining access yields a valid empty feed. Never broaden invalid operands. Return application/atom+xml or application/feed+json (JSON Feed 1.1), newest 50 first. Use stable realm/message IDs, rendered HTML, sender name and avatar, timestamp, edit time and absolute Zulip permalink. Edits retain identity and deletions disappear.

Use private, must-revalidate caching with ETag and If-None-Match. Only return 304 after current authorization and representation comparison. Internal cache lifetime is at most 300 seconds. Key by realm, audience class, format, normalized view, ordered visible IDs and all output-affecting content, sender, avatar and visibility versions. Exclude bearer URLs from payloads, telemetry and access logs. Never cache errors.

## Web surfaces

Organization settings → Channel feeds contains the permission, filtered list, add and admin transfer controls. Channel menu Add a feed preselects the channel. Channel feeds opens Channel settings → Feeds. Show host, name, template, creator, health, pause and internal building icon. Offer the internal retry only to admins after reachability failure. Use write-only replacement controls. Copy feed link on every message view offers format, bearer warning and eligible public alternative. Personal settings → Feeds exposes Reset my feed links with a scope warning.
