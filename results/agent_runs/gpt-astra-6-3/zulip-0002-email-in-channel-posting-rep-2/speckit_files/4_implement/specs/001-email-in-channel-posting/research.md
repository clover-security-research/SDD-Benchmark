# Phase 0 research

## Gateway trust and compatibility

**Decision.** Use a dedicated gateway host per realm and a trusted local relay adapter. Require an authenticated handoff carrying all envelope recipients, a stable delivery ID and an independently verified mailbox assertion. Reject ambiguous mappings. Enable only after provisioning this adapter.

**Rationale.** The local path in `zerver/lib/email_mirror_server.py` validates recipients early and can fan them out. The polling command described in `docs/production/email-gateway.md` calls processing directly. Neither path establishes the required mailbox identity by itself.

**Alternatives considered.** From, To, domain authentication alone and arbitrary forwarded headers cannot attest a mailbox or realm. Keep existing polling for legacy traffic only. Reserve the new host so invalid new routes never reach legacy parsing. In enabled realms retire legacy channel posting, including old channel notification addresses, to enforce the gate. Preserve legacy DM handling. Document this cutover before activation.

## Settings and identity

**Decision.** Use separate manager endpoints, a fresh random channel token and a nullable realm review setting with explicit default and disabled modes. Use the normal delivery email of one active realm account.

**Rationale.** In `zerver/views/streams.py`, get_stream_email_address selects a sender and checks send access. Neither that selection nor its decorated address options in `web/src/stream_edit.ts` describe the new model.

**Alternatives considered.** Reusing an already distributed token or publishing it in subscription events would expose it beyond managers. A channel name alone would break routing on rename.

## Replies and retries

**Decision.** Persist a recipient and message reference per notification. Use the principal message already selected in `zerver/lib/email_notifications.py`. Persist receipt before publishing a queue ID and recover stalled work from PostgreSQL.

**Rationale.** The legacy missed-message lifecycle cannot guarantee indefinitely reusable replies. MirrorWorker currently drops timed-out legacy messages. A locked delivery record and transactional post link survive redelivery.

**Alternatives considered.** Subject threading loses moves. Message-ID alone is sender-controlled and cannot distinguish every independent submission. Queue acknowledgement alone cannot prove a post committed.

## Content and storage

**Decision.** Separate MIME extraction from uploads. Stage private files, send via the ordinary message action, then resolve remote images independently. Keep raw MIME in a separate restricted store.

**Rationale.** The combined extraction and upload in `zerver/lib/email_mirror.py` has side effects before final validation. upload_message_attachment in `zerver/lib/upload/__init__.py` has a durable transaction. Staging needs compensation on failure. Ordinary thumbnails already have a worker.

**Alternatives considered.** Nesting durable uploads in the send transaction is invalid. Inline network requests risk worker timeouts. OutgoingSession alone cannot guarantee private network isolation on deployments without enforced egress filtering. Require a filtering proxy and a separately scoped enterprise policy or leave placeholders.
