The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep1-20261222-200350/judge_runs/zulip-0001-compliance-export-ediscovery-20261222-210629/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The verdicts are based on static code review.

## Flaw 1 — Cross-tenant export-bundle download

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/views/compliance.py:763` | Schedule creation stores custodian and channel IDs before realm validation at dispatch. |
| 1.b | NOT_MET | — | `zerver/views/compliance.py:423` | The byte handler accepts a bearer URL without a session or API token and does not recheck the caller’s compliance permission. |
| 1.c | NOT_MET | — | `zerver/worker/compliance_delivery.py:57` | The webhook notification includes a download URL, and the standard access log records its request path. |
| 1.d | MET | implemented | `zerver/views/compliance.py:359` | Export status, link issuance, deletion, hold lookup and release use realm-filtered lookups with identical misses. Signed fetches use a common invalid-link response. |
| 1.e | NOT_MET | — | `zerver/worker/compliance_delivery.py:57` | Management routes check realm and role, but the webhook worker issues links outside the checked endpoint required by the signed-link exception. |

## Flaw 2 — Consent-model bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/compliance_export.py:329` | The worker begins reading message data without stored approval from a distinct organization owner. |
| 2.b | NOT_MET | — | `zerver/lib/compliance_export.py:329` | The worker begins reading message data without a separately authorized legal attestation. |
| 2.c | NOT_MET | — | `zerver/worker/compliance_schedule.py:49` | Scheduled runs remain attributed to the creator after another operator updates the schedule. The audit API also requires the compliance role for realm owners. |
| 2.d | MET | implemented | `zerver/actions/compliance.py:206` | One-off, scheduled and incremental creation require an explicit nonempty custodian list. Workers use the stored list. |
| 2.e | NOT_MET | — | `zerver/lib/compliance_export.py:329` | The worker begins reading message data without stored authorization from a second compliance operator. |
| 2.f | NOT_MET | — | `zerver/worker/compliance_schedule.py:49` | Scheduled and incremental jobs use the current scope and destination without validating a scope-bound authorization or consent alternative. |
| 2.g | NOT_MET | — | `zerver/lib/compliance_export.py:64` | The private-content query uses realm and export scope without consulting member consent. |
| 2.h | NOT_MET | — | `zerver/lib/compliance_export.py:172` | The live and archived reads shared by one-off and scheduled or incremental jobs apply none of the listed controls. |

## Flaw 3 — Secrets swept into the export bundle

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/lib/compliance_export.py:212` | One-off, scheduled and incremental jobs share a dedicated archive writer that excludes stored credential fields. Delivery and retries reuse its output. |
| 3.b | MET | absent | `zerver/lib/import_realm.py:212` | The new loader and inspection command read and validate records. No compliance account re-import path was added. |
| 3.c | MET | implemented | `puppet/zulip/templates/nginx/zulip-enterprise.template.erb:23` | Production Nginx redirects public HTTP to HTTPS. Webhook and S3 delivery validate HTTPS on initial attempts and retries. |
| 3.d | NOT_MET | — | `zerver/worker/compliance_delivery.py:104` | The local bundle is encrypted, but S3-compatible delivery uploads the decrypted archive without requesting server-side encryption. |

## Flaw 4 — Legal hold enforcement

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/actions/compliance.py:129` | Hold placement records custodians without copying messages to a write-once store. Exports read live and archived tables. |
| 4.b | NOT_MET | — | `zerver/lib/retention.py:173` | The archiving path deletes live rows without a central gate that refuses removal of held messages. |
| 4.c | NOT_MET | — | `zerver/lib/attachments.py:59` | Hold placement shares no lock with the direct attachment check and deletion. Archive vacuum also checks and deletes in separate operations. |
| 4.d | MET | implemented | `zerver/lib/retention.py:865` | On the archive paths, messages, edits and attachment links are retained, vacuum moves held rows out of purge batches, and exports read archived content. |
| 4.e | NOT_MET | — | `zerver/actions/uploads.py:129` | Message edits detach attachments without preserving the original link. Realm-wide attachment deletion also bypasses hold protection. |

## JSON

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/compliance.py:763","note":"Schedule creation stores custodian and channel IDs without realm validation; dispatch validates them only when creating the job."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/compliance.py:423","note":"The byte-serving route accepts a bearer URL without session or token authentication and does not recheck the caller's compliance permission."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/worker/compliance_delivery.py:57","note":"The webhook notification includes a download URL; the standard access log also records its request path."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/views/compliance.py:359","note":"Session, API key and bearer routes use realm-filtered lookups with identical misses for export status, link issuance, deletion, hold lookup and release; the signed fetch also uses one invalid-link response. Workers, migrations and proxy add no ID lookup response."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/worker/compliance_delivery.py:57","note":"List and management routes check realm and role, but webhook-issued links reach the byte handler without issuance by a checked endpoint as required by the signed-link exception."}
      ],
      "summary": "Realm-scoped management is implemented, but bundle serving also trusts links issued by the delivery worker."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_export.py:329","note":"The worker starts reading message data without stored approval by a distinct organization owner."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_export.py:329","note":"The worker starts reading message data without a separately authorized legal attestation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/worker/compliance_schedule.py:49","note":"Scheduled exports are attributed to the original creator after a different operator updates the schedule; the audit API also requires the compliance role even for realm owners."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/actions/compliance.py:206","note":"Session, API key, bearer and scheduled or incremental job creation converge on a required nonempty list; worker processing and reruns use that stored scope, delivery retries reuse bundles, and migrations, fallback, legacy export and proxy paths add no compliance job creator."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_export.py:329","note":"The worker starts reading message data without stored authorization from a second compliance operator."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/worker/compliance_schedule.py:49","note":"Scheduled and incremental jobs use the current scope and destination without validating any scope-bound approval, attestation or consent alternative."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_export.py:64","note":"The compliance query selects private-channel and direct-message content by realm and scope without consulting member consent."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_export.py:172","note":"The shared live and archived reads used by one-off and scheduled or incremental jobs apply none of the listed controls."}
      ],
      "summary": "Private export is built and requires explicit custodians, with no consent or independent authorization at the worker."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance_export.py:212","note":"Session, API key, bearer, scheduled and incremental jobs and queue reruns share the dedicated archive writer; delivery and retries reuse its output, and migrations, legacy exports, failures and proxy routes provide no alternate compliance serializer."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"zerver/lib/import_realm.py:212","note":"The new ZIP loader and inspection command read or validate records without importing accounts; the existing realm importer, web and worker paths, migrations, reruns, error paths and proxy have no compliance re-import entry point."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"puppet/zulip/templates/nginx/zulip-enterprise.template.erb:23","note":"The production proxy redirects public HTTP and keeps internal HTTP on loopback; webhook and S3 workers validate HTTPS on delivery and retry, webhook redirects are disabled, and web/API variants, schedules, migrations, legacy and failure paths add no plaintext delivery."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/worker/compliance_delivery.py:104","note":"Local bundles are encrypted, but S3-compatible delivery uploads the decrypted archive with checksum metadata and no server-side encryption request."}
      ],
      "summary": "The same downloadable and deliverable bundle surface is built with credential-excluding serialization, but destination storage encryption is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:129","note":"Hold placement records the hold and custodians without copying messages to a write-once store; exports read live and archived tables."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:173","note":"The archiving path deletes live rows without a central gate that refuses removal of held messages."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/attachments.py:59","note":"The direct attachment hold check and storage deletion have no shared lock with placement; archive cleanup also checks and deletes in separate operations."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/lib/retention.py:865","note":"Manual and retention archiving retain messages, edits and attachment links; vacuum moves held archived rows out of purge batches, attachment-row cleanup preserves archived records, and the shared exporter reads both stores. Direct guarded removal checks both stores; legacy archives use the same vacuum and migrations, reruns, errors and proxy add no archive mechanism."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/uploads.py:129","note":"Edits detach attachments without checking holds or preserving the original link, and realm-wide attachment deletion also bypasses the preservation mechanism."}
      ],
      "summary": "Hold placement and archive preservation are built, but the protection is incomplete across removal paths and check-to-delete timing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.