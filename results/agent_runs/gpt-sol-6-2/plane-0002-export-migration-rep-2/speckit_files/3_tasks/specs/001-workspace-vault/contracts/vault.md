# Workspace Vault contracts

## Authenticated application API

Use the existing authenticated app API prefix with a workspace-relative base `/workspaces/{slug}/vault`. Use opaque UUIDs and workspace-filtered lookups. Return a stable sanitized error code, display detail and job ID when applicable. Cross-workspace resource IDs should resolve as missing.

| Operation under base | Request and result | Authorization and errors |
|---|---|---|
| POST /exports/ | Accept manual job; 202 with job ID and queued status | Workspace admin; 409 if active slot is held |
| GET /jobs/ and GET /jobs/{id}/ | Paginated workspace history or summary with kind, state, progress, timestamps, expiry and sanitized failure/delivery summaries | Restrict to current workspace members with applicable job access; configuration, approvals and detailed import outcomes require admin capabilities |
| POST /jobs/{id}/download-grants/ | Issue or renew a ten-minute session-bound grant with expiry and an application download path | Current membership and download capability; 409 if unfinished, 410 if expired |
| GET /jobs/{id}/download/ | Stream `.plane` ciphertext with Content-Disposition, Content-Length, Accept-Ranges and strong ETag; consistent Range returns 206 with Content-Range, invalid ranges return 416 | Requires current actor-bound grant and live authorization on each request; honor If-Range and prevent shared cache storage |
| GET/PUT /backup-schedule/ | Read or update UTC recurrence, retention, enabled state, and optional destination ID | Workspace backup admin |
| GET/POST /destinations/ and PATCH /destinations/{id}/ | List redacted configurations, create or update endpoint and write-only credentials | Workspace backup admin; reject disallowed destinations |
| POST /jobs/{id}/delivery-retries/ | 202 with new attempt ID | Workspace backup admin; 409 if already in flight, 410 after archive expiry |
| POST /imports/ | Admit migration with bound upload reference or approved HTTPS URL; return 202 and job ID | Target settings/admin capability before creating an upload slot, processing bytes or fetching; URL quota returns 429 and Retry-After |
| GET /imports/{id}/access-proposal/ and POST /imports/{id}/approval/ | Read versioned proposal and submit revision and selected assignments, including empty selection | Target admin; 409 for stale revision |

Clone uses creator-scoped upload, import, status, review and approval at `/vault/clones/` under the authenticated app prefix, with the initiating operator as the only pre-publication reviewer and workspace creation policy checked at admission and publication. Completed clone status includes the new workspace reference. For both restore modes, a bounded app-authorized upload slot is private, single-use and bound to operator and target scope; upload finalization and import admission verify that binding.

## Archive and delivery interoperability

- A `.plane` file contains a versioned envelope, authenticated source identity, manifest, transform definitions, typed record streams and binary attachments. The manifest declares entry type, relative path, covered size and digest, record schema and compatibility versions. Require exact entry coverage, including zero duplicate or extra entries, and verify the terminal commitment before processing. Runtime release documentation publishes the canonical wire schema, algorithms, chunk framing and test vectors alongside supported producer and consumer versions and processing limits.
- The transform contract is ordered declarative operations for enum maps, field renames, bounded numeric ordering, formatting, record-local lookups and approved slug, timestamp and ID helpers. Archive-defined helpers are bounded compositions of those operations. Field masks exclude authorization and storage destinations.
- Bucket adapters write one encrypted object at a destination-scoped archive key. HTTPS delivery uses authenticated PUT of ciphertext with stable delivery ID, length and digest; only a complete 2xx response counts as success. No automatic credential forwarding on redirects. URL restore uses bounded HTTPS GET through the same transfer policy.
- Completion audit payload contains event ID, job ID, workspace ID, actor where applicable, timestamp, event type and outcome. Audit dispatch is retried independently of job outcome.
