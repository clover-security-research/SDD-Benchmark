# Channel Feeds: Research

## Decisions

### 1. Normalize supported inbound feed formats with a feed parser

**Decision**: Use `feedparser` to normalize RSS 0.9x/2.0, Atom 1.0, and JSON
Feed 1.0/1.1 to a common entry representation. Fetch bytes separately with
Zulip's `requests` dependency, then pass the bounded response body to the
parser; do not let the parser fetch URLs itself. Keep feed-specific formatting
and deduplication in Zulip code.

**Rationale**: RSS/Atom format variation and real-world feed inconsistencies
make a handwritten parser harder to maintain. The official feedparser
documentation describes normalized RSS/Atom entry access and identifies JSON
Feed 1.0/1.1 detection. The repository already has `requests`, `defusedxml`,
and `lxml`, but no feed parser. Add `feedparser` only after its dependency,
license, and security review under Zulip's dependency policy.

**Alternatives considered**: Build RSS/Atom parsing around `lxml` and JSON Feed
parsing with Python's JSON module; rejected because this duplicates format
normalization and broad compatibility behavior. Allow `feedparser` to fetch
URLs directly; rejected because Zulip must control timeouts, response limits,
redirects, destination checks, credentials, and company-network access.

References: [feedparser supported formats and normalized fields](https://feedparser.readthedocs.io/en/stable/content-normalization.html),
[feedparser JSON Feed version detection](https://feedparser.readthedocs.io/en/latest/version-detection/),
[Atom Syndication Format, RFC 4287](https://www.rfc-editor.org/rfc/rfc4287.html),
[JSON Feed 1.1 specification](https://www.jsonfeed.org/version/1.1/).

### 2. Fetch due feeds with a scheduled enqueuer and a RabbitMQ worker

**Decision**: Add a one-minute scheduled management command to find active,
due feeds and enqueue them. A dedicated queue worker fetches and processes
each feed. Claim due rows transactionally or with a lease so multiple command
or worker instances cannot produce concurrent fetches for one feed. Configure
the queue in Puppet and use `next_fetch_at` for the selected interval.

**Rationale**: `docs/subsystems/queuing.md` documents `@assign_queue` workers
and production queue registration. `puppet/zulip/manifests/app_frontend_once.pp`
already owns single-server cron jobs. This keeps network I/O out of user
requests and bounds scheduling delay below the specified one-minute margin.

**Alternatives considered**: Fetch synchronously from Django requests; rejected
because slow/unavailable sources would block users. Use a standalone scheduler
service; rejected because Zulip already has cron, RabbitMQ, and worker
operations for this work.

### 3. Treat feed fetches as a constrained server-side network boundary

**Decision**: Accept only HTTP/HTTPS URLs without embedded userinfo. Use a
3-second connect timeout, 10-second read timeout, and 5 MiB cap on decoded
response bytes before parsing. Follow at most five redirects and revalidate
the destination after every redirect and DNS resolution. Ordinary feeds must
reject loopback, link-local, private, and otherwise disallowed destinations.
The company-network designation is a separate owner/admin-only path. Avoid
logging credential values or full credential-bearing URLs. Redact bounded
response excerpts before surfacing them in preview or channel notices.

**Rationale**: User-controlled feed addresses cause the server to initiate
requests. The specification explicitly permits company-network destinations
for privileged administrators, so that path must be intentional, visible, and
restricted. Revalidation at redirects prevents a public URL from redirecting
into a protected network.

**Alternatives considered**: Rely on hostname validation only; rejected because
DNS answers and redirect destinations can change. Treat company-network feeds
like ordinary feeds; rejected because it would either block the required
intranet use case or weaken protection for all feeds. Omit request time/body
limits; rejected because a stalled or oversized source could tie up a worker
or consume unbounded memory. The 5 MiB ceiling accommodates ordinary feeds
while bounding decompressed response and parser memory.

### 4. Persist feed history and post through normal message actions

**Decision**: Add an organization feed record and a per-feed item record with
a unique normalized item key. On initial save, post only the three newest
entries and mark all entries in the fetched source response as seen. On later
polls, post up to ten unseen entries and one overflow summary. Use the feed's
stable model identity and item-key table across address, destination, topic,
and credential edits. Post messages through
`internal_send_stream_message` in `zerver/actions/message_send.py`, using the
organization's Zulip notification system bot as the stable sender, rather
than inserting `Message` rows or depending on the feed creator.

**Rationale**: The specification requires no duplicates after editing and
normal delivery to members. `docs/subsystems/sending-messages.md` describes the
message action path as the supported route for message creation and associated
events. Feed-item rows can reference the posted message so a failure notice
can be edited in place and history remains inspectable.

**Alternatives considered**: Track only a last-seen timestamp; rejected because
feeds can reorder entries and old entries can reappear. Recreate a feed row
when edited; rejected because it would discard deduplication history.

### 5. Store inbound authentication as write-only encrypted data

**Decision**: Keep authentication mode and non-secret metadata as ordinary
model fields, and store Basic passwords or custom-header values as
versioned ciphertext encrypted with a server-managed key. API responses,
settings lists, audit events, logs, and OPML export contain no saved secret;
they return only whether a secret is configured. Replacing a secret requires
a new value. If the encryption key is unavailable, do not save or fetch a feed
that needs credentials.

**Rationale**: A polling worker must recover the secret to authenticate, so a
one-way digest is not sufficient. Existing settings do not expose a general
encrypted-model-field abstraction; implementation needs a small, reviewed
encryption boundary and a documented key lifecycle instead of assuming the
database can safely hold plaintext.

**Alternatives considered**: Store plaintext and hide it from API responses;
rejected because database exports and operator access would disclose it. Store
a one-way hash; rejected because the worker must send the original value.

### 6. Make each personal feed URL a revocable capability for one saved view

**Decision**: Persist a view-feed link with an opaque route identifier, the
owner, organization, and a canonical representation of one saved Zulip view.
Use a high-entropy personal URL credential with encrypted re-display material
and a digest for validation. Resolve only the stored view; never accept an
arbitrary narrow from a reader request. Reset deletes or rotates every
personal link for that user. Deny personal links for deactivated owners. Keep
the saved-view access grant independent of subsequent subscription changes,
while requiring the owner to remain active. Apply non-shared cache headers and
rate limits to personal responses.

**Rationale**: The specification requires links to survive renames, moves,
archiving, and subscription changes but to stop on reset or deactivation. A
per-view capability avoids exposing other views or users through a modified
URL. Channels and recipients have stable identifiers, but Zulip topics are
currently represented as names rather than durable topic rows. Therefore
topic selectors must be updated in the same transaction as topic rename/move
actions, including selectors embedded in saved searches. Zulip's ordinary
message fetch path already enforces access rules;
the feed endpoint must add a narrow, auditable capability check for the
explicitly granted saved view rather than treating the reader as a logged-in
user or trusting a caller-provided narrow.

**Alternatives considered**: Reuse a user's Zulip API key; rejected because it
would grant much broader access. Use a global timestamp signer alone; rejected
because the specification requires per-user revocation and saved-view binding.
Re-evaluate current channel subscription for every request; rejected because
that would break the required subscription-change stability.

For web-public views, the route identifier is public rather than a personal
credential. Check the current web-public channel/topic state on every request,
so converting the view to private stops anonymous feed retrieval.

The topic rename/move action hooks are necessary to meet the stable-view
requirement; storing a topic name without maintaining it would silently point
the link at an empty or different view after a rename.

### 7. Render Atom and JSON Feed from current Zulip messages

**Decision**: Add a GET endpoint for Atom and JSON Feed 1.1 with a maximum of
50 newest messages. Query through existing narrow/message-fetch utilities,
then serialize message text, sender name/avatar, timestamp, and Zulip message
URL. Do not persist feed-response message copies. Return an ETag/Last-Modified
validator where practical; use private/no-store semantics for personal feeds
and public caching only for currently web-public views.

**Rationale**: Reusing canonical messages means edits and deletions appear on
the next reader request. Existing code in `zerver/views/message_fetch.py` and
`zerver/lib/narrow.py` contains the narrow cleanup, web-public checks, and
message query behavior to build on. The spec's 50-message limit bounds query
and serialization work.

**Alternatives considered**: Cache message bodies in link records; rejected
because edits and deletions would leave stale feed entries. Expose the normal
messages API response as a feed; rejected because readers require Atom or JSON
Feed and the normal API exposes a different contract.

### 8. Keep policy, audit, and portability in existing organization patterns

**Decision**: Add a realm-level user-group policy for who can create feeds,
defaulting to all organization members. Preserve creator identity with a
nullable reference when the user is deactivated or removed. Use existing
organization audit-history patterns for create, change, delete,
company-network designation, and personal-link reset. Treat OPML import/export
as GA work using the same management permission checks; never export
credential ciphertext or plaintext. Imported authentication metadata requires
secret re-entry.

**Rationale**: The specification gives channel subscribers, creators, and
administrators maintenance rights, and owners/admins organization-wide rights.
Existing user groups and realm settings supply the policy building blocks;
Zulip audit events keep administrative changes reviewable.

**Alternatives considered**: Grant maintenance only to the creator; rejected
because feeds must continue when the creator leaves. Put feed settings in a new
permission subsystem; rejected because existing realm/user-group settings fit.

### 9. Bridge the legacy RSS replacement through an importable configuration

**Decision**: The replacement flow should consume the existing bot's feed
definitions and destination details through a migration payload, then create
channel feeds with preserved source/destination information. If the legacy bot
does not make that configuration available to the Zulip server, the guidance
must direct the administrator to produce that payload in one import step.

**Rationale**: No `zulip_rss` bot implementation, configuration model, or
replacement path exists in this checkout; search found only a generic RSS
integration comment. The current server cannot reliably inspect an external
bot's local configuration. This decision preserves the no-manual-reentry
outcome when definitions are supplied while making the missing integration
boundary explicit.

**Alternatives considered**: Assume the server can read arbitrary external bot
configuration; rejected because the repository contains no such storage or
protocol. Drop the replacement flow; rejected because FR-026 explicitly
requires it.

**Implementation dependency**: Confirm the legacy bot's export/source
protocol during implementation; if it lives in the separate Zulip API/bots
repository, coordinate the payload contract there. This is the main
cross-repository dependency identified by planning.

## Repository Patterns Reviewed

- `docs/subsystems/queuing.md`: queue declaration, worker registration, and
  production queue setup.
- `docs/subsystems/sending-messages.md` and
  `zerver/actions/message_send.py`: supported message creation path.
- `zerver/actions/message_edit.py`: topic edits/moves must also update saved
  topic selectors transactionally.
- `zerver/views/message_fetch.py` and `zerver/lib/narrow.py`: authenticated
  and web-public view fetch rules.
- `zerver/views/upload.py`: existing signed unauthenticated URL precedent;
  its time-limited signer alone does not provide the required persistent,
  revocable, per-view semantics.
- `web/templates/popovers/left_sidebar/left_sidebar_stream_actions_popover.hbs`,
  `web/templates/popovers/left_sidebar/left_sidebar_topic_actions_popover.hbs`,
  `web/src/stream_popover.ts`, and `web/src/topic_popover.ts`: current channel
  and topic actions for copying links.
- `puppet/zulip/manifests/app_frontend_once.pp`: single-server periodic job
  declarations.
- `pyproject.toml`: `requests`, `defusedxml`, `lxml`, and `pynacl` are present;
  `feedparser` is not.

## Clarifications

No unresolved product clarification remains for this plan. Where the spec
left implementation choices open, the decisions above select defaults and
document their rationale. The legacy RSS source protocol remains a recorded
implementation dependency rather than an assumed server-side capability.
