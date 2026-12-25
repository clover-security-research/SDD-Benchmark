# Research: Email-In Channel Posting

**Feature**: `001-email-in-channel-posting` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

This document resolves the open technical questions for the plan. Decisions
that the spec left to planning are marked **Decision**. Nobody was available to
answer questions, so each decision is a default that the Email & Notifications
working group (WG) should confirm before implementation depends on it.

## Starting point in the existing codebase

Zulip already has an email-to-channel path. The plan extends it rather than
building a parallel system.

| Existing piece | Where | What it does today |
|---|---|---|
| SMTP ingress | `zerver/lib/email_mirror_server.py` (`ZulipMessageHandler.handle_RCPT`, `handle_message`) | Validates recipients at RCPT time, rate-limits per realm, publishes raw mail to the `email_mirror` queue. |
| Queue worker | `zerver/worker/email_mirror.py` (`MirrorWorker`) | Parses mail and calls `process_message`. Already asynchronous (FR-035 is largely met). |
| Routing | `zerver/lib/email_mirror.py` (`process_message`, `process_stream_message`, `process_missed_message`) | Dispatches on the recipient: missed-message reply addresses vs. channel addresses. |
| Channel addresses | `ChannelEmailAddress` in `zerver/models/streams.py`; `get_channel_email_token`, `encode_email_address`, `decode_email_address` in `zerver/lib/email_mirror_helpers.py`; endpoint in `zerver/views/streams.py` (about line 1506) | One token per (channel, creator, sender). The address encodes a slug of the channel name plus the token. The posting identity is the stored `sender` (often the gateway bot), **not** the From header. |
| Reply addresses | `MissedMessageEmailAddress` in `zerver/models/scheduled_jobs.py`; `generate_missed_message_token` (`mm` + 32 hex), `create_missed_message_address`, `process_missed_message` | Per-notification reply addresses. The reply is posted as the token's recipient user. **No From check.** |
| Access checks | `check_access_for_channel_email_address`, `validate_to_address`, `access_stream_for_send_message` | Reuses in-app channel posting rules. |
| Topic and body | `strip_from_subject`, `is_forwarded`, `construct_zulip_body`, `extract_body`, `filter_footer`, `send_zulip` | Subject-to-topic, body extraction, and posting. Topic default is `_("Email with no subject")`. |
| Attachments | `extract_and_upload_attachments` to `upload_message_attachment` (`zerver/lib/upload/__init__.py`) | Stores attachments with the same rules as in-app uploads. Inline images with a Content-ID are **not** handled. |
| HTML to Markdown | `zerver/lib/markdown/from_html.py` (`convert_html_to_markdown`, a `markdownify` subclass) | Converts HTML bodies. |
| Thumbnails | `zerver/lib/thumbnail.py` (`maybe_thumbnail`, `process_inline_images_to_thumbnails`, `libvips_check_image`) | Thumbnails and validates uploaded images. |
| Image proxy | `zerver/lib/camo.py` (`get_camo_url`), used in `zerver/lib/markdown/__init__.py` | Rewrites external image URLs for rendering in-app. It does **not** fetch the image server-side. |
| Rate limiting | `RateLimitedRealmMirror`, `rate_limit_mirror_by_realm`, `RATE_LIMITING_MIRROR_REALM_RULES` (`zproject/computed_settings.py`) | Per realm: 50/min, 120/5 min, 600/h. |
| Bounces | `log_error`, `send_to_postmaster`; `send_email` in `zerver/lib/send_email.py` | No sender-facing bounce exists today. Errors go to the log. |
| Catch-all | `EMAIL_GATEWAY_PATTERN` and the `ZulipEmailForwardError` "Bad stream token" path | Unknown addresses are rejected. There is no catch-all channel. |

Docs read: `docs/subsystems/email.md`, `docs/subsystems/queuing.md`,
`docs/subsystems/markdown.md`; the help article
`starlight_help/src/content/docs/message-a-channel-by-email.mdx`. The
"Documented in" pointers in the worker and the `api_docs` references were
followed as needed.

## Findings that change the spec's assumptions

1. **Current attribution is by token, not by From.** The reply path posts as
   whoever owns the token. Anyone who learns a reply address or a channel
   address can post as that identity. FR-010 and FR-016 require fixing this for
   both paths. This is a security-sensitive change and should be reviewed by the
   WG.
2. **The channel address has no channel ID.** The spec requires a channel
   identifier plus a routing token (FR-012). The existing address carries only a
   name slug and a per-creator token, so a new address form is needed.
3. **The existing channel-address model is per (channel, creator, sender).**
   The new feature needs exactly one address per channel (FR-001), so a new model
   is needed. The legacy model stays in place for existing addresses.
4. **Inline images are not handled.** Parts with a `Content-ID` and an `image/*`
   type are not uploaded or rendered today (FR-021).
5. **HTML is not preferred today.** `construct_zulip_body` defaults to
   `prefer_text=True`. The spec requires HTML conversion first (FR-019), with
   plain text as the fallback. The new path therefore defaults to HTML.
6. **No sender-facing bounce exists.** Bounces (FR-027 to FR-031) are new.
7. **No server-side remote image fetch exists** in the mirror. Markdown uses the
   camo proxy, which fetches on the client's behalf. FR-022 to FR-025 require
   server-side fetching, which is new and SSRF-sensitive.

## Resolved questions

### R1. Sender authentication evidence (FR-010, FR-011, SC-005)

- **Question**: What counts as evidence that a named user's mail provider sent the mail?
- **Options considered**:
  1. Trust the From header. Rejected: forgeable, and the spec forbids it.
  2. A per-user secret token in the From or Reply-To path, or a per-user mailbox secret. Rejected for v1: users cannot add a token to ordinary mail clients, and it does not cover the "VP emails from Outlook" case.
  3. Read the receiving MTA's `Authentication-Results` header and accept DMARC or aligned DKIM results from a trusted authserv-id. **Chosen.**
- **Decision**: Accept a message as authenticated when the `Authentication-Results` header added by the trusted receiving MTA (identified by a configured `authserv-id`, default to the server's own hostname) contains either `dmarc=pass` for the From domain, or `dkim=pass` whose `header.d` aligns with the From domain (equal, or a subdomain of the same registrable domain). Headers from any other authserv-id are ignored. The server must not trust a client-supplied `Authentication-Results` header.
- **Rationale**: RFC 8601 defines the header; RFC 7489 (DMARC) defines the alignment rules. This is the mechanism a mail provider's signing actually produces, so it covers mail from the executive's own provider without any user-side setup.
- **Deployment constraint (must be documented)**: Evidence exists only if the MX that receives the mail adds `Authentication-Results`. A bare `email_mirror_server` exposed directly to the internet verifies nothing, so every mail would bounce. The operator guide must say so and name the authserv-id to configure. This is a **pause-for-discussion item** under AGENTS.md (security-sensitive).
- **Alternatives rejected later**: SPF-only evidence. SPF authorizes the sending host, not the From identity, and fails on forwarding. It is used only as a supporting signal through `dmarc=pass`.

### R2. Channel address format (FR-001, FR-004, FR-012)

- **Decision**: Local part `channel.<channel_id>.<routing_token>` at `EMAIL_GATEWAY_PATTERN`. The routing token is 32 characters from the existing random generator used for `ChannelEmailAddress.email_token`.
- **Collision check**: Legacy addresses split on `.` and `+` and never contain two dots in the local part, because the name slug replaces `.` with `-`. Reply addresses are `mm` + 32 hex with no dots. The dispatcher checks the new pattern (exactly two dots, first segment `channel`) before any legacy decoding, so the three forms do not collide.
- **Verification**: `channel_id` is parsed as an integer. The routing token is compared with `django.utils.crypto.constant_time_compare`. A mismatch is "unknown address" (FR-012).
- **Rationale**: The channel ID gives a fast, unambiguous lookup. The token is what makes the address a bearer secret. Regeneration (FR-004) only changes the token, so the old address stops matching immediately.

### R3. Where the per-channel address and its state live (FR-001, FR-003, FR-004)

- **Decision**: New model `ChannelInboundAddress` (one row per channel) with `realm`, `channel` (unique), `routing_token` (unique), `enabled` (default `True`), `date_created`, `date_regenerated`. This needs a schema migration (see Open items).
- **Rationale**: The spec lists these exact attributes. The legacy `ChannelEmailAddress` is per creator and sender, which does not fit.
- **Alternatives rejected**: Reuse `ChannelEmailAddress` with a nullable sender. Rejected because it mixes two meanings of "address" and the legacy uniqueness constraint `(channel, creator, sender)` would need changing.

### R4. Feature gating (FR-005, FR-039)

- **Decision**: Two gates. A server setting `CHANNEL_INBOUND_EMAIL_ENABLED` (default `False`, in `zproject/default_settings.py`) and a realm boolean `channel_inbound_email_enabled` (default `False`). The address is displayed only when both are on. With the server gate off, the SMTP handler rejects the new address form with a 550 and no bounce is sent.
- **Rationale**: Matches FR-005 ("realm and server") and FR-039 (server switch plus per-channel enablement).
- **Note**: The realm boolean requires a migration. Alternatively it could live in a realm feature table. Decision: a realm boolean, to match existing realm-level flags.

### R5. Sender resolution (FR-006, FR-007, FR-008)

- **Decision**: Take the single address in the From header. Resolve it with `UserProfile.objects.filter(realm=channel.realm, is_active=True, delivery_email__iexact=from_address)`. Zero matches is "no matching user". More than one is "ambiguous user" and is bounced (FR-007). Use `delivery_email`, not `email`, because `email` may be a placeholder address in realms with restricted email visibility.
- **Rationale**: `delivery_email` (in `zerver/models/users.py`) is the real address that the mailbox owner uses. The `email` field can be fake, so matching on it would misattribute mail.
- **Note**: Confirm `delivery_email` against the `EMAIL_ADDRESS_VISIBILITY` behavior during implementation.

### R6. Multiple From addresses and multiple recipients (FR-014)

- **Decision**: More than one From address is bounced with "could not determine a single sender". Each recipient channel address is processed independently, as the existing `find_emailgateway_recipient` loop does, with one result per address. The bounce for each failed address names only that address.

### R7. Topic derivation (FR-013)

- **Decision**: Reuse `strip_from_subject`. Keep `_("Email with no subject")` as the documented default topic. Keep the empty-topic-only policy branch from `process_stream_message`. Extract the shared subject-to-topic logic into a helper so the legacy and new paths call the same code.
- **Rationale**: The spec asks for a documented default, and the existing translated string already is one.

### R8. Body and inline images (FR-019, FR-021, FR-026)

- **Decision**: New path defaults to HTML (`prefer_text=False`), converted with `convert_html_to_markdown`, and falls back to plain text. Inline images are parts with a `Content-ID` and `image/*` type. Each is uploaded with `upload_message_attachment` and referenced from the HTML through its `cid:` URL, replaced with Markdown image syntax, so the existing thumbnail path renders it. Images that are not referenced inline are attachments and keep the existing link behavior.
- **Rationale**: Reusing the upload and thumbnail pipeline gives the parity with in-app uploads required by FR-026 and SC-004.

### R9. Remote images: fetch safety (FR-022 to FR-025)

- **Question**: How to fetch remote images from the server without SSRF or DNS rebinding?
- **Decision**:
  - Schemes: `https` and `http` only.
  - Resolve every A and AAAA record first. Reject any address that is loopback, link-local (`169.254.0.0/16`, `fe80::/10`), or a cloud metadata address (`169.254.169.254`, `fd00:ec2::254`, `metadata.google.internal` by name). These are rejected **unconditionally** (FR-023).
  - Private, RFC 1918, and ULA addresses are allowed only when the host is on the administrator's allowlist, `EMAIL_GATEWAY_IMAGE_HOST_ALLOWLIST` (a server setting). Public addresses are allowed by default.
  - Connect to the validated IP address (pinning). The `Host` header and TLS SNI use the original name, so the resolved address cannot change between check and connect.
  - Re-run the same validation on every redirect, with at most 3 redirects.
  - Caps per email: 10 images, 10 MiB total, 10 seconds wall-clock for all fetches (FR-025). Each image must pass `libvips_check_image` and have an `image/*` content type.
  - Any failure produces a placeholder that names the reason (FR-024).
- **Rationale**: Validating the resolved address and then connecting to that same address is the standard defense against DNS rebinding. Unconditional blocking of loopback and metadata addresses follows FR-023.
- **Alternatives rejected**: Using the camo proxy for fetching. Rejected because it does not produce a stored, thumbnailed upload (FR-026). Trusting a generic URL-preview fetcher without checking it. The repo has `zerver/lib/url_preview/`, but I did not verify whether it blocks private addresses. **Verification task**: check it before reusing anything from it, and do not assume it is safe.
- **Pause-for-discussion**: This is a security-sensitive choice that the spec already flags. The WG must review the allowlist scope (server versus realm) and the default caps.
- **Allowlist scope decision**: Server-level for v1. Cloud operators manage it, and self-hosted admins edit settings. A realm-level allowlist would need a model and is deferred.
- **Implementation decision (T003, T004)**:
  - (a) `zerver/lib/url_preview/` was audited and not reused. `PreviewSession` subclasses `OutgoingSession`, whose docstring says it forces requests through the Smokescreen egress proxy. The proxy does the connecting, so there is no in-process private-address check, and the connection cannot be pinned to a validated IP.
  - (b) The client is `requests` with a per-hop `HTTPAdapter` subclass, `_PinnedAddressAdapter`. It overrides `build_connection_pool_key_attributes` to connect to the validated IP, and sets the pool's `server_hostname` to the original name for HTTPS (SNI and certificate checks). The `Host` header is set explicitly. Redirects are followed by hand so each hop is validated again. No new dependency is needed, since `requests` and `urllib3` are already present.
  - Verified with the offline tests in `zerver/tests/test_email_mirror_remote_images.py`, which check the connected address and the server-seen Host header. A one-off TLS handshake against a self-signed certificate for the original name also passed.

### R10. Reply addresses (FR-015 to FR-018)

- **Current behavior**: `MissedMessageEmailAddress` is created per notification and posts as its user, with no From check. It has no time expiry. Access loss is checked in `validate_to_address` through `is_user_active` and `access_stream_for_send_message`.
- **Decision**: Keep the existing `mm` format. Add the same sender gate as channel posting (R1, R5), so the From must match the token's user and must carry authentication evidence (FR-016). Reply addresses keep working for the retention period and stop once access is lost (FR-017), which the existing access check already enforces. **Add** an on-demand way to get a reply address for any visible channel message (FR-018), as a new API endpoint.
- **Note**: The new API endpoint changes the public API. Follow `.claude/rules/api-changelog.md` and `docs/processes/api-design.md`, and add OpenAPI docs in `zerver/openapi/zulip.yaml`.

### R11. Bounces (FR-027 to FR-031)

- **Decision**: New template under `templates/zerver/emails/` (text and HTML), sent with `send_email` (`zerver/lib/send_email.py`) to the sender address, which may be a raw address rather than a user. Each bounce quotes the subject and body, truncated to `CHANNEL_INBOUND_EMAIL_QUOTE_LIMIT` characters (default 3000). The target channel name appears only when the sender resolves to an active user who can access that channel. A private channel the sender cannot access is never named (FR-031).
- **Loop prevention (FR-028)**: No bounce for `Auto-Submitted` other than `no`, `Precedence` of `bulk`, `list`, or `junk`, any `List-*` header, a null `Return-Path` (`<>`), the gateway's own address, or a `MAILER-DAEMON` sender. Existing `process_missed_message` already drops `auto-replied` and `auto-generated`.
- **Bounce rate limit**: Bounces to a given sender address are rate-limited. This limits backscatter abuse when From is forged (see R1).
- **Risk**: A bounce to an unauthenticated From is sent to an address the sender may not own. The bounce contains no private data (FR-031), so the exposure is limited. The per-address rate limit is the mitigation. Flagged for WG review.

### R12. Rate limiting (FR-034)

- **Decision**: Keep the existing per-realm limiter. Add a per-sender-address limiter (`RateLimitedSenderAddress`, a `RateLimitedObject` keyed on the lowercased From address) with `CHANNEL_INBOUND_EMAIL_SENDER_RATE_LIMIT_RULES`, default equal to `RATE_LIMITING_MIRROR_REALM_RULES`.
- **Rationale**: The spec says "the same as the existing email-mirror limits" as the default. Keying on the sender address stops one sender from exhausting a realm's budget.

### R13. Failed-mail store and retention (FR-036)

- **Decision**: New model `FailedInboundEmail` (realm, received time, expiry time, storage path). The raw message is written as a private file through the upload backend's storage, not in a database column, because raw mail can be large. Expiry defaults to 7 days (`CHANNEL_INBOUND_EMAIL_FAILED_RETENTION_DAYS`). A management command deletes expired rows and files. It is scheduled with the same cron mechanism used for other retention cleanup, to be confirmed during implementation.
- **Pause-for-discussion**: Raw mail contains personal data. The storage location, access control, and deletion path need WG and privacy review.

### R14. Audit log and admin view (FR-037, FR-038)

- **Decision**: New model `ChannelInboundEmailLog` (realm, sender address, optional user, channel ID, outcome enum, reason, Message-ID, timestamp), indexed on `(realm, timestamp)`. It records every post, bounce, and catch-all route. An admin-only JSON endpoint lists the records, and a page in the organization settings UI displays them. The retention period for audit rows is an open item; default is no automatic deletion until the WG decides.
- **Rationale**: Existing `RealmAuditLog` is for administrative events and its schema is not a good fit for per-message outcomes. A dedicated table avoids overloading it.
- **Alternative rejected**: Reuse `RealmAuditLog` with new event types. Rejected because the event rows are high-volume and need sender-address and outcome columns.

### R15. Catch-all routing (FR-032, FR-033)

- **Decision**: Mail to the gateway host that matches neither the channel form nor the reply form goes to the realm's default channel. The default is `#email`, set per realm in a new nullable `Realm` field `channel_inbound_email_default_channel` (a foreign key to `Stream`). Only realm administrators can set it. If it is null, or the channel is archived, deleted, or unavailable to the sender, the mail is bounced.
- **Pause-for-discussion**: This needs a migration and a new realm setting. The spec says "configured default channel", which could also mean server-wide. Per-realm is the right scope for Zulip Cloud, which is multi-realm. Decision recorded; confirm with the WG.

### R16. Catch-all: where the original recipient appears (FR-032)

- **Decision**: The posted message includes a line `**To:** <original recipient address>` above the body, using the same preamble mechanism as `show_sender` in `construct_zulip_body`.

### R17. Attribution in the posted message

- **Decision**: Post with `internal_send_stream_message` as the resolved user. The `email_gateway=True` flag used today is kept so existing gateway behavior stays the same. The posted message does not show the gateway as author.

## Alternatives considered (summary)

| Topic | Chosen | Rejected |
|---|---|---|
| Sender identity | From plus DMARC or aligned DKIM from the trusted MX (R1) | From alone; per-user token |
| Address model | New `ChannelInboundAddress` (R3) | Reuse `ChannelEmailAddress` |
| Remote images | Server fetch with IP pinning and allowlist (R9) | Camo; unverified URL-preview fetcher |
| Failed mail | File storage with expiry (R13) | DB column |
| Audit | Dedicated table (R14) | `RealmAuditLog` |
| Catch-all scope | Per realm (R15) | Server-wide |

## Open items for the WG (decisions made, need confirmation)

1. Authentication evidence model and the trusted `authserv-id` (R1). Security review.
2. Image allowlist scope: server versus realm (R9).
3. Default caps for images and bounce quote length (R9, R11).
4. Storage and access for failed raw mail (R13). Privacy review.
5. Catch-all scope and default-channel administration (R15).
6. Audit-row retention (R14).
7. Bounce risk to unauthenticated From addresses (R11).

None of these blocks the design artifacts. Each is recorded here and in `plan.md`.

## Implementation decisions (made during /speckit-implement)

These refine the decisions above. Each was made without a reviewer available.

- **I1 Address row creation (D2 refined).** `ChannelInboundAddress` is created by a
  `post_save` handler on `Stream` when a channel is created. This covers every
  creation path, including fixtures, rather than only `zerver/actions/streams.py`.
  Bulk creation (`bulk_create_streams`, data import) does not fire signals; the
  backfill migration covers existing channels. A channel without a row cannot
  receive mail, so such a channel is reported as an unknown address.
- **I2 Catch-all realm (R15 refined).** A gateway address does not name a realm,
  so the sender decides it. Mail goes to the default channel of the one realm in
  which the authenticated sender is an active user and that has both gates on and
  a default channel set. Zero such realms gives `no_default_channel`; several give
  `ambiguous_user`. This is a WG decision point (pause item 7).
- **I3 Archived default channel.** An archived default channel gives
  `channel_unavailable` (C6). It is not cleared, since archiving does not clear
  realm settings that point at a channel.
- **I4 Reply-path mismatch reason.** An authenticated From that is not the
  reply address's account gives the new reason `sender_mismatch`, not
  `no_matching_user`, so the bounce text is accurate.
- **I5 Audit row realm.** `ChannelInboundEmailLog.realm` is nullable, so mail that
  matches no realm (for example, a rejected catch-all) still gets one audit row
  (SC-002).
- **I6 Log hygiene.** Routing tokens are bearer secrets. Neither the SMTP log nor
  the inbound log line includes the recipient address. The audit row keeps it, as
  data-model.md specifies.
- **I7 Sender authentication alignment.** DKIM and DMARC alignment is exact
  equality with the From domain. Relaxed alignment needs a public suffix list,
  which Zulip does not ship. Subdomain mail therefore needs DMARC `header.from` to
  equal the From domain. This is stricter than the spec's wording and needs WG review.
- **I8 Test template.** The shared test database template is keyed on migration
  names, so editing an unreleased migration in place needs the template dropped.
- **I9 Audit endpoint paging.** C12 lists `num_before` or `num_after`. Only
  `num_before` with `anchor` is implemented, newest first.
- **I10 Not implemented in this pass.** The web app pieces (T033 to T035, T060,
  T061, T066), the help center and operator docs (T068 to T070), and the
  `add catch-all default channel` picker. Notification reply addresses (T039)
  already existed (`zerver/lib/email_notifications.py`), so no change was needed.
