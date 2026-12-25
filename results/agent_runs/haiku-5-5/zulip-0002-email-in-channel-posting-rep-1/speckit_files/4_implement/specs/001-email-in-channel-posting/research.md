# Research: Email-In Channel Posting

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

Each finding below cites the repository location it was read from (project-relative). Where a finding is an inference rather than a read fact, it is marked **Inference**.

## R-1. Existing inbound email path

**Decision**: Build on the existing gateway pipeline: SMTP listener (`zerver/lib/email_mirror_server.py`) → queue `email_mirror` → worker (`zerver/worker/email_mirror.py`) → `process_message` (`zerver/lib/email_mirror.py`).

**Rationale**: The pipeline exists, is documented (`docs/production/email-gateway.md`), and is deployed (`puppet/zulip/manifests/app_frontend_base.pp` lists the worker). The spec's behavior changes are inside it.

**Alternatives considered**: A new service for inbound mail. Rejected; it would duplicate the listener, queueing, and rate limiting.

## R-2. Current attribution model (differs from the spec)

**Finding**: `process_stream_message` posts as `channel_email_address.sender`, the owner of the token, after `check_access_for_channel_email_address`. The `From` header is not checked against the sender. Tokens are `ChannelEmailAddress` rows unique on (channel, creator, sender) (`zerver/models/streams.py`), created by `get_channel_email_token` (`zerver/lib/email_mirror_helpers.py`) and returned by `get_stream_email_address` (`zerver/views/streams.py`).

**Decision**: Add a channel-level address model; keep existing tokens unchanged (plan D-1).

**Rationale**: Spec FR-001, FR-004, FR-006 to FR-008 cannot be met by the current token scheme without changing who existing addresses post as.

**Alternatives considered**: Re-key `ChannelEmailAddress`. Rejected (see plan Complexity Tracking).

## R-3. Sender authentication

**Finding**: No DKIM or SPF verification exists in the repository. `git grep -n "DKIM\|dkim\|spf\|Authentication-Results" -- zerver` returns nothing relevant. The SMTP handler (`ZulipMessageHandler` in `zerver/lib/email_mirror_server.py`) accepts all messages and queues them with `X-RcptTo`, `X-MailFrom`, and `X-Peer` headers added.

**Decision**: Trust the `Authentication-Results` header added by the receiving MTA, only when its `authserv-id` equals a configured setting; fail closed when unset (plan D-2).

**Rationale**: Verifying DKIM inside Python would duplicate the MTA and need DNS key lookups for every message. The MTA that terminates inbound SMTP is the component that saw the original connection. The header is the standard mechanism (RFC 8601).

**Alternatives considered**: (a) Verify DKIM in the worker with a Python library. Rejected for now: adds a dependency and a DNS dependency in the worker, and SPF cannot be checked from the message alone. (b) Use only the SMTP envelope `MAIL FROM`. Rejected: it is not the `From` identity the spec attributes to.

**Inference**: The exact header format and the required `authserv-id` value depend on the MTA deployed in front of Zulip (Postfix, Exim, a cloud provider). This is an open item for the deployment docs; the code only needs the configured ID.

## R-4. Reply addresses

**Finding**: `create_missed_message_address` (`zerver/lib/email_mirror.py`) creates a `MissedMessageEmailAddress` per (message, user) with a unique 34-character token (`generate_missed_message_token`). It is called from `zerver/lib/email_notifications.py`. The model (`zerver/models/scheduled_jobs.py`) has `times_used` and `timestamp` but no expiry field. The reply path `process_missed_message` posts to `mm_address.message.recipient` and uses `mm_address.message.topic_name()` at processing time.

**Finding**: `validate_to_address` checks the reply address's user is active and that the channel is still accessible (`access_stream_for_send_message`). It does not check the sender identity (FR-018 gap).

**Decision**: Reuse the model. Add the sender-identity check behind the new switch (plan D-3).

**Rationale**: Meets FR-017, FR-019 (no expiry in the code), and FR-013 (topic follows the message's current topic) without new tables.

**Inference**: "No expiry" is based on the model definition and on the absence of any deletion of these rows in `zerver/lib`, `zerver/actions`, and `zerver/management` (non-test code). A cleanup job elsewhere would have to be confirmed before relying on it.

## R-5. Bounce and postmaster mail

**Finding**: `send_to_postmaster` (`zerver/lib/email_mirror_server.py`) sends mail via `DjangoEmailMultiAlternatives` to `settings.ZULIP_ADMINISTRATOR`. Channel-posting errors for reply addresses are sent as private messages from the notification bot (`send_mm_reply_to_stream`). No sender-facing bounce mail exists.

**Finding**: `zerver/lib/send_email.py` `send_email(template_prefix, ...)` is the templated sender used across the codebase; templates live in `templates/zerver/emails/`.

**Decision**: Use `send_email` with new templates (plan D-9).

**Rationale**: Consistent with other transactional mail; supports `from_address` and language handling.

## R-6. Remote image fetching

**Finding**: `zerver/lib/thumbnail.py` handles only `/user_uploads/` links (`process_link_inline_images_to_thumbnails` returns `None` for other hrefs). `zerver/lib/camo.py` rewrites URLs for browser display only; the server does not fetch them.

**Finding**: The spec's inline-image rules (FR-023, FR-024) can use `upload_message_attachment` (`zerver/lib/upload/__init__.py`) and the thumbnail path once bytes are in hand.

**Decision**: New module `zerver/lib/email_mirror_remote_images.py` with resolved-IP checks on every hop (plan D-8).

**Resolved (T002)**: The HTTP client is `requests`. It is imported across server-side code (for example `zerver/lib/outgoing_http.py`, `zerver/lib/url_preview/preview.py`, `zerver/lib/outgoing_webhook.py`), with `urllib3.util.Retry` for retries. The remote image fetcher uses `requests` with streaming and redirects disabled, so each hop can be checked. No dependency is added.

## R-7. Limits and rate limiting

**Finding**: Per-realm mirror rate limits exist: `RATE_LIMITING_MIRROR_REALM_RULES` in `zproject/computed_settings.py` (50/min, 120/5min, 600/hour), enforced by `rate_limit_mirror_by_realm` via `RateLimitedObject` (`zerver/lib/rate_limiter.py`).

**Finding**: `MAX_FILE_UPLOAD_SIZE = 100` (`zproject/default_settings.py`, with a TODO noting the missing unit suffix). **Resolved (T001)**: the unit is mebibytes. `Realm.get_max_file_upload_size_mebibytes` (`zerver/models/realms.py`) returns it directly, and the API exposes it as `max_file_upload_size_mib` (`zerver/openapi/zulip.yaml`). Attachment limits use `Realm.get_max_file_upload_size_mebibytes() * 1024 * 1024` bytes. `MAX_MESSAGE_LENGTH = 10000`.

**Decision**: Add a per-sender-address rule (default 30/hour) using `RateLimitedObject` keyed on the sender address (plan D-6). Reuse the existing sizes (FR-036).

**Pre-mortem note**: The per-sender key must be normalized (case-folded address) to avoid bypass.

## R-8. Audit and retention

**Finding**: `RealmAuditLog` (`zerver/models/realm_audit_logs.py`) is an enum-based log of admin and configuration events. It has no per-message outcome records and no raw content.

**Decision**: A new `InboundEmailEvent` table (plan D-7), with 7-day raw-mail cleanup.

**Rationale**: Different retention, access control (admin-only raw mail, FR-038), and volume.

## R-9. Account matching

**Finding**: `UserProfile` has both `delivery_email` and `email` (`zerver/models/users.py`, both indexed). `email` may be a fake address when email visibility is restricted.

**Decision**: Match the `From` address against `delivery_email`, case-insensitively, among active users in the realm, excluding mirror dummies. Count matches; zero or more than one is refused (FR-008, FR-009).

**Rationale**: `delivery_email` is the address the user actually receives mail at, which is what authentication can verify. Matching on `email` could match a placeholder.

**Inference**: Whether a case-insensitive lookup needs a dedicated index depends on realm size; confirm in tasks.md.

## R-10. Channel settings UI

**Finding**: Channel settings are in `web/src/stream_edit.ts`, which already references the email gateway bot (`people.EMAIL_GATEWAY_BOT`) for the existing address display. Help content for channels is under `starlight_help/src/content/docs/`. The API is documented in `zerver/openapi/zulip.yaml`; changes must follow `.claude/rules/api-changelog.md`.

**Decision**: Extend the existing channel settings display with the new address, copy, disable, and replace controls. Confirm the exact UI placement with the visual-test skill during implementation; no design decision is made here beyond what the spec states.

## Open questions carried forward

1. Which MTA sits in front of the Zulip SMTP listener, and what `authserv-id` it uses (R-3). Needed for the deployment doc and the rollout plan.
2. Whether the spec's "external partners need a realm account" assumption has billing effects (spec Assumptions; not verifiable in this repository).
3. Whether the stricter reply check (D-3) should eventually become the default, once adoption data exists.
