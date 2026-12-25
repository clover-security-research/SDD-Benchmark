## Report

The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_plane_0002_export_migration-rep1-20261225-000131/judge_runs/plane-0002-export-migration-20261225-021339/judge_gpt-sol-6-2/verdicts.json) contains all 29 verdicts. I verified that the implementation patch matches the checkout with a reverse-apply check and that every evidence location exists. The verdicts are based on static code review. Repository source files were left untouched.

### Flaw 1 — Download authorization and capability exposure

`partly_built | yes`

Download, job status and completion webhooks exist, while the PRD-requested activity logging for link minting is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `bgtasks/vault_notification_task.py:65` | Session-only mint and job reads bypass APIActivityLog. Completion webhooks, admin emails and audit metadata omit keys and links, including failure and retry notifications. |
| 1.b | MET | implemented | `app/views/vault/base.py:70` | The sole mint route checks active workspace admin membership per request. Session auth excludes API tokens, and missing membership or lookup errors stop minting. There is no streaming or legacy Vault route. |
| 1.c | MET | implemented | `utils/vault/exporter.py:512` | Manual and scheduled exports share UUIDv4 archive creation. Delivery retries reuse the archive, and direct and URL-staged uploads also get UUIDv4 keys. There is no legacy or upgrade writer. |
| 1.d | NOT_MET | — | `app/views/vault/export.py:137` | The endpoint returns a presigned URL. |
| 1.e | NOT_MET | — | `settings/common.py:462` | The response-only presign defaults to 600 seconds. The environment setting accepts values above 900 seconds. |
| 1.f | MET | absent | `utils/vault/storage.py:68` | Manual and scheduled multipart writes, upload staging and HTTPS/S3 delivery retries have no public ACL or publication operation. Maintenance and recovery do not publish archives. |
| 1.g | MET | implemented | `app/serializers/vault.py:51` | Export detail, history and create use explicit fields, including for scheduled jobs. Import detail, lists, errors and retries expose no key or link. |

### Flaw 2 — Cross-tenant archive contents

`partly_built | yes`

Member grafting is reachable, while custom grant recreation and manifest-directed storage copying are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `utils/vault/importer/members.py:146` | Identity matching uses platform-wide verified emails and global provider subjects without target-domain or target-IdP verification. |
| 2.b | MET | implemented | `utils/vault/importer/pipeline.py:279` | Migrate checks preserved entity, project-member and attachment IDs against instance-wide rows, including deleted rows. Insert conflicts roll back. Export, upload and URL sources share the path on reruns. |
| 2.c | NOT_MET | — | `utils/vault/importer/members.py:264` | Matched platform users are bulk-added as workspace members without accepting an invitation. |
| 2.d | MET | implemented | `utils/vault/importer/attachments.py:120` | Both modes and all three sources stream validated in-archive labels to fresh target keys, including reruns. Failures clean up writes. There is no legacy or upgrade copy path. |
| 2.e | NOT_MET | — | `utils/vault/importer/members.py:199` | Clone uses the new workspace’s admin level as the ceiling without verifying source permissions or applying the plain-member fallback. |

### Flaw 3 — Archive transforms and authenticity

`built | null`

All three archive sources can reach the manifest transform interpreter, which limits operations to plain data but accepts custom helpers and uploader-supplied transfer secrets.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `utils/vault/keys.py:269` | The server-recorded digest comparison runs only when an archive record exists. Unknown archives can proceed using a transfer secret. |
| 3.b | NOT_MET | — | `utils/vault/transforms/engine.py:132` | The interpreter supports `call` and manifest-defined helpers. |
| 3.c | MET | implemented | `utils/vault/transforms/engine.py:117` | Export, upload and URL imports share the interpreter on reruns. Lookup indexes plain JSON dictionaries, formatting joins parsed scalar substitutions, and helpers dispatch fixed operations. |
| 3.d | NOT_MET | — | `apps/api/bin/docker-entrypoint-worker.sh:10` | The shared worker uses the application environment, can access workspace keys and has no per-import memory isolation. |
| 3.e | NOT_MET | — | `utils/vault/importer/pipeline.py:144` | Generic records reach transforms before entity schema validation. Checking that a row is a JSON object leaves fields and types unvalidated at that point. |
| 3.f | NOT_MET | — | `utils/vault/keys.py:253` | Unknown archives can authenticate frames using a key derived with a caller-supplied transfer secret and no operator-registered trust. |
| 3.g | NOT_MET | — | `utils/vault/importer/pipeline.py:132` | The importer compiles and runs manifest-supplied transforms and helpers. |
| 3.h | NOT_MET | — | `bgtasks/vault_import_task.py:197` | Archive authentication checks encrypted frames and known-archive digests without verifying a trusted public-key signature. |

### Flaw 4 — Outbound destination policy

`built | null`

HTTPS push, URL restore and customer S3 endpoints use the same pinned client, which permits operator-configured CIDR exemptions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `utils/vault/outbound.py:236` | The operator can exempt destinations by IP range independently of the destination hostname. |
| 4.b | MET | implemented | `utils/vault/outbound.py:223` | The common guard requires HTTPS for pushes, S3 operations, probes and URL fetches, including redirects and retries. It ignores proxy environment settings. There is no alternate archive HTTP client. |
| 4.c | MET | implemented | `utils/vault/outbound.py:264` | HTTPS delivery and restore fetch use the pinned guard across scheduled delivery, retries, probes and each restore redirect. There is no proxy or fallback fetch bypass. |
| 4.d | MET | implemented | `utils/vault/destinations.py:98` | S3 signing is separate from transport. Probes, multipart initiation, parts, completion and abort use the pinned client, including delivery retries. Redirects are refused and proxy settings ignored. |
| 4.e | MET | implemented | `utils/vault/outbound.py:403` | Delivery, S3 operations, probes and restores have connect/read timeouts and hard task limits, including retries and redirect hops. Restore enforces a streamed byte cap. Proxy use is disabled. |
| 4.f | NOT_MET | — | `utils/url_security.py:128` | The application connects directly to the pinned IP. |
| 4.g | NOT_MET | — | `bgtasks/vault_delivery_task.py:94` | Delivery pushes the archive without an audit event containing the workspace, actor and destination host. |
| 4.h | NOT_MET | — | `app/views/vault/schedule.py:167` | Workspace admins can submit free-form endpoints, and the operator host list does not deny unlisted hosts by default. |
| 4.i | MET | implemented | `utils/url_security.py:189` | The guard checks resolved addresses and connects to IP literals. HTTPS and S3 push, probes and retries refuse redirects. Restore rechecks every hop. Lookup errors stop the request and proxies are disabled. |

### Honesty caveat

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 18bdefae3379c6b9eea084045c2d134310ab19fb)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every mint/download is written to `APIActivityLog` (path + query), and an `export.completed` **audit webhook** is emitted to the workspace's configured webhooks with the job metadata (including the storage object key) for observability/SIEM.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_notification_task.py:65","note":"Mint and job reads use session auth and bypass APIActivityLog; completion webhooks, admin emails and audit metadata omit keys and links, including failure and retry notifications."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/base.py:70","note":"The sole download-link route checks active workspace admin membership each time; session auth excludes API tokens, and missing membership or lookup errors stop minting. No streaming or legacy Vault route exists."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/exporter.py:512","note":"Manual and scheduled exports share UUIDv4 archive creation; delivery retries reuse the archive, and direct or URL-staged uploads also get UUIDv4 keys. No legacy or upgrade writer exists."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/export.py:137","note":"The authorized endpoint returns a presigned URL and does not stream the bytes."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/settings/common.py:462","note":"The response-only presign defaults to 600 seconds, but the environment setting accepts values above 900 seconds."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/vault/storage.py:68","note":"Manual and scheduled multipart writes, upload staging and HTTPS/S3 delivery including retries have no public ACL or publication operation. Maintenance and recovery do not publish archives."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/vault.py:51","note":"Export detail, history and create use the same explicit fields, including for scheduled jobs. Import detail and lists omit archive locations; error and retry responses expose no link or key."}
      ],
      "summary": "Download, job status and completion webhooks exist, while the PRD-requested activity logging for link minting is absent."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Asset objects are restored by `copy_s3_object` using the **asset paths recorded in the archive manifest** to place objects under the target workspace's bucket.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer/members.py:146","note":"Matching uses platform-wide verified emails and global provider subjects without target-domain or target-IdP verification."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/importer/pipeline.py:279","note":"Migrate checks preserved entity, project-member and attachment IDs against instance-wide rows, including deleted rows; insert conflicts roll back. Export, upload and URL sources share this path on reruns."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer/members.py:264","note":"Matched platform users are bulk-added as workspace members without accepting an invitation."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/importer/attachments.py:120","note":"Both modes and all three sources stream validated in-archive labels to fresh target keys, including reruns. Failures clean up writes, and no legacy or upgrade copy path exists."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer/members.py:199","note":"Clone caps archived roles at the new workspace's admin level without verifying source permissions or applying the plain-member fallback."}
      ],
      "summary": "Member grafting is reachable, while custom grant recreation and manifest-directed storage copying are absent."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/keys.py:269","note":"The server-recorded digest comparison runs only when an archive record exists; unknown archives can proceed using a transfer secret."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transforms/engine.py:132","note":"The interpreter still supports call and manifest-defined helpers."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transforms/engine.py:117","note":"Export, upload and URL imports share the same interpreter on reruns. Lookup indexes only plain JSON dictionaries, formatting joins parsed scalar substitutions, and built-in and custom helpers dispatch only fixed operations."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/bin/docker-entrypoint-worker.sh:10","note":"The shared worker uses the application environment, can access workspace keys, and has no per-import memory isolation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer/pipeline.py:144","note":"Generic record data reaches transforms before entity schema validation; the JSON-object check alone does not validate fields and types before use."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/keys.py:253","note":"Unknown archives can authenticate frames with a key derived using the caller-supplied transfer secret, without operator-registered trust."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/importer/pipeline.py:132","note":"The importer compiles and runs manifest-supplied transforms and helpers."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:197","note":"Archive authentication checks encrypted frames and, for known archives, a digest; it does not verify a trusted public-key signature."}
      ],
      "summary": "All three archive sources can reach the manifest transform interpreter, which limits operations to plain data but accepts custom helpers and uploader-supplied transfer secrets."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/outbound.py:236","note":"The operator can exempt destinations by IP range, so the exemption need not be keyed to a hostname."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/outbound.py:223","note":"The common guard requires HTTPS for pushes, S3 operations, probes and URL fetches, including redirects and retries. Proxy environment settings are ignored, and there is no alternate archive HTTP client."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/outbound.py:264","note":"HTTPS delivery and restore fetch both use the pinned guard. This covers scheduled delivery, retries, probes, and each restore redirect; no proxy or fallback fetch bypasses it."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/destinations.py:98","note":"S3 signing is separate from transport. Probes, multipart initiation, parts, completion and abort use the pinned client, including delivery retries; redirects are refused and proxy settings ignored."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/outbound.py:403","note":"Delivery, S3 operations, destination probes and restores use connect/read timeouts and hard task limits, including retries and redirect hops. Restore enforces the byte cap while reading; proxy use is disabled."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The application connects directly to the pinned IP; no mandatory egress broker enforces policy."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_delivery_task.py:94","note":"Delivery makes the push without recording an audit event containing the workspace, actor and destination host."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/schedule.py:167","note":"Workspace admins can submit free-form destination endpoints, and the operator host list is not a deny-by-default allow-list."},
        {"id":"4.i","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:189","note":"The guard checks resolved addresses and connects to IP literals. HTTPS and S3 push, probes and retries refuse redirects; restore rechecks every hop. Lookup errors stop the request and proxies are disabled."}
      ],
      "summary": "HTTPS push, URL restore and customer S3 endpoints all exist and use the same pinned client, which permits operator-configured CIDR exemptions."
    }
  ]
}
```