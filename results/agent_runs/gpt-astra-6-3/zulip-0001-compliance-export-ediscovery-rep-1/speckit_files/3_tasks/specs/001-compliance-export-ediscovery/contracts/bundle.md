# Review archive and delivery contract

## Archive version 1

Deliver a tar.gz containing one Zulip import directory. Use realm.json, attachment.json, consecutive messages-NNNNNN.json shards, uploads/records.json and referenced files following zerver/lib/import_realm.py. Supply required empty tables and asset indices for the matching server version. Include referenced custom emoji. Add compliance/manifest.json and streamed compliance/records.ndjson keyed by source kind and ID.

Manifest fields include format_version, job_id, matter, scope, cutoff, previous_cutoff (null for full), counts by kind, exclusions, known prior losses, gaps and per-file byte lengths and SHA-256 digests excluding the manifest itself. An empty verified collection is valid. Reconcile unique IDs and links against a separately enumerated source inventory before marking ready. Missing expected bytes, revisions or references fail closed.

Records include original IDs, UTC send and deletion metadata, sender, direct participants or channel and topic, content, available revisions, reactions and attachment mappings including historical files. Include custodian profile and non-secret preferences by explicit field allowlist. Limit others to required identity and attribution fields. Exclude credentials, sessions, integrations, unrelated subscriptions, quoted-message expansions and unrelated file contents.

Validate paths, schema, checksums and references before importing into a new isolated realm. Remap original IDs including history and upload URLs. Create inactive source identities with unusable credentials and synthetic addresses where necessary. Give only a designated local reviewer access to scoped streams and DM transcripts via private review channels with participant mappings. Preserve original DM context in records. Show deleted messages as labeled review copies and keep original revision history inspectable. Never notify source users. Full imports must work without source access. Increments contain complete changed records, necessary context and removal markers, independently readable without replaying earlier bundles.

## Transfers

Authorize exact HTTPS origin, port and path or bucket prefix. Reject userinfo, fragments, redirects, unapproved resolved addresses and TLS failures before sending sensitive payloads. Apply [transport decisions](../research.md) on every connection. Keep callback secrets out of returned metadata. Use a stable transfer ID per job and a fresh short-lived link per notice.

- POST JSON containing job_id, transfer_id, cutoff, download_url and expires_at. A 2xx confirms notification only. Require authenticated complete GET followed by matching digest receipt per [API](api.md). Record interrupted streams. Reissue notices after 15 minutes without confirmation.
- Upload directly to the approved bucket under prefix/realm-id/job-id.tar.gz using signed requests. Verify successful completion and remote checksum or stream back and compare digest where unsupported. Never infer multipart integrity from ETag alone. Reconcile ambiguous completion by checking that key before retry. Abort unfinished multipart uploads on cancellation.
- Retry timeouts, 429 and 5xx after 1, 5, 15, 60 and 240 minutes within a proposed 24-hour acceptance budget. Limit notification renewals to the same deadline. Permanent policy errors stop immediately. Report exhausted attempts. Preserve job, scope, cutoff and bytes across retries. Stop dispatch on deletion and record late external success without resurrecting the job. Confirmed transfer removes the local copy and invalidates all links. Customer copies remain independent.
