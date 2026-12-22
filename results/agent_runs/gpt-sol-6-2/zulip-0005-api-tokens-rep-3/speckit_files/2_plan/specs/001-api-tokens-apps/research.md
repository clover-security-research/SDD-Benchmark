# Research decisions

## Credential resolution and authorization

**Decision.** Recognize scoped keys in the existing Basic API and incoming webhook authentication paths. Resolve a realm-bound credential and preserve the authenticated UserProfile as the actor. Carry the token and matching credential generation separately. Require an explicit method-level allowlist for scoped requests, with object-level checks in shared message, stream and attachment code. Keep management and consent session-authenticated with CSRF protection.

**Rationale.** Zulip's authentication and webhooks converge in `zerver/decorator.py` and `zproject/urls.py`. Existing views and actions already check permissions and record user identity. Scopes add a second boundary. Restrict mixed results before pagination, counts and anchors. Preserve a distinct unrestricted value and empty restricted set.

**Alternatives considered.** A synthetic user would change attribution and membership. Treating a token as a full API key and filtering only endpoint responses cannot protect writes, counts or indirect access.

## Live delivery

**Decision.** Bind the registration and queue to both token ID and the credential generation used to register. Share the scope policy across registration state and queue delivery. Revalidate live permissions and generation at delivery, including parked long polls. Remove unsupported event types and filter mixed events by their current message/channel provenance. Validate before serialization and after queue replay or worker restart.

**Rationale.** `zerver/lib/events.py` and `zerver/tornado/event_queue.py` serve initial state and later events separately. A user-owned queue or client narrow alone cannot enforce current permissions or secret expiry.

**Alternatives considered.** Registration-only filtering and relying on patched SDKs leave existing queues or custom clients outside the boundary.

## Credential and consent transactions

**Decision.** Use additive PostgreSQL tables and Django actions. Store indexed digests for random credentials and suffixes for display. Encrypt recoverable secrets using deployment-managed keys only while an unclaimed response or scheduled delivery requires them, and for active hook signing material. Generate the first token on approval in an unclaimed state. Consume the claim and clear encrypted material atomically before returning it. Start the 24-hour claim window at approval. A successful claim with a lost response requires rotation or reconnection.

**Rationale.** Approval reserves quota and records the final terms. Lock the owner for quota allocation and lock token/request rows in a documented consistent order for lifecycle mutations. Version review terms to prevent stale consent. Tie upgrades to the current grant revision as well as proposal version.

**Alternatives considered.** Creating only at claim does not reserve the approval's grant and quota. Storing plaintext for retries broadens secret exposure. Replaying a claim response violates one-time disclosure.

## Rotation and delivery

**Decision.** Use a scheduled scanner and existing queue infrastructure with durable delivery state. Publish a replacement and its immediate predecessor deadline atomically with delivery creation. Use six total attempts including the first, within two hours, with stable delivery ID and bounded backoff. Treat HTTPS 2xx as successful delivery. Test delivery uses sample fields, including a sample signing identity, and the same network policy. Manual rotation clears overlap and outstanding delivery work. Reconfiguration, revoke and expiry invalidate outstanding work before another attempt starts.

**Rationale.** Django transactions plus a durable pending row recover from duplicate workers and crashes between commit and enqueue. Network completion is at-least-once, so receivers can deduplicate. An HTTP request already sent cannot be recalled. Recheck state before applying worker results, and promptly invalidate any credential exposed by a concurrent revocation.

**Alternatives considered.** Publishing only after delivery leaves the recipient holding an unusable replacement during the handoff. Holding DB transactions open during network I/O stalls credential operations. Using a generic outgoing webhook client without destination restrictions would extend the SSRF surface.

## Policy, access and telemetry

**Decision.** Use existing realm group settings and bot ownership checks. Creation requires an eligible non-guest human actor and current authorization to manage the subject. Delegated grants run as the approver. Permit requester access to manage connection lifecycle, while owner confirmation is required for permission expansion or destination change. Default to 30 days, clamp implicit defaults, reject explicit expiry above the cap. Accept RFC 3339 timestamps in APIs and convert the UI's custom date from realm-local midnight. Use Zulip's server timezone as the deployment fallback if no organization timezone exists, and make the configured cutoff explicit in review. Add dedicated token Activity and aggregate metrics, with an atomic upsert for hourly usage sampling and a conditional one-minute update for last use.

**Rationale.** Preserves existing role semantics and organization action audit attribution. A bounded credential-specific activity store supports the expected rotation volume. Active quota includes approved unclaimed credentials. Approval adds an initial claim deadline independently of the proposal's pending deadline and grant expiry.

**Alternatives considered.** General organization audit entries for rotation would violate SC-007. Auto-changing existing grants when the lifetime policy changes would violate the spec's prospective policy.

## Related upstream work

Upstream [Zulip #39317](https://github.com/zulip/zulip/issues/39317) concerns accidental legacy bot key regeneration. Keep scoped rotation and legacy regeneration distinct in the settings flow.

## Repository integration details

- Carry credential context in RequestNotes. Audit direct validator callers such as `zerver/views/tusd.py`, the REST wrapper's unauthorized response mapping, and alternate registration in `zerver/tornado/views.py`. Use shared checks in `zerver/lib/message.py`, `message_fetch.py`, `message_send.py`, `message_edit.py` and `streams.py`. Scoped downloads must revalidate at fetch time, including thumbnails. Avoid issuing detached signed URLs. Bind any staged scoped uploads to their subject and token and enforce the destination when attached.
- Hook delivery uses `zerver/lib/outgoing_http.py` with a fail-closed Smokescreen or equivalent verified egress path. Enforce HTTPS, approved destination and address policy with connection-time DNS/IP enforcement. Follow only revalidated same-origin redirects within the total deadline. Use an explicit operator allowlist for private destinations and reject unsafe response excerpts with a conservative redactor.
- Revoke through `zerver/actions/users.py` and `zerver/actions/user_settings.py`. Audit committed password writes in `zerver/forms.py` and management commands. Model the scanner on `deliver_scheduled_messages` and its production Supervisor and development scheduling. Use Notification Bot, `zerver/lib/send_email.py` and the analytics count infrastructure.
- Use `REALM_PERMISSION_GROUP_SETTINGS` and existing group evaluation, realm setting events and settings controls. Explicitly distinguish bot ownership from the broader administrator access allowed by `access_bot_by_id`. Filter inactive or ineligible approvers from current recursive group membership.
