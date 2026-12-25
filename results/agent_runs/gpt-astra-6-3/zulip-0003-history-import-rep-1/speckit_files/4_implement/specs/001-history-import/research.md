# Phase 0 decisions

## Import boundary

**Decision** — Share pure parsing, topic and formatting helpers from `zerver/data_import/{slack,mattermost,microsoft_teams}.py` and `import_util.py`. Introduce source adapters yielding stable source IDs and bounded batches. Follow `zerver/views/realm_export.py` and `web/src/settings_exports.ts` for settings operations and listing.

**Rationale** — `zerver/lib/import_realm.py` targets new realms. Its ID allocation and initial state assumptions cannot govern a live merge. Ordinary send actions also generate unwanted delivery effects.

**Alternatives considered** — Restoring a second realm then copying rows duplicates storage and complicates authorization. Replaying sends loses historical semantics.

## Remote review and identity

**Decision** — Use bounded HTTPS byte ranges with verified 206 and Content-Range for ZIP/ZIP64 directory, selected metadata and ordered Mattermost metadata prefix. Slack uses the bot-authorized workspace directory, Teams uses Graph tenant scope. Mattermost import.jsonl or export.json can interleave posts and metadata. For layouts without independently readable metadata or required counts/dates, provide a local packaging helper producing one indexed archive with per-channel summaries and payload digests. Explain repacking in setup. Uploaded inputs can be scanned locally.

**Rationale** — This is an explicit compatibility assumption for linked exports. A compressed mixed stream cannot guarantee metadata-only reads. Estimate Slack volume using daily uncompressed sizes divided by calibrated bytes per message. Aggregate indexed summaries for other layouts and deduplicate file references.

**Alternatives considered** — Reject silent full downloads and CRC-only identity. Pin an immutable provider version or trusted SHA-256, otherwise require the indexed package with a hashed manifest covering every entry. Bind review to that identity and workspace. Check all bytes against it in private execution staging before writes. A changed locator without proof requires new review.

## Ordering and delivery

**Decision** — Add chronological retrieval negotiated by clients and enable it throughout the updated web app. Resolve authorized anchor IDs to (date_sent, id), use exclusive tuple boundaries in both directions and retain IDs for links, event cursors and legacy clients.

**Rationale** — `zerver/lib/narrow.py` windows, `zerver/lib/topic.py` and `zerver/lib/message.py` latest IDs and `web/src/message_list_data.ts` sorting can each undo correct storage order. Legacy clients retain ID ordering until upgraded.

**Alternatives considered** — Renumbering live messages would invalidate references. Sorting a fetched page alone loses cross-page context.

## Execution

**Decision** — PostgreSQL owns decisions, two server-wide slots and durable progress. RabbitMQ wakes workers. Recheck authority and material differences under locks. Use encrypted private staging with operator-managed keys and bounded file concurrency.

**Rationale** — Queue redelivery and multiple worker hosts must share one source of truth. A fresh preview after material drift preserves informed consent.

**Alternatives considered** — Process-local locks cannot enforce global capacity. A single transaction spanning remote I/O would delay live traffic and make recovery expensive.
