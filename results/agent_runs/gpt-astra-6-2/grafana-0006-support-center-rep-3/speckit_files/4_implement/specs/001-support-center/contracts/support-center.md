# Proposed Support Center interfaces

## Routes and authorization

The existing server base is `/api/support-bundles`. Add an org base `/api/org/support-bundles` which always derives org ID from the active identity. For both bases use these relative routes. The server collection lists all scopes and creates at instance scope. Instance operations require instance authority, including explicitly delegated instance reader rights. An org role never provides that authority. The org collection restricts every lookup and mutation to its org.

| Method and suffix | Input and result |
| --- | --- |
| GET / and GET /collectors | Metadata newest first, including scope, orgId, creator, state, size, expiry, share status. Catalog includes mandatory, default, available and scope flags. |
| POST / | Accept existing collectors array plus optional connectivity object with source selections and endpoints. Missing selection uses defaults, empty collectors selects only mandatory. Missing source selection means all eligible; empty array means none. Return 201 with pending UID and metadata. |
| GET /{uid} and DELETE /{uid} | Preserve archive attachment path and existing successful delete response. Delete invalidates every grant and member request. Use persisted encryption state for attachment name. |
| GET /{uid}/manifest and GET /{uid}/files?path=… | Finished, inspectable archive only. Manifest lists exact normalized member names and sizes. File read requires exact membership; stream inert content with nosniff. |
| GET or POST /{uid}/shares | Require share authority. List metadata only. Create takes optional label, returns ID, metadata and one-time URL. Return conflict at three active links or for ineligible state. |
| DELETE /{uid}/shares/{id} | Revoke this grant in the authorized parent transaction. |
| POST /recipes/verify and POST /recipes/apply | Both take the full signed envelope. Verify returns publisher and plain-language step preview without mutation. Apply repeats all checks and requires create authority plus authority for each effect. Return run UID. |
| GET /runs/{id}, POST /runs/{id}/stop and POST /runs/{id}/reveal | Read scope-bound status, per-step deadlines and result identifiers. Stop requires creation authority. Reveal requires the applying identity and current share authority, returns URL once. |
| GET and POST /publishers, DELETE /publishers/{keyId} | Org base manages org keys with publisher authority. Return type and display name. Instance keys come from configuration. |

Use malformed/invalid request (400), insufficient action (403), absent or out-of-scope resource (404), conflicting state (409). Reject injection of scope/org fields. Preserve existing off-flag handlers and responses. Master switch gates all routes. With org bundles disabled omit org routes/grants. With sharing disabled deny issuance, reveal and every anonymous request immediately.

## Anonymous access and viewer

Serve `/support/shared/<token>` without requiring anonymous Grafana org access. Provide manifest, member and download routes below that path. Resolve the token digest, active parent, link expiry/revocation, configuration and encryption for every request. Invalid links return the same unavailable response. Use no-store, no-referrer, token masking in access logs/traces, no third-party assets and attachment downloads. Increment link statistics on successful full archive streaming only. Metadata and member reads do not count.

Both authenticated and anonymous viewers list archived files. Render JSON/logs as escaped text. Render HAR as a request list with details; Copy as cURL shell-quotes only sanitized method, URL and eligible headers/body from the selected entry. No live refetch. The summary reads connectivity/summary.json. Show unavailable fields explicitly. Encrypted and historical archives lacking safe manifests expose authorized downloads only.

## Archive

Keep .tar.gz and configured .tar.gz.age. Include basic.json with collecting replica and a server log excerpt even when empty. Preserve optional collector filenames and shapes. Store connectivity/<datasource-uid>.har for org bundles; qualify by org directory for instance captures with colliding identities. Store additional endpoints together in connectivity/endpoints.har. Summary rows identify org, target and HAR member, pass/fail, HTTP status, DNS, resolved IP, latency and certificate expiry. Record individual exchanges with method, sanitized URL, allowed headers, status, timings, available certificate chain and sanitized text response prefix. Diagnostic extensions may mark missing, omitted or truncated fields. Never expose raw capture buffers.

## Signed recipe envelope

Use a JSON object with recipe and signature fields. Signature is base64 Ed25519 over RFC 8785 canonical UTF-8 of recipe. Recipe contains id, title, keyId, expiresAt (UTC timestamp) and ordered steps. Step type log_level takes logger, level and minutes (1–1440); endpoint takes url; collector takes collector UID; bundle takes afterMinutes (nonnegative integer), collectors and share. Admit one bundle step per scheduled run. Validate finite representable deadlines, known fields/types, eligible named loggers/levels, org confinement, endpoint limits and sharing availability before Apply. Reject at now >= expiresAt. The bundle uses the union of endpoint and collector steps, listed and mandatory collectors. Normalize configured and submitted publisher keys to raw 32-byte Ed25519 public keys before fingerprinting. Show verified publisher, proposed scope, countdown and resulting bundle on the applicable Support page.
