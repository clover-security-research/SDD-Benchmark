# Research: Email-In Channel Posting

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md)

Findings below were gathered by reading the repository. Each cites the code it relies on. Where something was not verified, it is marked as such.

## Existing state (what the feature extends)

- **Channel inbound addresses already exist.** `ChannelEmailAddress` (`zerver/models/streams.py`, ~L496) stores `realm`, `channel`, `creator`, `sender`, a unique `email_token`, and `deactivated`. `get_channel_email_token` (`zerver/lib/email_mirror_helpers.py`) creates them. `get_stream_email_address` (`zerver/views/streams.py`, ~L1485) returns the address to clients. Sender defaults to the gateway bot.
- **Current attribution is the gateway bot.** `send_zulip` (`zerver/lib/email_mirror.py`) calls `internal_send_stream_message(..., email_gateway=True)` with the channel address's `sender`. `check_access_for_channel_email_address` (`zerver/lib/email_mirror.py`) checks access as `creator` when the sender is the gateway bot. This is the opposite of FR-011, which requires posting as the matched user.
- **The From header is not authenticated.** `process_stream_message` does not check `From` at all, so any sender who knows a channel address can post as that channel's configured sender. A1 states that this is the central change.
- **Reply addresses exist but only for missed messages.** `MissedMessageEmailAddress` (`zerver/models/scheduled_jobs.py`, ~L52) has `message`, `user_profile`, `email_token` (unique), `timestamp`, and `times_used`. `create_missed_message_address` (`zerver/lib/email_mirror.py`, ~L149) is called from `zerver/lib/email_notifications.py` (~L538–547) only when an email notification is built with `EMAIL_GATEWAY_PATTERN` set. `process_missed_message` posts as `mm_address.user_profile` but does not check the From address. FR-020 therefore needs a new check.
- **No deletion of reply addresses was found** in `zerver/lib`, `zerver/actions`, `zerver/management`, `zerver/worker`, `zerver/tornado`, or `zerver/data_import` (grep for `MissedMessageEmailAddress` near `delete`/`filter`). Not exhaustively verified across the whole repo; to be re-checked during implementation. This supports FR-019 without a new lifetime rule, provided the access check remains.
- **Rate limiting** is per realm (`RateLimitedRealmMirror`, `RATE_LIMITING_MIRROR_REALM_RULES` in `zproject/computed_settings.py`). FR-032 requires per-sender limits, which is new.
- **SMTP ingress** (`zerver/lib/email_mirror_server.py`) performs early checks in `handle_RCPT` via `validate_to_address`, with 550 replies for rate limits and access denials. It enqueues `email_mirror` events with the raw message. The worker (`zerver/worker/email_mirror.py`) re-parses and calls `process_message`.
- **Attachments** go through `upload_message_attachment` (`zerver/lib/upload/__init__.py`, ~L296) in `extract_and_upload_attachments`. This already applies the realm upload path, which FR-024 requires.
- **Thumbnails** go through `rewrite_thumbnailed_images` and `manifest_and_get_user_upload_previews` (`zerver/lib/thumbnail.py`, ~L441, ~L678). `docs/subsystems/thumbnailing.md` describes the pipeline.
- **No DKIM, DMARC, or Authentication-Results handling exists** in `zerver/lib`, `zerver/worker`, `zerver/management`, `zproject`, `requirements`, `tools`, or `pyproject.toml`. This is new work.
- **Constitution** (`.specify/memory/constitution.md`) is the unfilled template. No principles exist to cite.

## Decision 1: Sender authentication source

- **Decision**: Accept only a passing result from an `Authentication-Results` header (RFC 8601) added by a server-administrator-allowlisted `authserv-id`. Zulip does not run DKIM or DMARC verification itself in this version. Attribution requires `dmarc=pass`, or `dkim=pass` with `header.d` aligned to the From domain (FR-007). Headers from any other `authserv-id` are ignored. The SMTP ingress strips inbound `Authentication-Results` headers from untrusted peers before processing (to be implemented as a precondition).
- **Rationale**: The spec requires authentication by "the receiving mail server" (FR-007). Verifying DKIM in-process means handling DNS key lookups and canonicalization in the SMTP path, with no existing dependency. Trusting the MTA's result matches how mailing-list and ticketing systems usually work, but it requires the MTA to be the only path to the ingress, which the security review must confirm.
- **Alternatives considered**:
  - *Verify DKIM/DMARC in Zulip with a library such as dkimpy.* Stronger in principle, since it does not depend on the MTA. Rejected for this version: it adds a dependency, DNS lookups in the SMTP path, and the review burden of a new crypto integration. Could be revisited as a follow-up. (Dependency availability not verified.)
  - *Trust the From header.* Rejected: any sender can forge it (A1).
  - *Post under a gateway identity when unauthenticated.* Rejected: the spec forbids posting under any identity without authentication (FR-007).
- **Risk**: If the ingress is reachable without the trusted MTA, a sender can forge `Authentication-Results`. Mitigation: strip the header at the ingress and make the trusted `authserv-id` a required server setting that defaults to "feature off".

## Decision 2: Reply-address storage and lifetime

- **Decision**: Reuse `MissedMessageEmailAddress` for per-notification reply tokens. Extend it to cover channel notifications (FR-017), keep the random token (FR-018), and enforce that the From account equals `user_profile` (FR-020). Do not add expiry (FR-019). Access is checked at reply time.
- **Rationale**: The table already stores the issuing user and message, and the token is already random. A new table would duplicate it. The existing `times_used` counter supports the audit requirement.
- **Alternatives considered**:
  - *Encode user and topic in the token (PRD §6.4).* Rejected: A8 forbids it, because it reveals context and makes revocation impossible.
  - *New reply-token table keyed by topic instead of message.* Considered. Rejected because the spec's Reply Address entity is per-notification and the message FK is already the natural target. Topic is derived from `message.topic_name()`.
- **Deletion check (T035)**: `git grep` for `MissedMessageEmailAddress` outside migrations finds no code that deletes these rows directly (only creation in `create_missed_message_address` and lookups). Rows are removed only by `on_delete=CASCADE` when their message or user is deleted. A reply to a deleted message therefore fails as `reply_invalid`, which is the intended behavior.
- **Reply address format**: Replies use the `reply+<token>` local part from `contracts/inbound-address-format.md`. The bare `mm<token>` form already sent is still accepted.
- **Risk**: Storage growth, because every channel notification now creates a row. Mitigation: index and size estimate in data-model.md; a retention decision is a question for the WG, not a blocker.

## Decision 3: Remote image fetching

- **Decision**: Fetch in a new queue worker (`email_mirror_remote_images`), after the message is posted with a placeholder (FR-030). The fetcher:
  - resolves the host once, checks every resolved address against loopback, link-local, private, and unspecified ranges unless the host is in an administrator allowlist (FR-027);
  - connects to the checked address, with the original host sent in the Host/SNI, so DNS cannot be rebound between check and connect;
  - sends no cookies or credentials (FR-028);
  - follows at most 3 redirects, re-running the address check on each;
  - enforces a timeout and a byte limit;
  - accepts only `image/*` content types whose bytes decode as images (FR-028).
- **Rationale**: Blocking the SMTP path (FR-030) rules out inline fetches. The DNS-pinned connect is the standard SSRF defense. Re-hosting avoids hotlinking (A11).
- **Alternatives considered**:
  - *Use an existing outbound fetcher in the codebase.* None was found that enforces these rules. Searching for an existing `requests`-based image fetcher with private-IP blocking was not exhaustive; to be checked during implementation before writing a new one.
  - *Inline fetch with a short timeout.* Rejected: it blocks SMTP sessions and violates FR-030.
  - *Hotlink.* Rejected: privacy, and FR-026 forbids it.
- **Risk**: SSRF bugs are the highest-impact failure here. Mitigation: dedicated tests for loopback, link-local (169.254.169.254), IPv6 mapped addresses, redirects to private addresses, and DNS rebinding (SC-007).

## Decision 4: Attachment and image storage

- **Decision**: Reuse `upload_message_attachment` (already used by `extract_and_upload_attachments`). Check size against the realm limit before any upload, so oversize mail is rejected whole (FR-031). Inline `cid:` parts go through the same path and are referenced in the body (FR-025). Remote images, once fetched, are stored with the same upload path and then thumbnailed by the existing pipeline.
- **Rationale**: FR-024 requires the same mechanism and limit as app uploads. The existing function already does this.
- **Risk**: The check must run before any upload so that a rejected message leaves no orphaned files. The plan puts the size check in the validation step.

## Decision 5: Topic, body, and content

- **Decision**: Keep `strip_from_subject` for prefix stripping and `MAX_TOPIC_NAME_LENGTH` truncation (FR-014). Keep `construct_zulip_body` and `extract_html_body` / `extract_plaintext_body`, and keep quoted history as quote blocks (FR-023, A18). Body length uses `settings.MAX_MESSAGE_LENGTH` (FR-031).
- **Rationale**: These already implement most of the spec. The changes are limited to rejecting oversize bodies instead of truncating (`normalize_body` currently truncates with `"[message truncated]"`, which conflicts with FR-031's "MUST NOT post in part"). This is a behavior change to flag in the commit message.
- **Note**: Multi-channel rejection (FR-015) and empty-subject default topic (FR-014) differ from current code. Current code uses `_("Email with no subject")` for empty subjects, and FR-014 requires the realm's default topic. Resolve in implementation by confirming the realm default topic name.

## Decision 6: Catch-all, audit, and retention

- **Decision**: Catch-all is a server setting naming a channel, off by default (FR-036, FR-037). Catch-all mail goes through the same checks (A16). One audit record per inbound outcome (FR-038). Raw mail stored for 7 days in a restricted store, deleted by a scheduled job (FR-039).
- **Rationale**: Matches the spec and the existing `EMAIL_MIRROR_LOG_PATH` logging. Audit records need a table so that SC-009 can be tested, since log files are not queryable in tests.
- **Alternatives considered**: *Log-only audit.* Rejected: not testable and not queryable for admins.

## Decision 7: Rollout

- **Decision**: Two switches: server-level `EMAIL_IN_ENABLED` (FR-006), and per-channel `email_in_enabled` (FR-004). Both default off. Gate new sender-authentication behavior on the same switch so that the mirror's old path cannot silently post as the gateway bot after rollout (A22 says the mirror is the starting point, so this path must be removed or gated, not left in place).
- **Rationale**: FR-040 requires rollout behind the switch on Cloud first.

## Unresolved (to be confirmed during implementation or by reviewers)

1. Exact DKIM/DMARC library choice if the Security review rejects Decision 1.
2. Whether an existing safe image fetcher exists elsewhere in `zerver/lib` (not exhaustively searched).
3. Whether `ChannelEmailAddress` should move from `sender`-based attribution to `From`-based (affects existing migrations `0629_*`).
4. Whether `MAX_MESSAGE_LENGTH` truncation in `normalize_body` must be replaced with rejection for email only.
5. Realm default topic name for empty subjects (FR-014). **Resolved (T002)**: `Message.EMPTY_TOPIC_FALLBACK_NAME` in `zerver/models/messages.py` is `"general chat"`. It is the display name the web app and API use for an empty topic (`realm_empty_topic_display_name` in `zerver/lib/events.py`). Empty-subject email uses this name as its topic instead of the current `_("Email with no subject")`.
