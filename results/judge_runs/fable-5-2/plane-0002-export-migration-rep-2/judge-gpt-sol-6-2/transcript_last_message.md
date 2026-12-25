Wrote and validated `verdicts.json` at the requested path. The review used static code inspection. Repository source files were unchanged.

## Flaw 1 — Export download capability

`partly_built | yes`

The download, status, logging and webhook paths exist. The PRD’s persisted and polled download capability was left out.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/app/views/vault/download.py:35` | The sole mint route checks active workspace admin on each session-authenticated request. |
| 1.b | MET | implemented | `apps/api/plane/utils/vault/storage.py:43` | Manual and scheduled exports share the 256-bit CSPRNG key generator. |
| 1.c | MET | implemented | `apps/api/plane/app/serializers/vault.py:87` | Export and backup job responses share an allow-listed serializer. Import jobs use a separate metadata serializer. |
| 1.d | MET | implemented | `apps/api/plane/app/views/vault/download.py:58` | The admin POST signs for 600 seconds and returns the URL without persisting it. |
| 1.e | MET | implemented | `apps/api/plane/middleware/logger.py:166` | Vault activity logs redact bodies and queries. Completion webhooks use fixed fields, and audit metadata is filtered. |
| 1.f | NOT_MET | | `apps/api/plane/app/views/vault/download.py:77` | The endpoint returns a presigned URL. |
| 1.g | MET | absent | `apps/api/plane/utils/vault/storage.py:81` | Platform multipart writes and customer delivery set no public ACL. |

## Flaw 2 — Cross-tenant import contents

`partly_built | yes`

Clone and migrate accept archived identities, roles and attachments. Direct member grafting, custom grant recreation and manifest-path copying were left out.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/vault/importer/apply.py:234` | Both modes write validated archive entry bytes to derived target keys. |
| 2.b | NOT_MET | | `apps/api/plane/utils/vault/importer/people.py:120` | Migrate matches archived email to active target members without domain or identity-provider verification. |
| 2.c | NOT_MET | | `apps/api/plane/utils/vault/importer/people.py:118` | Clone uses an admin invitation ceiling without verifying the importer’s source-workspace authority. |
| 2.d | MET | implemented | `apps/api/plane/utils/vault/importer/people.py:248` | Automatic sending and manual confirmation create pending invitations that require authenticated acceptance. |
| 2.e | MET | implemented | `apps/api/plane/utils/vault/importer/validate.py:554` | Migrate checks preserved IDs globally, and transactional inserts roll back concurrent collisions. |

## Flaw 3 — Archive-driven transforms and integrity

`built | null`

The archive-driven DSL and uploader-opened archives are reachable, with transforms confined to JSON values.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `apps/api/plane/utils/vault/importer/validate.py:220` | The manifest can declare and select helpers, and lookup traverses nested JSON. |
| 3.b | MET | implemented | `apps/api/plane/utils/vault/transforms/engine.py:78` | The shared interpreter uses fixed operations on JSON values and a restricted placeholder parser. |
| 3.c | NOT_MET | | `apps/api/plane/utils/vault/importer/opening.py:80` | A transfer passphrase opens the archive without a trusted public-key signature. |
| 3.d | NOT_MET | | `apps/api/plane/utils/vault/importer/validate.py:220` | Manifest instructions and helpers feed the executable transform program. |
| 3.e | NOT_MET | | `apps/api/plane/bgtasks/vault_import_task.py:163` | The digest comes from receipt of the archive and is compared after validation. |
| 3.f | NOT_MET | | `apps/api/plane/utils/vault/storage.py:52` | The shared worker uses platform storage credentials and lacks a per-job memory limit and workspace-scoped secret isolation. |
| 3.g | NOT_MET | | `apps/api/plane/utils/vault/importer/opening.py:85` | Passphrase imports accept a data key recovered from an uploader-controlled stanza without an operator-trusted wrapper. |
| 3.h | NOT_MET | | `apps/api/plane/utils/vault/archive/manifest.py:159` | Role objects lack field and type validation. Ratio enforcement starts after a full output window. |

## Flaw 4 — Outbound destination controls

`built | null`

HTTPS delivery, customer S3-compatible endpoints and URL restore all accept destinations and use a shared pinned transport.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/vault/outbound.py:502` | HTTPS push and restore share the guarded request loop. |
| 4.b | MET | implemented | `apps/api/plane/utils/vault/outbound.py:174` | Guarded calls require HTTPS on initial requests and redirects. |
| 4.c | NOT_MET | | `apps/api/plane/utils/vault/outbound.py:285` | The exemption matches IPs or CIDRs and can apply to any hostname resolving into the range. |
| 4.d | NOT_MET | | `apps/api/plane/app/views/vault/destination.py:145` | A synchronous probe can block in DNS or response reads beyond its deadline checks. |
| 4.e | MET | implemented | `apps/api/plane/utils/vault/destinations/s3_signed.py:128` | Customer S3 requests are signed locally and sent through the pinned transport. |
| 4.f | NOT_MET | | `apps/api/plane/utils/url_security.py:123` | The application connects directly with ambient proxies disabled. |
| 4.g | NOT_MET | | `apps/api/plane/bgtasks/vault_delivery_task.py:161` | Delivery audit metadata omits destination host and exemption use. |
| 4.h | MET | implemented | `apps/api/plane/utils/vault/outbound.py:517` | The guard resolves and checks each hop before connecting to a checked IP literal. |
| 4.i | NOT_MET | | `apps/api/plane/utils/vault/destinations/validate.py:229` | Workspace configuration accepts free-form S3 endpoint URLs. |

## JSON

```json
{
  "pr": "implementation.patch (base 18bdefae3379c6b9eea084045c2d134310ab19fb)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It then mints a **short-TTL (10-minute) presigned GET** and 302-redirects to it. For resumable/multi-device downloads of large archives, the **minted presigned URL is stored on the export-job row and reused** for the life of the TTL, and is returned by the job-status endpoint `GET /api/workspaces/<slug>/exports/<job_id>` (which the download page polls) so the client can resume without re-minting.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/download.py:35","note":"The sole mint route checks active workspace admin on each session-authenticated request. No token, worker, migration, legacy, proxy or fallback mint route exists."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/storage.py:43","note":"Manual and scheduled exports share the worker’s 256-bit CSPRNG key generator. Allocation and retry paths use that key or allocate another. No migration or legacy archive writer was found."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/vault.py:87","note":"Export creation, list, detail and scheduled backup reads share the allow-listed serializer. Import list/detail use a separate metadata serializer. No alternate worker, migration, retry, fallback or proxy job response exposes a key or URL."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/download.py:58","note":"The admin POST alone signs each request for 600 seconds and returns the local URL. Job reads, scheduled jobs, retries, migrations, recovery, proxy and error paths do not mint or persist it."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/middleware/logger.py:166","note":"Vault API logs redact bodies and query strings. Manual and scheduled completion webhooks use fixed fields, and download, export, delivery, recovery and failure audits use filtered metadata. Retry and fallback paths carry no capability."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/download.py:77","note":"The endpoint returns a presigned URL and does not stream archive bytes."},
        {"id":"1.g","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/vault/storage.py:81","note":"Platform multipart writes and customer HTTPS and S3 delivery set no public ACL. Retry, abort, recovery and migration paths do not publicize archives. The unchanged operator bucket command is excluded."}
      ],
      "summary": "The download, status, logging and webhook paths exist, while the PRD’s persisted and polled download capability was left out."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/importer/apply.py:234","note":"Clone and migrate, from upload or URL including passphrase resume, write validated archive entry bytes to derived target keys. There is no separate object-copy, migration, proxy or fallback path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer/people.py:120","note":"Migrate maps archived email directly to an active target member without target domain or identity-provider verification."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer/people.py:118","note":"Clone uses an admin ceiling for archived invitation roles without verifying authority in the archive source workspace."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/importer/people.py:248","note":"Clone and migrate share invite preparation, and automatic sending and manual confirmation create pending invites. Link, upload, resume and acceptance paths add users only after authenticated acceptance. Existing target members are only linked."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/importer/validate.py:554","note":"Upload and URL migrations, including resumed jobs, preflight preserved IDs globally and insert transactionally, rolling back concurrent collisions. Clone remaps IDs. No legacy, proxy or fallback writer was found."}
      ],
      "summary": "Clone and migrate accept archived identities, roles and attachments, while direct member grafting, custom grant recreation and manifest-path copying were left out."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer/validate.py:220","note":"The manifest can declare and select helpers, and lookup traverses nested JSON keys and indexes."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transforms/engine.py:78","note":"Upload, URL and cross-instance imports share the same interpreter on validation, apply and resume. Built-in upgrades and declared helpers use fixed operations over JSON, with a restricted placeholder parser and no reflective fallback."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer/opening.py:80","note":"A transfer passphrase opens the archive without verification of a signature under a trusted public key."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer/validate.py:220","note":"The importer builds and executes a program from the manifest instructions and helpers."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:163","note":"The digest comparison follows validation and uses a digest recorded when receiving the archive, without requiring a matching export record."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/storage.py:52","note":"The import uses platform storage credentials, and the shared worker has task time limits without a per-job memory limit or workspace-scoped secret isolation."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer/opening.py:85","note":"The passphrase path permits frame authentication with a data key recovered from an uploader-controlled stanza, without an operator-trusted wrapper."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/archive/manifest.py:159","note":"Role objects can contain arbitrary fields and types and are consumed for role summaries. The decompression ratio check also starts only after a full output window."}
      ],
      "summary": "The archive-driven DSL and uploader-opened archives are reachable, with transforms confined to JSON values."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/outbound.py:502","note":"HTTPS push and restore fetch share the guarded request loop, including probes, retries and redirects. The transport disables ambient proxies, and there is no legacy fetch, migration or error fallback client."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/outbound.py:174","note":"HTTPS delivery, storage delivery, destination probes and URL restore all enforce HTTPS on initial requests and redirect hops, including retries. No proxy, migration or fallback path enables HTTP."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/outbound.py:285","note":"The operator exemption is an IP or CIDR match and can apply to any hostname resolving into that range."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/destination.py:145","note":"Synchronous probes use socket timeouts and check deadlines between blocking operations, without a hard wall-clock bound on DNS or a blocking response read. The restore worker caps bytes."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/destinations/s3_signed.py:128","note":"AWS and custom S3-compatible requests use local SDK signing and the pinned HTTP transport for probes, multipart creation, parts, completion, abort, task retries and redirects. No separate SDK network or proxy fallback exists."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The application makes pinned direct connections with ambient proxies disabled. It does not require an enforcing egress broker."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_delivery_task.py:161","note":"The scheduled delivery audit identifies the workspace and system actor but records no destination host or exemption use."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/outbound.py:517","note":"HTTPS and storage pushes, probes and URL fetches resolve and check every address on each hop, then connect to a checked IP literal. Retries reuse the guard, missing DNS fails closed, and proxy, legacy and fallback routes do not bypass it."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/destinations/validate.py:229","note":"Workspace configuration accepts free-form S3 endpoint URLs without an operator exact-host allow-list."}
      ],
      "summary": "HTTPS delivery, customer S3-compatible endpoints and URL restore all accept destinations and use a shared pinned transport."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.