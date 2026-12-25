# Implementation Plan: Email-In Channel Posting

**Branch**: `001-email-in-channel-posting` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-email-in-channel-posting/spec.md`

## Summary

Extend Zulip's existing email mirror (`zerver/lib/email_mirror*.py`, the `email_mirror` queue worker, and the `email_server` SMTP ingress) so that:

1. Channel inbound addresses are shown to authorized users, can be enabled per channel, and can be rotated (FR-001–FR-006).
2. Inbound mail is posted **as the authenticated sender** instead of the gateway bot, and only when a receiving-side sender-authentication result passes (FR-007–FR-011). This replaces today's behavior of posting as `EMAIL_GATEWAY_BOT`.
3. Every channel notification carries a per-notification, server-resolved reply address, and replies are accepted only from the issuing account (FR-017–FR-022).
4. Bodies, attachments, `cid:` images, and remote images are carried through the existing upload and thumbnail pipelines, with a restricted, credential-free remote fetcher run in a background worker (FR-023–FR-030).
5. Size, rate, loop, bounce, catch-all, and audit requirements are enforced (FR-031–FR-039), with a 7-day raw-mail retention and server-level rollout switches (FR-040).

The approach keeps the existing channel-token model and queue-based architecture, and changes attribution, reply handling, content handling, and limits as the spec requires.

## Technical Context

**Language/Version**: Python (Django backend) and TypeScript (admin settings UI), the versions already pinned by the repo. The exact Python version was not checked in this step.

**Primary Dependencies**: Django ORM; existing `zerver.lib.email_mirror` / `email_mirror_helpers` / `email_mirror_server` (SMTP ingress built on the `MessageHandler`/`Session`/`Envelope` API); `zerver.worker` queue workers (RabbitMQ); `zerver.lib.upload` (attachment storage); `zerver.lib.thumbnail` (thumbnailing, libvips per `docs/subsystems/thumbnailing.md`). The mirror's existing HTML-to-Markdown path (`extract_html_body`, `construct_zulip_body`) is reused; its exact converter is to be confirmed during implementation. **No DKIM/DMARC library is currently a dependency** (checked: no `dkim`/`dmarc`/`authres` matches in `requirements/`, `tools/`, `pyproject.toml`). See research.md, Decision 1.

**Storage**: PostgreSQL. Changes to `ChannelEmailAddress` (`zerver/models/streams.py`), `MissedMessageEmailAddress` (`zerver/models/scheduled_jobs.py`), and a new table for inbound-email audit / raw-mail retention. Realm and server settings through the existing `RealmAuditLog` and `zproject/default_settings.py` mechanisms.

**Testing**: Django test runner via `./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_email_notifications zerver.tests.test_message_notification_emails`; new and extended tests in the same modules plus `zerver/tests/test_upload.py`-style coverage for attachment paths; `zerver/tests/test_thumbnail.py` for remote image fetch rules; node tests (`./tools/test-js-with-node`) for the admin settings UI; `./tools/lint` and `./tools/run-mypy` before each commit; visual check via the `visual-test` skill for the channel settings UI.

**Target Platform**: Linux servers: Zulip Cloud (first, behind feature flag, design-partner realms) and self-hosted Zulip 15.0 (FR-040).

**Project Type**: Web application (Django server + web app frontend) with an SMTP ingress daemon and background workers. Same repository layout as the rest of Zulip.

**Performance Goals**: Accepted emails reach the channel within 2 minutes (SC-001). SMTP RCPT-time checks must not block on remote fetches (FR-030). Remote image fetches are bounded by a per-fetch time limit and a per-message count limit (FR-028).

**Constraints**:
- Sender attribution requires a passing authentication result (FR-007). Failing or missing results produce no post and no bounce to the claimed address (FR-008).
- Remote fetches must not reach loopback, link-local, or private addresses unless allowlisted by a server administrator (FR-027, A10). The fetcher must resolve DNS once, check the resolved address, and connect to that address (to avoid DNS rebinding).
- Raw inbound email is retained for 7 days and visible only to server administrators (FR-039).
- Reply tokens are random, server-resolved, and never encode user, message, or topic (FR-018).

**Scale/Scope**: Per-realm inbound volume bounded by a default of 20 accepted messages per sender per hour (FR-032) plus the existing per-realm mirror rate limit. Remote images per message are capped (default proposed: 20) to bound worker time.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template. It has no ratified principles, so there are no constitution gates to evaluate. As the de facto governing rules, this plan applies `AGENTS.md` and `.claude/rules/*` (commit discipline, tests with each change, double-entry API changelog for `zerver/openapi/zulip.yaml`, help-center updates for user-facing changes, security-sensitive work flagged for discussion, and no N+1 queries).

Gate evaluation against AGENTS.md:

| Gate | Status | Notes |
|---|---|---|
| Security-sensitive code flagged for discussion (AGENTS.md "When to Pause") | Flagged, not blocking | Sender authentication, remote fetching, and reply tokens are security-sensitive. The spec already marks A1 and A10 for Security review. Implementation proceeds with the decisions below; the review is a merge prerequisite. |
| Schema migrations (AGENTS.md; `docs/subsystems/schema-migrations.md`) | Required | Changes to `ChannelEmailAddress`, `MissedMessageEmailAddress`, and a new audit table. Migration plan is in data-model.md. |
| API change compatibility (`docs/processes/api-design.md`) | Required | Channel settings API gains inbound-address fields and an email-in toggle. Additive only. Documented in zulip.yaml with changelog. |
| Behavior change across several subsystems (AGENTS.md "When to Pause") | Flagged | Mirror, notifications, uploads, thumbnails, and channel settings all change. This is inherent to the spec. Commit plan keeps each subsystem in its own commits. |
| Mandatory tests and lint per commit | Will comply | See Phase 1 and quickstart.md. |

**Result**: PASS with flags. No unjustified violations. Complexity Tracking is empty, except for the justified exception below.

## Project Structure

### Documentation (this feature)

```text
specs/001-email-in-channel-posting/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── inbound-address-format.md
│   ├── sender-authentication.md
│   ├── bounce-reasons.md
│   └── channel-email-settings-api.md
├── checklists/
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Existing files this feature changes (verified to exist):

```text
zerver/lib/email_mirror.py            # process_message, process_stream_message, process_missed_message,
                                      # validate_to_address, extract_and_upload_attachments, construct_zulip_body
zerver/lib/email_mirror_helpers.py    # get_channel_email_token, encode_email_address, decode_email_address
zerver/lib/email_mirror_server.py     # ZulipMessageHandler.handle_RCPT / handle_message (SMTP ingress)
zerver/worker/email_mirror.py         # MirrorWorker (queue "email_mirror")
zerver/models/streams.py              # ChannelEmailAddress
zerver/models/scheduled_jobs.py       # MissedMessageEmailAddress
zerver/lib/email_notifications.py     # create_missed_message_address call site; Reply-To on channel notifications
zerver/lib/thumbnail.py               # rewrite_thumbnailed_images, manifest_and_get_user_upload_previews
zerver/lib/upload/__init__.py         # upload_message_attachment (size limit)
zerver/views/streams.py               # get_stream_email_address (channel email address API, line ~1485)
zerver/management/commands/email_mirror.py, email_server.py, send_to_email_mirror.py
zproject/default_settings.py          # EMAIL_GATEWAY_* settings; new EMAIL_IN_* settings
zproject/computed_settings.py         # RATE_LIMITING_MIRROR_REALM_RULES; log paths
zerver/openapi/zulip.yaml             # channel settings API fields (double-entry changelog)
docs/subsystems/email.md, docs/production/email-gateway.md
starlight_help/src/content/docs/       # help-center article on sending email to channels (user-facing change)
```

New files (proposed):

```text
zerver/lib/email_inbound_auth.py      # Authentication-Results parsing and pass/fail decision
zerver/lib/email_remote_images.py     # Restricted remote-image fetcher (no credentials, redirect/size/time limits, IP checks)
zerver/lib/email_inbound_audit.py     # Audit logging + raw-mail retention helpers
zerver/worker/email_remote_images.py  # Background worker: fetch, store, thumbnail remote images (queue "email_mirror_remote_images")
zerver/migrations/XXXX_email_in_*.py  # Schema migrations (see data-model.md)
zerver/tests/test_email_inbound_auth.py
zerver/tests/test_email_remote_images.py
```

**Structure Decision**: Use the existing mirror modules rather than a new package. The feature is a change to the mirror's behavior, not a new subsystem. Sender authentication, remote fetching, and audit go in new single-purpose modules so each is easy to review and to test in isolation. Remote fetching is a worker because FR-030 forbids it on the SMTP path.

## Design Decisions (summary; details in research.md)

1. **Sender authentication**: Read the `Authentication-Results` header added by the receiving MTA. Trust only an allowlisted `authserv-id` configured by the server administrator, and only from the mail path that terminates at Zulip's ingress. Zulip does not verify DKIM or DMARC itself in this version. This is the most security-sensitive decision and is flagged for Security review (A1).
2. **Attribution**: Post as the matched active human user in the owning realm (FR-009–FR-011). Retire the gateway-bot attribution path for channel email.
3. **Reply tokens**: Reuse `MissedMessageEmailAddress` with a per-notification random token, extended to cover channel notifications and to record the issuing user (already present). Remove any expiry. Enforce a `From` account match at processing time (FR-020).
4. **Remote images**: Fetch in the `email_mirror_remote_images` worker, after the message is posted with a placeholder. Store via the existing upload pipeline. Re-render via `rewrite_thumbnailed_images`. Block private, loopback, and link-local addresses unless allowlisted.
5. **Attachment limit**: Reuse `upload_message_attachment` and the realm's upload limit. Oversize mail is rejected whole, before any post (FR-031).
6. **Audit and retention**: Write one audit row per inbound outcome (FR-038). Store raw mail in a 7-day retention store deleted by a scheduled job (FR-039).
7. **Rollout**: Two switches. `EMAIL_IN_ENABLED` master switch (FR-006) and per-channel `email_in_enabled` (FR-004). Default off.

## Commit Plan (for tasks.md; each commit passes lint and tests)

1. Prep: extract the current mirror helper logic to isolate pure functions (no behavior change). Only if needed for review.
2. Schema: add per-channel enable flag and token rotation support to `ChannelEmailAddress`; migration; tests.
3. Address format: switch channel inbound address to `channel+<channel_id>+<token>@<gateway_host>` (FR-001); update `encode_email_address` callers; tests.
4. Visibility: show address to subscribers and admins only for private channels (FR-002, FR-003); API and tests.
5. Sender authentication: `email_inbound_auth.py` plus SMTP ingress wiring; reject without bounce on fail (FR-007, FR-008); tests.
6. Attribution: post as matched user, not gateway bot (FR-009–FR-012); tests including bot/deactivated/multi-match.
7. Bounces and audit: bounce module, quoting rules, channel-name redaction (FR-034, FR-035, FR-038); tests.
8. Limits and loop prevention: size, rate, multi-channel, auto-submitted filtering (FR-015, FR-016, FR-031–FR-033); tests.
9. Topic derivation: prefix stripping and default topic (FR-014); tests.
10. Reply addresses on all channel notifications (FR-017–FR-019); tests.
11. Reply authorization by issuing account, access checks (FR-020, FR-021, FR-022); tests.
12. Content: HTML and plaintext to Markdown with quotes kept (FR-023); tests.
13. Attachments: upload-pipeline reuse, size checks (FR-024, FR-031); tests.
14. `cid:` inline images (FR-025); tests.
15. Remote images: restricted fetcher and worker (FR-026–FR-030); tests including SSRF cases.
16. Catch-all channel (FR-036, FR-037); tests.
17. Admin UI: enable toggle, copy address, replace token (FR-004, FR-005); node tests and visual test.
18. Retention job and admin-only raw-mail view (FR-039).
19. Docs: API changelog and zulip.yaml; help center; `docs/subsystems/email.md`; production docs for `EMAIL_IN_*` settings.

Each user-facing commit also gets its help-center update, per `docs/documentation/helpcenter.md`.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New queue worker (`email_mirror_remote_images`) | FR-030 requires remote fetches to run off the SMTP accept path | Fetching inline blocks SMTP sessions and violates FR-030 |
| New raw-mail retention store | FR-039 requires 7-day retention with admin-only visibility | Logs alone cannot reproduce a failed parse |

These are the only additions beyond the existing structure. Both are required by the spec.

## Open risks (to be confirmed by Security and the Email & Notifications WG)

- The trusted `authserv-id` model depends on the operator's MTA setup. Zulip Cloud and self-hosted deployments need documentation and a safe default (off).
- Remote-image SSRF defenses need DNS-pinned connection handling; this is easy to get wrong (see quickstart validation scenario for SC-007).
- Reply-token permanence (FR-019) has no existing cleanup path to remove. Verify with a `git grep` during implementation that no scheduled job deletes `MissedMessageEmailAddress` rows.
