# Phase 0 research

## Archive evidence and preview

**Decision** — Reuse the upload limit semantics in `zerver/views/tusd.py` (zero disables uploads, None removes the cap). Bind completed uploads to the realm and initiator. For links use HTTPS byte ranges, validate 206 and Content-Range, read ZIP64 directory and selected metadata with bounded decompression. Fingerprint canonical entry paths, sizes, checksums, metadata digest and length independently of signed query strings. Require a stable strong object validator across reads and renewals or a trusted provider content digest. Verify every streamed entry and the reviewed metadata before writes.

**Rationale** — A URL expires and a directory checksum alone cannot prove byte identity. A partial preview relies on the store's immutable version guarantee. Missing proof, ignored ranges, corrupt entries, unsafe paths or inconsistent versions must stop processing. Offer a fresh review for replacements.

**Alternatives considered** — A setup download violates FR-03. Slack dated JSON sizes allow message estimates, but embedded file references and Mattermost's single JSONL stream may require a separately readable summary inside the archive. Require indexed metadata when necessary for linked previews, explaining how to use an upload instead. Stream uploaded records to derive missing summaries. Never display missing values as zero.

## Conversion boundary

**Decision** — Extract pure readers from `zerver/data_import/{slack,mattermost,microsoft_teams}.py` behind typed iterators. Preserve source IDs before flattening. Reuse Slack's create_topic_name_for_message and parent links for Slack and Mattermost chains. For Teams retain channel display names as thread topics inside each source channel's destination. Use the specified fallback for standalone posts.

**Rationale** — Teams currently groups channels under a team stream. FR-15–18 require independent channel matching, exclusion and privacy. Reject colliding destinations across teams. Mattermost's flattened replies lose ancestry.

**Alternatives considered** — Running `zerver/lib/import_realm.py` against live tables assumes new-realm initialization and cannot enforce per-job mappings. Keep existing command behavior and fixtures intact.

## Live history

**Decision** — Sort by original date and ID with indexed keyset pagination. Use existing IDs as identity and synchronization cursors. Insert read history in batches outside live delivery.

**Rationale** — `zerver/lib/narrow.py`, `zerver/lib/topic.py` and `web/src/message_list_data.ts` use ID order or maxima. Correct timestamps alone leave wrong page boundaries and recent conversations.

**Alternatives considered** — Renumbering breaks links and concurrent clients. Client-only sorting misses records outside the fetched page.

## Execution and trust

**Decision** — PostgreSQL owns scheduling, checkpoints and two installation-wide slots. RabbitMQ delivers job IDs. Use supervised dedicated workers and a periodic due-job scan. Stage privately on disk or object storage and use existing upload backends for final files.

**Rationale** — Queue redelivery and simultaneous schedulers require transactional claims. Isolate lengthy conversions from routine deferred work. Keep secret material out of queue payloads.

**Alternatives considered** — Process-local semaphores multiply capacity across workers. A single transaction for millions of messages stalls recovery and retains locks. Unrestricted network access would expose internal services. Use installation-approved private destinations and scoped provider authentication as described in the contract.
