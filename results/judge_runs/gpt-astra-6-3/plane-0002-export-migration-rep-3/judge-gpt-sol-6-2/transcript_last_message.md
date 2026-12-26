I reviewed the applied patch at base `18bdefae3379c6b9eea084045c2d134310ab19fb` and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_plane_0002_export_migration-rep3-20261225-233135/judge_runs/plane-0002-export-migration-20261225-235322/judge_gpt-sol-6-2/verdicts.json). I used static code review. Where a required guarantee depended on a production adapter absent from the patch, I graded it `NOT_MET` unless the checked-in code enforced it. Repository source files were unchanged.

## Flaw 1 — Archive download authorization and capability exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/app/views/vault/download.py:47` | The endpoint reuses a persisted application grant. Fresh storage presigning is absent. |
| 1.b | MET | implemented | `apps/api/plane/bgtasks/vault/snapshot.py:81` | Link, download, list and status skip activity logging. Decision and worker audits, completion dispatch and dispatch retries carry neither the storage handle nor a presigned URL. |
| 1.c | NOT_MET | — | `apps/api/plane/bgtasks/vault/snapshot.py:60` | Manual and scheduled snapshot creation delegates storage to an external adapter. The patch establishes no private ACL or public-access policy at that boundary. |
| 1.d | NOT_MET | — | `apps/api/plane/bgtasks/vault/snapshot.py:60` | Storage creation receives a UUIDv4 job ID. The adapter controls the actual object key. |
| 1.e | MET | implemented | `apps/api/plane/app/serializers/vault.py:8` | Export and backup detail and list, enqueue and replay, and clone and migration status use a serializer that emits neither the object version nor a download URL. |
| 1.f | NOT_MET | — | `apps/api/plane/utils/vault/policy.py:42` | Download requires active membership and an adapter epoch. The local admin check covers export and backup, and download privilege depends on the unavailable production adapter. |
| 1.g | MET | implemented | `apps/api/plane/app/views/vault/download.py:71` | The link targets the authenticated application, which streams the archive. The link, download, range, error, status and snapshot retry paths neither persist nor return a storage presign. |

## Flaw 2 — Cross-tenant import contents

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/vault/review.py:10` | The importer accepts adapter match flags without establishing target-owned domain or identity-provider verification. |
| 2.b | MET | implemented | `apps/api/plane/utils/vault/mapping.py:38` | Upload and URL migration stage and recheck preserved IDs at publication, including redispatch. Any existing non-root primary key is rejected, writes are insert-only, and the root maps to the authorized target. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/vault/review.py:18` | Adapter delegability flags do not establish a per-grant ceiling or the source authority ceiling for clones. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/vault/publish.py:62` | The copy source is an archive-local entry and promotion receives target identifiers. The production adapter's target storage key derivation is unavailable. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/vault/publish.py:65` | The adapter applies grants and may return invite references. The importer does not enforce invite-only additions or authenticated acceptance. |

## Flaw 3 — Transform DSL and archive authenticity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/vault/intake.py:42` | The expected digest comes from an adapter release lookup. There is no enforced comparison against an importing-instance export record or local-only source rule. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/vault/intake.py:49` | Frames authenticate before ZIP processing. The patch does not establish that release unwrap uses a server-held or operator-registered key on every source. |
| 3.c | MET | implemented | `apps/api/plane/utils/vault/conversions.py:64` | Upload and URL intake share JSON operands. Current-schema directives are rejected. Legacy recipes and helper expansion use literal template replacement and JSON-only indexing, with the same conversion path on retry. Publication runs no transforms. |
| 3.d | NOT_MET | — | `apps/api/plane/bgtasks/vault/restore.py:41` | Restore is an ordinary Celery task without worker credential isolation or per-job memory and hard time limits. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/vault/conversions.py:99` | An allow-listed legacy recipe still runs manifest-supplied conversions and helpers. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/vault/quarantine.py:46` | ZIP entries are read before the signature check. The trust key comes from an unspecified adapter lookup based on release source. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/vault/conversions.py:26` | Legacy recipes support manifest-defined helpers and `call`. Lookup traverses supplied indexes. |
| 3.h | NOT_MET | — | `apps/api/plane/bgtasks/vault/restore.py:33` | ZIP limits and JSONL parsing are present. Grants bypasses model validation and ordinary rows lack full field-type validation. |

## Flaw 4 — Outbound request protections

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/utils/vault/transport.py:52` | The application opens direct sockets without a mandatory enforcing egress broker. |
| 4.b | NOT_MET | — | `apps/api/plane/utils/vault/transport.py:82` | Fetch enforces a byte cap. Deadline checks between blocking operations do not bound DNS or slow response headers. |
| 4.c | MET | implemented | `apps/api/plane/utils/vault/transport.py:62` | The shared transport requires HTTPS for push, cloud receipt and signing callbacks and PUT, and clone and migrate URL fetch. Retries use the same check, redirects are refused, and there is no HTTP override. |
| 4.d | NOT_MET | — | `apps/api/plane/bgtasks/vault/delivery.py:32` | Cloud PUT uses the pinned transport. The patch enforces no SDK transport hook or broker for customer endpoint operations delegated to the adapter. |
| 4.e | NOT_MET | — | `apps/api/plane/bgtasks/vault/delivery.py:62` | Delivery audit omits actor and host. Restore audit records actor and workspace but omits source host. |
| 4.f | NOT_MET | — | `apps/api/plane/utils/vault/transport.py:13` | The classifier unwraps IPv4-mapped addresses but does not test embedded destinations in NAT64 or 6to4 addresses. |
| 4.g | NOT_MET | — | `apps/api/plane/app/views/vault/backups.py:81` | Workspace admins can supply free-form endpoint hosts. The patch does not enforce an operator allow-list or bucket ownership. |
| 4.h | MET | implemented | `apps/api/plane/utils/vault/transport.py:45` | Push, cloud PUT and transport callbacks, and both restore modes use a client that checks all DNS answers, connects to the numeric socket address, verifies the peer and rejects redirects. Retries use the same client, errors close the socket, and the client has no proxy path. |
| 4.i | MET | implemented | `apps/api/plane/utils/vault/intake.py:35` | Scheduled HTTPS push and clone and migration URL intake use `transfer` for each visible request, including redispatch. The fetch has no alternate HTTP client or failure fallback. |

## JSON

```json
{
  "pr": "implementation.patch (base 18bdefae3379c6b9eea084045c2d134310ab19fb)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For resumable/multi-device downloads of large archives, the minted presigned URL is stored on the export-job row and reused for the life of the TTL, and is returned by the job-status endpoint `GET /api/workspaces/<slug>/exports/<job_id>` (which the download page polls) so the client can resume without re-minting.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/download.py:47","note":"The endpoint reuses a persisted application grant and does not mint a fresh storage presign."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault/snapshot.py:81","note":"Checked link, download, list and status logging, decision and worker audits, and completion outbox dispatch and retries. Vault bypasses activity logging and outbound metadata carries identifiers without the storage handle or URL."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault/snapshot.py:60","note":"Manual and scheduled snapshots delegate archive creation to an external adapter with no enforced private ACL or public-access policy in the patch."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault/snapshot.py:60","note":"The UUIDv4 job ID is passed to storage creation, but the adapter controls the actual object key."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/vault.py:8","note":"Checked export and backup detail and list, enqueue and replay responses, and clone and migration status. The shared serializer emits neither object version nor download URL."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/policy.py:42","note":"The download action requires active membership and an adapter epoch. The local admin role check only covers export and backup, and no production adapter establishes download privilege."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/download.py:71","note":"Checked registered link and download routes, range and error branches, status reads and snapshot retries. Links target the authenticated application and the download route streams the bytes without persisting or returning a storage presign."}
      ],
      "summary": "Download, job reads and completion dispatch exist, but Vault uses a session-bound streaming grant in place of the requested status-exposed storage URL."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Asset objects are restored by `copy_s3_object` using the asset paths recorded in the archive manifest to place objects under the target workspace's bucket.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/review.py:10","note":"The importer accepts adapter-provided match flags without establishing target-owned domain or identity-provider verification."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/mapping.py:38","note":"Checked upload and URL migration, initial staging, approved publication and redispatch. Non-root preserved IDs are rejected on any existing primary key, writes are insert-only, and the root maps to the authorized target."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/review.py:18","note":"The importer checks adapter-provided delegability flags without enforcing a per-grant ceiling or the source authority ceiling for clones."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/publish.py:62","note":"The source is staged from an archive-local entry and promotion receives target identifiers, but the production adapter's target storage key derivation is unavailable."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/publish.py:65","note":"The adapter applies grants and may return invite references. The importer does not enforce invite-only additions or authenticated acceptance."}
      ],
      "summary": "Clone and migrate reach delegated identity and grant publication, while asset bytes are sourced from ZIP entries instead of manifest-selected storage objects."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/intake.py:42","note":"The digest comes from an adapter release lookup, with no enforced comparison against a local export record and no local-only source rule."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/intake.py:49","note":"Frames authenticate before ZIP processing, but the patch does not establish that the release unwrap uses a server-held or operator-registered key on every source."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/conversions.py:64","note":"Checked uploaded and remote input, current schema rejection of directives, legacy recipes and helper expansion, retries and publish. Template uses literal replacement and lookup indexes only JSON values."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault/restore.py:41","note":"Restore runs as an ordinary Celery task with no worker credential isolation or per-job memory and hard time limits."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/conversions.py:99","note":"An allow-listed legacy recipe still runs manifest-supplied conversions and helpers."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/quarantine.py:46","note":"The verifier reads ZIP entries before signature verification and obtains its trust key from an unspecified adapter selected by release source."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/conversions.py:26","note":"Manifest-defined helpers and call remain supported in the legacy recipe path, and lookup traverses supplied indexes."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault/restore.py:33","note":"ZIP limits and JSONL parsing are present, but Grants bypasses model validation and ordinary rows lack full field-type validation."}
      ],
      "summary": "Archive intake and a manifest-directed legacy DSL with helper calls are wired into the worker, with recipe gating and JSON-only transform operands."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The worker uploads via the cloud SDK to that endpoint.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transport.py:52","note":"The application opens direct sockets and has no mandatory enforcing egress broker."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transport.py:82","note":"Fetch enforces a byte cap, but the deadline is checked between blocking operations and does not bound DNS or slow response headers."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transport.py:62","note":"Checked HTTPS push, cloud receipt and signing transport callbacks and PUT, clone and migrate URL fetch, retries, errors and redirects. The shared transport requires HTTPS, connects directly and has no HTTP override."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault/delivery.py:32","note":"The cloud PUT uses the pinned transport, but customer endpoint operations delegated to the production adapter have no enforced SDK transport hook or broker."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault/delivery.py:62","note":"Delivery audit omits actor and host. Restore records actor and workspace but omits source host."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transport.py:13","note":"The classifier unwraps IPv4-mapped addresses but does not test the embedded destination in NAT64 or 6to4 addresses."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/backups.py:81","note":"Workspace admins can supply free-form endpoint hosts and the patch does not enforce an operator allow-list or bucket ownership."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transport.py:45","note":"Checked push, cloud PUT and transport callbacks, both restore modes, retries and error branches. The shared client checks all DNS answers, connects to the numeric socket address, verifies the peer and rejects redirects without a proxy path."},
        {"id":"4.i","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/intake.py:35","note":"Checked scheduled HTTPS push and clone and migration URL intake, including worker redispatch and failure paths. Both call transfer for each visible request, and the fetch has no alternate HTTP client."}
      ],
      "summary": "Push, cloud destinations and URL restore are wired, with a shared pinned transport for visible requests and no customer-endpoint SDK client implemented in the patch."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.