# Evidence bundle and review import

Deliver a gzip tar archive containing the Zulip realm import layout (realm.json, numbered messages shards, attachment.json, uploads and associated records and required importer metadata), plus compliance/manifest.json and compliance/history.jsonl. Version the extension as 1. Reject ordinary import of marked archives without explicit review mode.

## Selection and projection

Union live and preserved messages by original realm/message ID at the snapshot. Match any custodian as author or send-time recipient. Apply inclusive start and exclusive end to original UTC send time. Omitted bounds are open through the snapshot. Explicit channels intersect matches and exclude all DMs. Never expand through links, threads or current subscriptions.

Include original IDs, sender and recipients, client, timestamps, channel, topic, raw and rendered body, flags, reactions, available edit versions, preserved deletions and linked file contents across versions. Include custodian profiles and nonsecret preferences, minimal supporting users, recipients, channel and rendering dependencies. Use the history sidecar for versioned attribution, deleted state and relationships the native format cannot express. Exclude unrelated messages, credentials, passwords, sessions, webhook secrets, integration access and operational audit data. List exclusions explicitly.

## Inventory and validation

Manifest fields include format_version, job_id, matter, snapshot_at, filters, base_snapshot_id, snapshot_id, counts by record type, file_count, total_bytes, entries (relative path, byte length, SHA-256 for each payload except the manifest), exclusions, prior_losses, exceptions and complete. Store the manifest digest separately with the job. Compute expected IDs, relationships and file inventory from the staged source independently of serialization. Compare counts, unique IDs, referenced identities, versions and byte digests before publication. Empty matches succeed. Known losses before protection are separate from unresolved scope, missing required files or unreadable rows, which force incomplete and block every transfer. Infrastructure failure yields failed.

Baseline and standalone archives are self-contained. For increments compare normalized source records and file digests to the confirmed inventory. Emit changed and new records with required context, removed IDs by type and complete changed histories. Keep original date filters. Require the exact base snapshot for replay and reject gaps. Apply in dependency order with a durable source-to-review ID map. Reapplying an identical snapshot is a no-op.

## Review mode

Validate paths, schema and migration compatibility, checksums and references before importing into a fresh isolated realm. Reject unsafe archive entries. Remap IDs including history and file links. Preserve historical attribution and deleted status in review records. Disable imported logins, bots, outbound integrations, email and initial messages. Allow independent local reviewer access only. Compare reconstructed source IDs, relationships, settings, versions and files against the expected inventory after import. On mismatch return a nonzero result and keep the realm inaccessible. Publish a reconciliation report only after verification.
