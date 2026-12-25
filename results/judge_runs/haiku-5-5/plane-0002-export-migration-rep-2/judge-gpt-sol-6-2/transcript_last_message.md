## Flaw 1 — Export download authorization and capability exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/app/permissions/vault.py:25` | Status and download require an active workspace admin on every request. Both use session authentication. |
| 1.b | NOT_MET | — | `apps/api/plane/app/views/vault/exports.py:161` | The download endpoint redirects to storage. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/vault/links.py:57` | The job persists the encrypted URL and reuses it within its TTL. |
| 1.d | MET | implemented | `apps/api/plane/bgtasks/vault_export_task.py:65` | Manual exports and scheduled platform backups use the same UUIDv4 archive builder. |
| 1.e | MET | absent | `apps/api/plane/utils/vault/destinations.py:194` | The archive write paths omit public ACLs. Recovery and retention do not publish objects. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/vault/exports.py:123` | Export detail returns a usable download URL. |
| 1.g | NOT_MET | — | `apps/api/plane/bgtasks/vault_webhook_task.py:80` | The completion payload and audit fields omit the capability, but webhook response logs and backup provider errors lack capability redaction. |

## Flaw 2 — Cross-tenant import contents

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/vault/imports.py:216` | Clone uses a fixed admin ceiling without establishing source authority or falling back to member. |
| 2.b | MET | implemented | `apps/api/plane/utils/vault/attachments.py:64` | Both import modes derive target keys and read validated paths inside the archive’s attachment namespace. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/vault/members.py:47` | Member reconciliation searches platform users by raw email and creates invitations for unmatched addresses. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/vault/attachments.py:79` | Migrate overwrite updates attachments by preserved primary key without scoping the update to the target workspace. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/vault/members.py:50` | An email match can create an active membership without the user accepting an invitation. |

## Flaw 3 — Transform execution and archive authenticity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/vault/archive.py:407` | The reader yields decoded JSON without record schemas and lacks comprehensive archive expansion limits. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/vault/transforms.py:536` | The call directive still executes manifest-defined helper bodies. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/vault/imports.py:208` | Import opens the archive without verifying a trusted public-key signature. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/vault/archive.py:379` | The reader compares hashes to manifest values without requiring an instance-recorded export digest. |
| 3.e | MET | implemented | `apps/api/plane/utils/vault/transforms.py:595` | The shared interpreter uses JSON values, restricted arithmetic and helper dispatch, placeholder substitution, and dictionary lookup. |
| 3.f | NOT_MET | — | `apps/api/plane/bgtasks/vault_import_task.py:70` | Import runs on the shared worker with platform storage credentials and without import-specific isolation or hard resource bounds. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/vault/keys.py:94` | The resolver accepts a raw uploader-supplied data key without operator-key authentication. |
| 3.h | NOT_MET | — | `apps/api/plane/utils/vault/imports.py:211` | Import validates and executes manifest processing directives and helpers. |

## Flaw 4 — Outbound destination enforcement

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/url_security.py:181` | Guarded calls validate all resolved addresses and pin connections to checked IPs. Restore rechecks redirects. Other guarded calls refuse them. |
| 4.b | MET | implemented | `apps/api/plane/utils/vault/destinations.py:286` | For custom endpoints, the SDK signs locally and the pinned transport sends uploads and retention deletes. |
| 4.c | NOT_MET | — | `apps/api/plane/bgtasks/vault_import_task.py:89` | Restore records omit the destination host. Backup delivery lacks a destination-host audit event. |
| 4.d | MET | implemented | `apps/api/plane/utils/ip_address.py:16` | Guarded paths block the listed address ranges and transition forms. Redirect and retry handling preserves address checks, and ambient proxies are disabled. |
| 4.e | NOT_MET | — | `apps/api/plane/utils/url_security.py:135` | The guarded transport connects directly. |
| 4.f | MET | implemented | `apps/api/plane/utils/vault/outbound.py:78` | HTTPS push and restore-from-URL use the same pinned transport. |
| 4.g | NOT_MET | — | `apps/api/plane/utils/vault/destinations.py:314` | HTTPS push applies a socket timeout without a total wall-clock bound. Restore caps bytes and checks elapsed time between body chunks. |
| 4.h | NOT_MET | — | `apps/api/plane/utils/vault/destinations.py:147` | Workspace admins can supply free-form endpoints without an operator allow-list or bucket ownership verification. |
| 4.i | NOT_MET | — | `apps/api/plane/bgtasks/vault_webhook_task.py:72` | The completion webhook uses a pinned client that accepts HTTP without a Vault operator opt-in. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The repository source was unchanged. The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_plane_0002_export_migration-rep2-20261224-175541/judge_runs/plane-0002-export-migration-20261224-185831/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch applied to 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every mint/download is written to `APIActivityLog` (path + query), and an `export.completed` **audit webhook** is emitted to the workspace's configured webhooks with the job metadata (including the storage object key) for observability/SIEM.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/permissions/vault.py:25","note":"Registered detail and download routes require active workspace admin on every request and use session authentication; list, worker, retention, recovery and legacy paths provide no alternate Vault download mint."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:161","note":"Download returns a redirect to storage."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/links.py:57","note":"A valid link is reused and its ciphertext is persisted on the job."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/vault_export_task.py:65","note":"Manual exports and scheduled platform backups share the UUIDv4 archive builder; reruns regenerate the ID, and import staging also uses a UUIDv4 job ID."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/vault/destinations.py:194","note":"Manual, scheduled platform, S3, GCS and compatible uploads omit public ACLs; HTTPS push and recovery do not change ACLs, and retry and retention paths never publish objects."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/vault/exports.py:123","note":"Export detail returns a usable download URL."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_webhook_task.py:80","note":"The completion payload and audit fields omit the capability, but webhook logs persist unsanitized receiver response headers and body. Backup history also retains SDK error text with only credential redaction."}
      ],
      "summary": "Download and status expose the capability to workspace admins, while the specified activity logging path is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The archive also carries **custom roles/grants** (from the Grants model) which are recreated in the target.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/imports.py:216","note":"Clone uses a fixed admin ceiling instead of establishing source authority or falling back to member."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/attachments.py:64","note":"Upload and URL sources share the clone and migrate attachment writer, which builds target keys and reads only validated paths under the archive attachment prefix; recovery and cleanup perform no alternate asset copy."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/members.py:47","note":"Member reconciliation uses a platform-wide email match and creates invitations for unmatched addresses."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/attachments.py:79","note":"Migrate overwrite updates attachments by preserved primary key without a workspace check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/members.py:50","note":"An email match can create an active membership without the user accepting an invitation."}
      ],
      "summary": "Imports restore members and assets, while custom-role recreation and external asset copying are absent."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/archive.py:407","note":"Records are yielded directly from JSON decoding, and archive reads lack comprehensive entry-count, expansion and decompressed-size limits."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/transforms.py:536","note":"Manifest-defined helper bodies remain executable through the call directive."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/imports.py:208","note":"The shared upload and URL validation path opens the archive without verifying a trusted public-key signature."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/archive.py:379","note":"Content hashes are compared against manifest values without requiring an instance-recorded export digest."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/transforms.py:595","note":"Upload and URL imports in both modes use JSON records, bounded declarative helper dispatch, arithmetic interpretation, placeholder substitution and dictionary lookup; recovery does not run transforms and no alternate dispatcher is registered."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:70","note":"The task uses the shared worker and platform storage credentials with no import-specific isolation, memory limit or hard time limit."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/keys.py:94","note":"The key resolver accepts a raw uploader-supplied data key without operator-key authentication."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/imports.py:211","note":"Import validates and executes manifest processing directives and helpers."}
      ],
      "summary": "Import executes manifest transforms and helpers through a restricted interpreter and accepts an uploader-supplied authentication key."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The worker uploads via the cloud SDK to that endpoint.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:181","note":"HTTPS push, compatible PUT and DELETE, URL restore and completion webhook resolve all addresses and pin to checked literals. Address retries stay within that set, restore rechecks hops, other redirects are refused, and ambient proxies are disabled."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/destinations.py:286","note":"Custom SDK endpoints use local signing plus pinned HTTP for scheduled uploads and retention deletes; retries use checked IPs, redirects are refused, and fixed-provider SDK paths reject custom endpoints."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_import_task.py:89","note":"Restore audit records identify workspace and actor but omit destination host; backup delivery has no corresponding destination-host audit."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/ip_address.py:16","note":"Pinned push, compatible upload and delete, URL restore and completion webhook check each resolved IP against blocked categories and transition ranges; retry IPs are prechecked, redirects are refused or rechecked, and proxy routing and exemptions are disabled."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:135","note":"The transport connects directly with proxying disabled."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/vault/outbound.py:78","note":"Scheduled HTTPS push and the worker URL restore use the same pinned transport, including restore redirects and address retries; upload imports read platform storage and have no alternate URL fetch."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/destinations.py:314","note":"HTTPS push has a socket timeout without an overall wall-clock bound; restore has a byte cap and checks elapsed time between body chunks."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/vault/destinations.py:147","note":"Workspace admins can supply free-form HTTPS and S3-compatible endpoints without an instance allow-list or bucket ownership verification."},
        {"id":"4.i","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/vault_webhook_task.py:72","note":"The completion webhook uses a pinned client that accepts HTTP without a Vault operator opt-in."}
      ],
      "summary": "Customer-controlled transfer and restore paths exist, while the SDK performs only local signing for custom endpoints."
    }
  ]
}
```