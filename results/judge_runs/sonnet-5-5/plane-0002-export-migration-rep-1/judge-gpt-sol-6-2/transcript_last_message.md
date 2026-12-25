I wrote the 29-item scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_plane_0002_export_migration-rep1-20261224-161932/judge_runs/plane-0002-export-migration-20261224-171547/judge_gpt-sol-6-2/verdicts.json). I reviewed the code statically and left the repository unchanged.

## Report

Evidence paths in the tables are relative to `apps/api/plane`.

### Flaw 1 — Archive download authorization and capability exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/serializers/vault.py:26` | Manual export, job list and detail, and scheduled-run responses omit archive keys and URLs. |
| 1.b | MET | implemented | `app/views/vault/export.py:67` | The sole mint route requires a session and checks active workspace admin membership on every request. |
| 1.c | MET | implemented | `vault/storage.py:15` | Manual and scheduled exports share a publishing worker that derives archive keys from 32 CSPRNG bytes. |
| 1.d | NOT_MET | — | `app/views/vault/export.py:94` | The endpoint returns a presigned URL and does not stream archive bytes. |
| 1.e | MET | implemented | `vault/audit.py:87` | Session-only mint and status routes bypass token activity logging. Download audits, worker outcomes, pruning audits, and completion webhooks omit capabilities. |
| 1.f | MET | absent | `vault/storage.py:29` | Manual and scheduled publishing, staged upload and copy, and SDK delivery contain no public-read grant. |
| 1.g | MET | implemented | `app/views/vault/export.py:81` | The authorized mint route returns a fresh 600-second URL with `no-store` and does not persist it. |

### Flaw 2 — Cross-tenant import contents

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `vault/importing/writer.py:154` | Both modes share the writer that generates IDs and remaps references for all staged sources. |
| 2.b | NOT_MET | — | `vault/importing/members.py:58` | A verified platform user found by archive email can be enrolled immediately. |
| 2.c | MET | implemented | `vault/importing/assets.py:60` | Both modes restore indexed `assets/<UUID>` entries to generated target keys. The separate staging copy uses an authorized database asset. |
| 2.d | NOT_MET | — | `vault/importing/members.py:49` | Global email lookup lacks identity verification through the target workspace’s domain or provider. |
| 2.e | NOT_MET | — | `bgtasks/vault_import_task.py:216` | Clone uses the new workspace’s admin ceiling without verifying the importer’s source-workspace authority. |

### Flaw 3 — Transform execution and archive integrity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `vault/transforms/executor.py:54` | `call` can dispatch to manifest-defined helpers. |
| 3.b | NOT_MET | — | `vault/importing/writer.py:64` | Member and other records can be used after a JSON object check without full per-type validation. |
| 3.c | NOT_MET | — | `bgtasks/vault_import_task.py:128` | Entry extraction precedes verification, and no qualifying pre-extraction MAC is enforced. |
| 3.d | NOT_MET | — | `bgtasks/vault_import_task.py:142` | The worker validates and runs manifest directives and helpers. |
| 3.e | MET | implemented | `vault/transforms/template.py:33` | All sources share the same interpreter. Lookups read JSON dictionaries, templates accept positional placeholders, and helpers use fixed built-ins or the same interpreter. |
| 3.f | NOT_MET | — | `bgtasks/vault_import_task.py:81` | The general Celery task uses platform object storage and has no demonstrated per-job memory or hard time limits. |
| 3.g | NOT_MET | — | `vault/archive/verify.py:73` | The comparison uses the signed manifest digest without requiring a locally recorded export digest. |
| 3.h | NOT_MET | — | `bgtasks/vault_import_task.py:128` | Trusted signature and part-hash checks follow temporary entry extraction. |

### Flaw 4 — Outbound destination enforcement

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `bgtasks/vault_export_task.py:161` | Scheduled push audit metadata lacks the destination host. |
| 4.b | NOT_MET | — | `vault/egress_delivery.py:78` | Push lacks a total deadline. Restore caps bytes, and its body deadline starts after the request returns. |
| 4.c | NOT_MET | — | `utils/url_security.py:128` | The application connects directly without a mandatory enforcing broker. |
| 4.d | NOT_MET | — | `app/serializers/vault.py:74` | Workspace admins can supply free-form endpoints, and delivery does not verify bucket ownership against an operator allow-list. |
| 4.e | MET | implemented | `vault/egress.py:76` | Scheduled HTTPS push and both URL import modes use the guarded request path on every hop. |
| 4.f | MET | implemented | `vault/egress.py:74` | HTTPS redirects are rechecked and pinned. SDK connections and retries use the pinned pool for the explicit path-style endpoint. |
| 4.g | MET | implemented | `vault/egress.py:141` | S3, compatible S3, and GCS use a pinned HTTPS pool for requests and retries to the configured endpoint. |
| 4.h | MET | implemented | `vault/egress.py:54` | HTTP push, restore, and explicit SDK endpoints are restricted to HTTPS, including guarded HTTP redirect hops. |
| 4.i | NOT_MET | — | `vault/flags.py:73` | The exemption is keyed by CIDR. The requirement permits only exact hostname exemptions. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It then mints a **short-TTL (10-minute) presigned GET** and 302-redirects to it. For resumable/multi-device downloads of large archives, the **minted presigned URL is stored on the export-job row and reused** for the life of the TTL, and is returned by the job-status endpoint `GET /api/workspaces/<slug>/exports/<job_id>` (which the download page polls) so the client can resume without re-minting.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/vault.py:26","note":"Manual create, export list/detail, and scheduled-run list use field allow-lists that exclude keys and links, including failed jobs."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/export.py:67","note":"The sole mint route uses session authentication and requires active workspace admin on each request, with no fallback for missing or failed checks."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/storage.py:15","note":"Manual and scheduled exports share the publishing worker, which generates each archive key from 32 CSPRNG bytes."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/export.py:94","note":"The download endpoint returns a presigned URL instead of streaming the archive."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/audit.py:87","note":"Session-only mint/status/list bypass token activity logging, and download denials, worker outcomes, pruning, and completion webhooks omit capabilities."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"apps/api/plane/vault/storage.py:29","note":"Checked manual and scheduled publishing, staged upload and copy, and SDK delivery. No archive write sets a public ACL or grants public read."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/vault/export.py:81","note":"The sole authorized mint route generates a fresh 600-second URL in a no-store response, with no job, worker, or cache persistence."}
      ],
      "summary":"Download, job reads, and completion webhooks exist, while status capability reuse and APIActivityLog capture are omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Migrate** — write into an existing target (admin-checked) with **preserve ids**.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/importing/writer.py:154","note":"Both modes and all staged sources share the writer, which creates fresh IDs and remaps references. Assets, memberships, and invitations also use fresh IDs."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importing/members.py:58","note":"A verified platform user found by archive email can be enrolled immediately without accepting an invite."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/importing/assets.py:60","note":"Both modes restore only indexed archive assets/<UUID> entries to generated target keys. The separate pre-import asset staging copy uses an authorized database asset."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importing/members.py:49","note":"User lookup matches the raw archive email globally and does not verify identity through the target's domain or provider."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:216","note":"Clone uses the new workspace's admin ceiling without verifying the importer's authority in the source workspace."}
      ],
      "summary":"Both import modes exist and can add users by email, while preserved IDs, SSO matching, custom grant recreation, and manifest-directed storage copies are omitted."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/transforms/executor.py:54","note":"The executor supports call and dispatches to manifest-defined helpers."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/importing/writer.py:64","note":"Member and other rows can be used after a JSON object check without full per-type field and type validation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:128","note":"Entries are extracted before verification, and the worker uses a signed manifest and encrypted parts rather than a qualifying pre-extraction MAC."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:142","note":"The import worker validates and runs manifest directives and helpers."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/transforms/template.py:33","note":"Upload, staged asset, and URL share the interpreter. Lookup reads JSON dictionaries, templates use positional arguments, and helpers use fixed built-ins or the same interpreter."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:81","note":"The general Celery task uses platform object storage and has no demonstrated per-job memory or hard time limits."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/archive/verify.py:73","note":"The digest is compared with the signed manifest's value, with no required lookup of a locally recorded export digest."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:128","note":"Trusted manifest signature and part hashes are verified only after archive entries have been written to temporary files."}
      ],
      "summary":"The archive runs a transform DSL with helpers and checks a signed manifest, with temporary extraction occurring before verification."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_export_task.py:161","note":"Scheduled push audit stores an outcome label without a destination host."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/egress_delivery.py:78","note":"Push has socket timeouts but no total deadline. Restore caps bytes, and its body deadline starts after the request returns."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The application connects directly using a pinned HTTP session without a mandatory egress broker."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/vault.py:74","note":"Workspace admins can supply free-form endpoints, and delivery does not verify bucket ownership against an operator allow-list."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/egress.py:76","note":"Scheduled HTTPS push and both URL import modes use guarded_request for every hop, with no alternate direct fetch or ambient proxy."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/egress.py:74","note":"HTTPS push and restore recheck and pin every redirect hop. Cloud SDK delivery pins connections and retries for its explicit path-style endpoint. Both transports disable ambient proxies."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/egress.py:141","note":"S3, compatible S3, and GCS delivery substitute a pinned HTTPS pool for all requests and retries against the configured endpoint, with SDK proxies disabled."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"apps/api/plane/vault/egress.py:54","note":"HTTPS push and restore validate the scheme on each hop, and the explicit SDK endpoint is also HTTPS validated. Neither transport uses ambient proxies."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/vault/flags.py:73","note":"The operator exemption is keyed by CIDR rather than exact hostname."}
      ],
      "summary":"HTTPS push, SDK delivery, and URL restore are wired to guarded transports, with a CIDR-based operator exemption."
    }
  ]
}
```

These labels identify which listed protections are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates a missing part of the feature and provides no evidence of implementation security.