# Outline UI and HTTP Contracts

## Collection and workspace controls

Use Outline's authenticated RPC envelopes, schema validation, canonical collection IDs, policies and presenters. These are proposed RPC procedure names.

| Procedure | Input and result | Access |
|---|---|---|
| `gitLinks.test` | Collection, provider, HTTPS URL, branch, folder, direction and optional candidate credentials. Returns success/failure, optional upstream status and bounded safe diagnostic fields. | Active collection manager |
| `gitLinks.create` | Validated connection fields; returns safe link projection and initial run ID after durable acceptance. Revalidate server-side. | Active collection manager |
| `gitLinks.update` | Collection/link, expected generation, and branch/folder/direction and/or replacement credential. Returns updated projection and reconciliation ID when needed. | Active collection manager |
| `gitLinks.status` | Collection and optional run pagination cursor. Returns repository URL, branch, last successful commit/time, safe last error and recent run summaries. Manager projection adds owner, configuration and sanitized diagnostics. | Collection reader or manager |
| `gitLinks.webhookSetup` | Link and optional explicit rotation; returns provider instructions, callback URL and hook credential. Never include in general status or share responses. | Active collection manager |
| `gitLinks.retry`, `gitLinks.takeOver`, `gitLinks.unlink` | Expected link generation. Retry accepts work from current verified head. Takeover tests the connection before transfer. Unlink retains documents. | Active collection manager |

Settings → Features exposes the existing workspace preference mechanism to admins. Collection → Settings → Git provides inline test status, initial progress, ownership and lifecycle controls. The collection header and authorized public share use the same safe status and Open in Git projection. Public status resolves through the share authorization path and excludes manager fields. A two-way conflict notice links to the safe conflict path. Read-only sync allows reading and commenting.

## Push intake

`POST /webhooks/git/:linkId` takes the configured provider's bounded raw push body and authentication headers. Route by the stored provider and authenticate before accepting work. A valid relevant delivery returns accepted after durable recording. Duplicate or authenticated irrelevant events return a successful acknowledgment. Malformed and unauthenticated requests receive safe errors. Return a retryable error if durable acceptance fails. No handler applies documents from the payload.
