# Vault data model

| Entity | Fields and relationships | Rules |
| --- | --- | --- |
| Job | UUID, mode, source or target workspace, requesting actor or scheduler, state, stage, counters, safe failure code, attempt fence, lease expiry and timestamps | Partial unique constraint on workspace for nonterminal manual exports. Scheduled jobs use a separate occurrence constraint. Existing-target URL jobs have a separate active slot and rolling-hour start ledger. |
| Archive and recovery point | UUID, producing job, owner workspace, format and schema versions, encrypted object reference, byte count, ciphertext digest, snapshot timestamp, expiry, wrapped data key and workspace key version | One finalized archive per job. Default 30-day expiry for scheduled and manual copies. Persist scheduled retention at creation. Internal storage references and key material stay outside API and audit representations. |
| Backup schedule | Workspace, enabled, local nightly time, IANA time zone, retention, next UTC due time, optional destination | One schedule per workspace. Default UTC and 30 days. Unique schedule plus UTC due instant identifies an occurrence. Edits affect future occurrences. |
| Destination and delivery | Workspace, provider, bucket or URL and prefix, secret reference, egress policy reference. Delivery references archive and frozen destination revision, state, attempt count and sanitized outcome. | Restrict secrets and outbound writes to the approved destination. Stable object keys per recovery point. Delivery failures do not change archive readiness or expiry. |
| Download lease | Opaque handle digest, archive, workspace, actor, issued and expiry times | Maximum 10 minutes. Current session and workspace admin required on every request and throughout streaming. Renew only for ready and unexpired archives. |
| Import staging and preview | Job, archive integrity result, mode, target or intended clone, stable ID map, staged asset inventory, identity resolutions, role and grant diffs, revision and approval actor/time | Canonical typed records and references. Normalize paths and enforce ownership, record uniqueness, valid relationship targets and approved version transforms. Changes invalidate approval. |
| Audit and key authorization | Audit event ID, job/workspace, actor if applicable, action, timestamp, outcome and safe transfer metadata. Key grant references archive, workspace, recipient fingerprint, approver, expiry and usage status. | Persist export completion with an outbox entry. Use stable delivery event IDs. Exclude credentials, key grants, endpoint query strings and storage locators from event payloads. |
 
## State transitions

- Export or backup moves from queued to running and finalizing, then ready or failed. Cancellation or stale lease recovery releases the manual slot with a fenced terminal transition or safe retry. Only the current attempt can finalize.
- Ready archives become inaccessible at expiry. Cleanup retries managed object deletion until confirmed. Customer copies follow customer retention.
- Delivery moves from pending to delivering, then delivered or failed, with retry scheduling independent of archive state.
- Import moves from queued through ingest and validation to awaiting approval, then publishing and completed. Failure or cancellation leaves staging private and schedules cleanup. Commit records the result and final job state together so a lost worker acknowledgement can return the committed result.
- Clone remaps all portable IDs and references, creates the workspace and gives the operator admin in the publication transaction. Migration preserves portable IDs, checks collisions against destination and globally unique tables, and maps instance-owned users, workspace references and storage to the target.
