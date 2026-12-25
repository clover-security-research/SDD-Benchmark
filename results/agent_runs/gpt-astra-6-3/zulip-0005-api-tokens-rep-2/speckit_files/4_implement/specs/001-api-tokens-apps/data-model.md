# Logical PostgreSQL model

Use Django foreign keys, UTC timestamps and opaque public IDs. Check realm
consistency for every relation in the action layer. Use explicit projections
for API responses. Never serialize model instances wholesale.

## Policy and grants

- Extend Realm with creation and review group settings using Zulip system
  group defaults Members and Administrators. Resolve defaults for existing
  realms in a staged migration. Lifetime ceiling is null or 30/90/180/365
  days. Admins edit creation and ceiling, owners edit review. The server
  switch defaults on and takes precedence.
- ApiToken belongs to realm and acting UserProfile. Store kind (personal,
  bot, connection), trimmed name (1–60), nonempty deduplicated scope set
  from FR-07, restricted flag, issued_at, expires_at nullable, revoked_at,
  last_used_minute, revision and next_rotation_at. Unique (token, stream)
  rows reference accessible channels. Deletion removes membership only.
  No rows with restricted=true means zero conversations.
- Lock acting UserProfile before counting unexpired, unrevoked tokens
  including approved unclaimed connections and inserting. Limit 50 or 10
  for bots. Check live bot ownership. Serialize all lifecycle writes in
  consistent account, request, token order and retry conflicting revisions
  only after fresh review. Compare expiry strictly against database time.
  Presets are elapsed days. Resolve custom dates at local start of day in
  displayed creator zone. Clamp omitted lifetime to policy. Reject explicit
  excess or past dates. Recheck against original issuance on edits.
- Credential has token, generation, globally unique SHA-256 digest,
  last four and optional valid_until. Generate zt_ plus 40 uniformly random
  base62 characters with Python secrets. Retry uniqueness conflicts.
  Atomic replacement keeps only new current and previous until now + 24h.
  Parent authorization always wins. Revoke removes both and cancels jobs.

## Applications

ConnectionRequest stores realm, handle digest, proof digest, immutable
bound requester once opened, proposed grant and destination, revision,
created_at, first_submission_at, decision_at, reviewer, outcome and optional
target connection. Pending → review → approved or declined, with direct
approval/decline from pending. Undecided expires at creation + 24h even
without cleanup. Edits increment revision, invalidate earlier decisions in
flight and refresh review displays. Record one outcome per request.

Connection is one-to-one with token, linking requester, approver, initial
request and continuity digest. Approval creates token and connection together.
Approved → claimed under row lock on first valid poll, creating generation
one only if still authorized. Delay scheduled delivery until claimed.
Expansion binds target revision and acting account. Approval updates the
same grant atomically and ends without claim material. Use versioned pending
change records for sponsored rotation, destination and lifetime consent too.
On disconnect delete connection, token, jobs and linked history, retaining
only a minimal terminal proof digest and status for repeat polls for 24h
after termination. Purge unattached terminal proposals after 30 days.

## Delivery, activity and retention

- One delivery configuration per token holds approved HTTPS URL, revision,
  encrypted signing key and optional interval (integer 1–90 days). One
  delivery per (token, generation) stores destination revision, encrypted
  replacement, attempt count, due_at, lease expiry and outcome. Bind encrypted
  values to realm, token, purpose and version. Erase payload on success,
  cancellation or exhaustion. Index pending deadlines and schedule scans.
- Activity references request or token, with timestamp, human/system actor,
  source IP if available, operation and safe outcome. Link preapproval
  history on approval. Partial unique index on token, operation and UTC hour
  for use samples. Upsert once per hour, advance last use monotonically once
  per minute. Purge samples at 90 days and cascade all history at deletion.
  Ordinary revoked tokens remain inactive for 30 days. Deactivation first
  snapshots name and owner into a separate admin inventory expiring in
  30 days, including connections about to be deleted.
- Unique notification keys (token, expiry version, recipient, milestone)
  and (delivery, exhaustion) prevent repeat sends. Index expiry scans.
  Aggregate realm/day counts independently of deletable history. Count
  creations on issuance, traffic per authenticated call before sampling,
  review decisions and elapsed times once on transition, scheduled outcomes
  once per generation. No secret, URL, IP or user labels in metrics.
