# Proposed API and browser contract

Use Zulip typed endpoints, form parameters with JSON-encoded structured values,
standard JSON success/error envelopes and HTTP 200 on success. Paths below
are relative to `/api/v1`. Mirror browser operations under `/json` using
session authentication and CSRF. Require an interactive session for management
and decisions. No scoped credential can manage credentials. Rate-limit public
submission and polling by realm, IP and request where known. Set no-store on
sensitive responses. Redact proofs, keys, destination URLs and bodies from
request, exception, proxy and analytics logs.

## Existing operations

Accept email and token via Basic auth or existing key-only webhook and upload
inputs. Invalid, inactive, wrong-account, wrong-realm, expired, disabled and
retired versions return the existing incorrect-key response. Preserve existing
account permissions, rate limits, attribution and ordinary audit entries.
GET `/api-tokens/current` returns id, name, scopes, channel_ids (null means
unrestricted, empty means none) and expires_at (nullable Unix seconds).
It is the sole scope-independent operation. Hide inaccessible channel details.

Classify resolved operations explicitly. Reject unclassified actions and
missing scopes with 403. Require all applicable scopes for compound operations.
Use normal inaccessible-object errors for hidden resources.

| Required scope | Operation family |
| --- | --- |
| messages:read | History, single message, search, matches, live message events and read receipts |
| messages:send | Send including incoming webhooks, reactions, upload |
| messages:manage | Edit, move, delete |
| channels:read | Channel details, listing, subscribers, topics |
| channels:manage | Creation only if unrestricted, settings, subscriptions |
| users:read | Profiles, directory, presence |
| users:manage | Activation, roles, groups |
| organization:manage | Organization settings, emoji, linkifiers, playgrounds, excluding credential policy |
| uploads:read | File content and derived previews |

For restricted grants intersect current accessible memberships with stored
channels on each request and delivery. Exclude DMs, check both ends of moves
and every bulk target before writes. Require a currently readable in-grant
message referencing a downloaded file, including for uploader and direct URLs.
Filter embedded metadata, counts and mixed events under the same rules.
Allow live registration with messages:read and return only authorized state
and event families. Reject queue reuse across credentials.

## Management surfaces

- GET and POST `/api-tokens` list own and currently owned bot grants or create
  with account_id, name, scopes, channel_ids, expires_at and optional rotation
  (destination, interval_days). Offer 7/30/90/365 days, custom date or policy
  default. Creation returns metadata and secret once. Build Copy and Download
  zuliprc locally with account email and realm site. Clear on close.
- PATCH or DELETE `/api-tokens/{id}` changes name, channels, expiry or rotation
  with expected revision, or revokes. POST suffixes `/rotate` and
  `/test-delivery` replace or test. Support draft testing before creation via
  POST `/api-tokens/test-delivery`. Return signing secret once to authorized
  recipient at activation. Lists contain only suffix and safe metadata.
- Personal → API tokens & apps includes Connected apps for both parties.
  GET `/connections` returns attribution and safe grants. Participants may
  rename, test, initiate rotation and disconnect via corresponding token
  actions. Stage requester changes to destination, broader access or duration
  for revision-bound holder approval. Never return delegated credentials to
  requester. Deliver app replacements only to approved destination. Without
  one, require holder-mediated recipient setup before rotating an app.
- Organization settings → API tokens & apps and profile Activity use GET
  `/realm/api-tokens` with optional account_id and GET
  `/api-tokens/{id}/activity` with cursor pagination. Administrators and owners
  can inspect and revoke realm-wide, including when disabled. Show inactive
  profile handoff separately. Apply policy edits through realm settings.

## App handshake

1. POST `/connection-requests` on target realm with app name and grant fields.
   Return request_id, random polling_secret, expires_at and connect_url containing
   only a public opaque identifier. For expansion require connection_id and
   proof of current secret in a protected body field. This proves identity
   only. No scoped management authorization follows.
2. Signed-in browser binds via POST `/connection-requests/{id}/bind`. Show
   requester, acting identity, plain-language powers, channels, exact expiry,
   destination and expansion diff. Mask private details for ineligible viewers.
   Mark missing powers Needs approval. Connect submits one decision. Ask an
   administrator sends Notification Bot DMs to every approver linking to
   Organization settings → API tokens & apps → Requests. Reauthorize on open.
3. POST suffix `/revise` with polling_secret, revision, scopes and channel_ids
   replaces pending selections. Invalidate open views via safe refresh events.
   POST `/decision` with revision, action (connect, ask, approve, decline) and
   optional shorter expiry checks actor and current grantability. Requester
   may decline. Only the existing holder approves expansions. Notify requester
   by DM of delegated decisions.
4. POST `/claim` with polling_secret returns status pending during review,
   then claimed with connection_id, account email, site and new secret once
   (plus signing secret if activated). Later claims and expansions return
   status without secrets. Declined and expired are terminal. Deleted requests
   return generic unavailable. Use 400 for validation, 404 for unknown or
   inaccessible requests including bad proof, 409 for stale decisions or
   capacity conflicts and 429 for throttling. Never put polling proof in URLs.

## Delivery

POST HTTPS JSON containing delivery_id, token_id, name, generation, secret,
expires_at and previous_valid_until. Send Unix seconds in X-Zulip-Timestamp
and lowercase hex HMAC-SHA256 over timestamp, a dot and exact body bytes in
X-Zulip-Signature using the per-token signing key. Receivers verify freshness
(within five minutes), signature and idempotent delivery ID, rejecting older
generations. Retry with fresh timestamp. Only 2xx succeeds.

Apply certificate checks, address and operator policy at connection and every
hop. Reject cross-origin or method-changing redirects, cap at three hops and
enforce ten seconds total. Test with marked inert sample data and disposable
signing material before activation. Display status and up to 1 KiB of escaped,
allowlisted safe response fields or generic failure. Discard raw responses.
Retry at 5, 15, 35, 70 and 120 minutes after initial failure. Recheck current
generation, approved destination revision, feature and validity before sending.
After exhaustion DM the holder with cutoff and recovery steps.
