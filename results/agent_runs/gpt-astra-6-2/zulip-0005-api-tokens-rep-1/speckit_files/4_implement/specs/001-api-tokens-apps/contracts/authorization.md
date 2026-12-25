# Scoped credential authorization

## Authentication and identity

Use the token user's delivery email as the HTTP Basic username and the issued credential as the password. Incoming webhooks that already accept an API key without an email continue to use their existing credential parameter. Existing bot type restrictions and user rate limits apply. Resolve the realm from the addressed organization, including the original organization on requests forwarded internally. A token for another realm or another email cannot authenticate.

Recognize the `zt_` credential family at the shared validator in `zerver/decorator.py`. Check both active secret generations, cutoff, grant expiry, revocation, the server switch, and account and realm state at authentication time. Invalid scoped credentials return HTTP 401 with Zulip JSON error code `INVALID_API_KEY`, including through wrappers that normally convert authentication exceptions. Validate again at deferred delivery. Full keys retain their existing validation and regeneration paths. Sessions, mobile login and unauthenticated public access retain their existing contracts.

Carry the grant ID and credential generation in `RequestNotes`. Keep the token user as the request's `UserProfile` so authored messages, edits, receipts, audit actions and rate limiting use the existing identity. Pass the scoped authority explicitly into shared actions and delayed operations. A scoped request cannot silently switch to a session, anonymous access or full-key authority.

## Operation policy

Classify each allowed method and handler in the REST dispatch and webhook registration paths. Check the resolved action, including action variants within a handler. New or unmapped operations deny scoped access by default. Enforce the same decision on upload paths including tusd. Valid credentials missing a required scope receive HTTP 403. For individual inaccessible resources use the existing inaccessible-resource response so a caller cannot distinguish an inaccessible object from an unknown one.

| Required scope | Permitted class within the token user's current rights |
| --- | --- |
| `messages:read` | Fetch messages, search, match narrows, read edit history and receive message events |
| `messages:send` | Send messages, post incoming webhook messages, add reactions and upload message files |
| `messages:manage` | Edit, move and delete messages |
| `channels:read` | List accessible channels, subscribers and topics |
| `channels:manage` | Create channels and change channel settings and subscriptions |
| `users:read` | List users and access profiles and presence |
| `users:manage` | Deactivate/reactivate users and change roles and user groups |
| `organization:manage` | Change organization settings, custom emoji, linkifiers and playgrounds |
| `uploads:read` | Download authorized attachments and thumbnails |

Scopes are independent. Check the ordinary per-resource user permission for every operation. A limited grant cannot create a channel outside its selection. Filter aggregate responses and embedded data by the same policy. Token self-discovery needs only a valid scoped credential and returns the grant name, scopes, selected channel IDs (null for unrestricted, an array otherwise), and expiry. No scope grants the ability to retrieve full keys, create or administer credentials, or approve a connection.

## Channel and attachment semantics

A null channel selection delegates ordinary channel and DM visibility. A selection, including an empty array, restricts channel-bearing operations to the intersection of those IDs and the token user's current accessible channels. DMs are always outside a selection. Reject inaccessible channel IDs when granting authority. Re-evaluate access on each use, including after membership and permission changes.

- Apply the recipient constraint in `zerver/lib/narrow.py` before anchor selection, counts, limits and search highlighting. Apply it to `messages/matches_narrow` and bulk ID queries as well as the single-message access paths in `zerver/lib/message.py`. Client narrows may further reduce the result.
- Check the stored recipient for reactions, edits and deletes and both source and destination for moves. Topic propagation and bulk operations must authorize every affected message before committing. Omit edit-history entries or fields that would disclose content from outside the selection. Check the final resolved destination on each webhook send.
- Apply `uploads:read` and normal attachment authorization to originals and thumbnails. For a limited grant, require at least one attachment reference in a currently readable, allowed-channel message. A DM-only or unattached upload fails this check, including when the user uploaded it. A scoped upload grants no independent download permission. Serve scoped downloads through an authorization-checked URL on every request, including for S3-backed content. Existing path-only signed download URLs cannot carry this restriction.

## Event registration and delivery

`POST /api/v1/register` returns only initial state and event types permitted by the grant. For a reporting token with only `messages:read`, the default is message updates plus queue-control events. No unrestricted unread lists, DM summaries, user inventory or subscription state may appear. Apply the same projection to registration catch-up in `zerver/lib/events.py`. Explicit client filters can further narrow subscriptions. Omission of a narrow always enforces the selection on the server.

Bind each scoped `ClientDescriptor` in `zerver/tornado/event_queue.py` to the grant and realm. Require matching authority on every fetch or cleanup, including after queue persistence and restart. A sibling grant of the same user cannot read the queue. Filter at enqueue and recheck before returning buffered events or waking a long poll. Carry internal message/channel provenance for edits, reactions, moves and deletions, where the client payload alone may lack that information. Drop unauthorized portions of multi-message events and events whose access cannot be established. Recheck the credential generation used by a waiting request, including its rotation cutoff. Invalidate affected queues and wake waiters on grant or user-access changes as needed. After invalidation the client can register again under its remaining authority.

## Compatibility evidence

Exercise the same accounts with legacy Basic credentials and scoped credentials. Cover the REST dispatcher, webhook decorators, tusd authorization, local and S3 upload backends, queue registration, fetch and wakeup. Use at least two allowed channels, a third accessible channel outside the grant, DMs, an empty grant and another realm. Compare mixed-channel and DM search results, explicit IDs, attachment references and queued events before and after access removal. Existing full-key regeneration and scoped rotation must each leave the other credential usable.
