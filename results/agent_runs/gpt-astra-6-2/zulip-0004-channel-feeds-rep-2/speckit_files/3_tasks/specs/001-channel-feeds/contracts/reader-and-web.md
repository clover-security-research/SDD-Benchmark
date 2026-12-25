# Reader links and web interactions

### Link operations

| Operation | Contract |
| --- | --- |
| POST `/api/v1/users/me/feed_links` | Accept the exact encoded `narrow_path` after the view's `#narrow/` and a `public` boolean (default false). Validate the view in the current realm. Return the organization's absolute HTTPS Atom URL in `url`. Authenticated members and guests may obtain personal links. An unsigned channel/topic link can also be derived directly for a spectator-visible view. |
| POST `/api/v1/users/me/feed_links/reset` | Authenticated actor only. Atomically invalidate all that actor's previous personal links and record the reset. Return the usual empty success envelope. |
| GET `/feed/<narrow path>.atom` or `.json` | A signed request includes both `u` (realm user ID) and `sig`. A public request includes neither. Ignore browser session identity. Resolve the org from the HTTPS host. Serve Atom 1.0 or JSON Feed 1.1 with the corresponding media type. |

Bind a personal signature to the realm, user, exact encoded path and current per-user reset state using established Django signing. Exclude the output suffix so one signed link supports both formats. Never log the URL, signature or signed query, including at proxy and application request logging layers. Reject malformed, incomplete, duplicated or invalid credentials and deactivated users with 404. Reject any unsigned view except a currently web-public channel or topic in a realm allowing spectator access, including if a previously public source became private. A valid signed subscription with no visible results receives 200 with an empty feed.

Use the grammar shared by `web/src/hash_util.ts` and `zerver/lib/url_decoding.py`. After parsing, validate and execute the actual narrow using Zulip's message-history and spectator paths. Preserve operators, negation, encoded slashes, Unicode, user and channel IDs, and compound searches. A `near` cursor positions the app and does not limit the reader to that message. Match personal flags as the signed user. Stable topic resolution handles unanchored links, inaccessible or deleted anchors and topic moves without leaking historical content or private destination metadata via feed titles, links or errors.

Return at most 50 messages ordered newest first. Each Atom entry or JSON item has a stable identity derived from realm and message ID, a current message permalink, sender name and avatar, timestamp and rendered HTML with usable absolute links. Escape XML and encode JSON with standard serializers. Edits keep the entry identity and change content; deletions remove it. For empty feeds supply valid feed-level metadata without indexing a nonexistent entry.

Compute validators from the authorized representation, including visible sender metadata, permissions and message edits. Process `If-None-Match` only after current signature, availability, channel and per-message access checks. An identical authorized representation can return 304; revoked unsigned links return 404 even with a previously valid ETag. Require downstream revalidation and prevent shared caching of personal responses. At the server, reuse an unchanged authorized rendering for at most five minutes and coalesce concurrent preparation for matching spectator results.

### Web app

| Surface | Action and observable result |
| --- | --- |
| Channel menu and Channel settings → Feeds | Open the channel's feed list; **Add a feed** preselects that channel. Show name, host, topic, last fetch status and creator. Mark approved company-network feeds with the building icon and a translated accessible label. |
| Organization settings → Channel feeds | **Add feed** opens the same form. The picker lists visible channels in the current realm and communicates posting restrictions. Admins manage **Who can add feeds** here and import/export at GA. |
| Add/edit dialog | Preview proposed fields immediately; prevent stale asynchronously returned previews from replacing newer ones. Display at most three messages, plain-text diagnostics, and a replacement-credential action. Offer authorized admins **This feed is on our company network** after ordinary failure. Ordinary subscribers can propose an address requiring approval. Allow pause, resume, edit and delete according to the management contract. |
| Narrow view menu | **Copy feed link** works for every accessible message narrow, including searches, DMs, mentions and stars. Clearly distinguish personal subscription from unsigned public channel/topic subscription when both are available. Tell users a personal URL grants access to the feed and may be reset. Provide clipboard success/failure feedback with keyboard-accessible actions. |
| Personal settings → Feeds | **Reset my feed links** explains the effect on all existing personal subscriptions and reports successful reset. |
| RSS integration help | For organizations with discoverable active RSS bot use, launch the prefilled replacement form in one click. Request missing connection details; tell operators when to retire the old posting job. |

Gate these surfaces on server-reported feature availability. Use translated strings, existing settings dialogs/templates and popovers. Validate keyboard and screen-reader labels, narrow windows, themes and copy behavior along with permission and stale-state transitions.
