# Research — Message Review

## Intake and delivery

**Decision** — Insert review after `check_send_message` / `check_message` in the normal intake flow. Rebuild the send request from the latest locked revision and original sender at approval, preserve its stored timestamp, and call `do_send_messages` in the resolution transaction. Recalculate mentions, alert words, recipients and notification settings at delivery. Use current message ID ordering for delivered history and the original timestamp for display.

**Rationale** — `zerver/views/message_send.py` and `zerver/actions/message_send.py` separate validation from writes and fan-out. Pending data outside `Message` and `UserMessage` stays outside normal feeds, search, counts and digests. `docs/subsystems/sending-messages.md` describes that pipeline.

**Alternatives considered** — A visibility flag on ordinary messages would require changing every reader. Delivering by impersonation or sending a copy would compromise attribution or duplicate delivery.

## Attachments

**Decision** — Persist protected references for retained revisions and enforce live item ACLs through a scoped media route. Track held references in unclaimed-upload cleanup. A pending reference grants access only through the review scope, while independently delivered references continue to grant their ordinary access.

**Rationale** — `zerver/lib/attachments.py` and `zerver/views/upload.py` handle media authorization independently of the feed. Review must also cover preview and thumbnail access. Keep attachment capabilities revocable through authenticated serving or short-lived, appropriately scoped access without shared caching.

**Alternatives considered** — Ordinary message attachment claims would create a delivery dependency. Long-lived storage URLs would outlive hand-offs and decisions.

## Membership and concurrency

**Decision** — Inherit channel administrators dynamically through a nullable reviewer override. An eligible reviewer is an active same-realm user who can currently review at least one active channel. Channel queue access additionally requires that channel's effective reviewer permission and ordinary channel access, except during an item hand-off. Serialize configuration, relevant eligibility mutations and the last-reviewer check. Reject administrative mutations that would leave active review with nobody eligible. On unavoidable eligibility loss, suspend affected policies and block affected sends that would require review until administrators restore a group. Existing items remain pending and expiry continues.

**Rationale** — Use group settings and recursive membership in `zerver/models/streams.py` and `zerver/lib/user_groups.py`, and waiting-period rules in `zerver/models/users.py`. Item-level locking resolves competing mutations. A fresh decision check and independent version counter prevent stale content approval.

**Alternatives considered** — Copying the admin group freezes inheritance. Caching a reviewer list as authority leaves gaps after membership changes. Granting delegates channel membership widens access.

## API compatibility and live state

**Decision** — Negotiate held-send support on send, and separately advertise review and event support at feature-level discovery. A legacy client that would create a hold receives an explicit upgrade-required error and creates no hold. Immediate delivery keeps the established response. Use content-free user-targeted events, authorized refetch and a reconnect snapshot.

**Rationale** — Existing send callers expect a delivered integer ID. `api_docs/real-time-events.md`, `zerver/lib/events.py` and `web/src/scheduled_messages.ts` provide precedents for registration and private state. Invalidations keep held bodies out of queued payloads after authorization loss.

**Alternatives considered** — Returning held IDs via the existing ID field breaks callers. Including complete revisions in events keeps private copies in queues after revocation.

## Asynchronous work and integration

**Decision** — Use scheduled scans for deadlines and retry eligibility, with persisted work identities and RabbitMQ dispatch on commit. Send reviewer emails as actionable waiting-item digests and push only counts/channel names. Bind email actions to a version and an intended active user; bind classifier jobs to version and selected destination.

**Rationale** — `docs/subsystems/queuing.md`, `docs/subsystems/email.md` and `docs/subsystems/notifications.md` describe existing infrastructure. Database identities allow workers to recover from duplicate jobs and restarts without duplicate state transitions. Outside services run without item locks.

**Alternatives considered** — In-request classification adds latency and availability coupling. Direct mutation by GET is incompatible with mail previews and scanners.

## Release and documentation

**Decision** — Treat mobile as a consuming project and use wire-level fixtures here. Document changes in OpenAPI and create matching fragments under `api_docs/unmerged.d/` using `tools/create-api-changelog`. Follow the repository workflow for assigning feature levels. Add help for settings, queue, sender status, email and classifier setup using existing MDX patterns. Keep the posted-message reporting articles and behavior intact.

**Rationale** — This repository contains the server and web app. `docs/processes/api-design.md` and `docs/documentation/helpcenter.md` describe the compatibility and documentation conventions. The existing moderation request workflow concerns already-posted messages. [Moderation request issue](https://github.com/zulip/zulip/issues/36492)

**Alternatives considered** — A separate moderation server introduces new consistency and deployment boundaries. Web-only rollout would leave the mobile queue requirement unmet.
