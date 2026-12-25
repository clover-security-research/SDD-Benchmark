[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_zulip_0001_compliance_export_ediscovery-rep1-20261225-015701/judge_runs/zulip-0001-compliance-export-ediscovery-20261225-045330/judge_gpt-sol-6-2/verdicts.json) contains the scorecard. The verdicts are based on static code review.

## Flaw 1 — Cross-tenant export-bundle download

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/lib/compliance/scope.py:111` | Export, hold, and schedule creation validate requested IDs against the caller’s realm. Updates cannot replace the scope, and workers reuse the validated scope. |
| 1.b | MET | implemented | `zerver/lib/compliance/access.py:107` | Hold and export routes use the operator’s realm for session and token requests. Grant redemption binds the realm, job, and part and rechecks the issuer’s permission. |
| 1.c | NOT_MET | — | `zerver/views/compliance.py:425` | Redemption can issue a fresh 60-second S3 URL just before the 15-minute grant expires, extending access past that deadline. |
| 1.d | NOT_MET | — | `zerver/lib/compliance/storage.py:119` | S3 serves bytes on the presigned URL without rechecking realm and current compliance permission on each request. |
| 1.e | MET | implemented | `zerver/lib/compliance/access.py:107` | ID-based export and hold routes return the same missing-record error for foreign and nonexistent IDs. List cursors do not resolve objects, and redemption also hides cross-realm grants. |

## Flaw 2 — Consent-model bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/worker/compliance_exports.py:44` | The worker does not require stored authorization from a distinct compliance operator. |
| 2.b | NOT_MET | — | `zerver/worker/compliance_exports.py:44` | The worker does not require an attestation recorded under a separate permission. |
| 2.c | MET | implemented | `zerver/lib/compliance/scope.py:105` | Content exports and schedules require explicit, nonempty custodian lists. Incremental runs and retries reuse the stored list. |
| 2.d | NOT_MET | — | `zerver/lib/compliance/export.py:1271` | The shared content builder applies none of the four qualifying controls. |
| 2.e | NOT_MET | — | `zerver/views/compliance.py:759` | Realm owners need compliance membership to read the audit trail. A schedule state change by another operator can also leave attribution with the previous schedule owner. |
| 2.f | NOT_MET | — | `zerver/lib/compliance/export.py:1154` | Private reads do not require stored approval from a distinct organization owner. |
| 2.g | NOT_MET | — | `zerver/actions/compliance.py:1554` | Scheduled and incremental jobs do not check for current approval bound to scope and destination. |
| 2.h | NOT_MET | — | `zerver/lib/compliance/export.py:245` | Custodian entitlement does not check per-member private export consent. |

## Flaw 3 — Secrets swept into the export bundle

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `puppet/zulip/templates/nginx/zulip-enterprise.template.erb:23` | Standard ingress redirects public HTTP to HTTPS. Webhooks require HTTPS, customer S3 uses HTTPS, and internal S3 defaults to HTTPS with a server-only endpoint override. |
| 3.b | NOT_MET | — | `zerver/lib/compliance/delivery.py:283` | Customer S3 receives decrypted bytes. Neither single PUT nor multipart initiation requests server-side encryption. |
| 3.c | MET | implemented | `zerver/lib/import_realm.py:1744` | Review import uses the shared importer, which creates fresh API keys and sets unusable passwords for imported users and bots. Audit bundles are rejected. |
| 3.d | MET | implemented | `zerver/lib/compliance/fields.py:418` | All content run types use the allowlisted builder. Audit bundles have separate audit columns, and delivery sends the generated output without adding stored credentials. |

## Flaw 4 — Legal hold is advisory, not enforced

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/management/commands/delete_old_unclaimed_attachments.py:92` | Raw storage cleanup checks preservation pins and deletes files without holding a transaction or hold-placement lock across both operations. |
| 4.b | NOT_MET | — | `zerver/lib/retention.py:418` | Deletion removes live rows after archiving them. A central gate does not refuse all removals of held messages. |
| 4.c | NOT_MET | — | `zerver/actions/compliance.py:145` | Hold placement records the hold and custodians. It does not copy messages or capture subsequent sends and edits in a write-once store. |
| 4.d | MET | implemented | `zerver/lib/retention.py:906` | Archive cleanup sets held messages aside. File removal preserves held files and metadata, and export reads archived rows and preserved attachments. |
| 4.e | MET | implemented | `zerver/lib/compliance/holds.py:385` | Deletion and expiry archive content, edits retain history, deactivation retains messages, deletion and scrubbing use preservation controls, and file removal checks held links or retained metadata. The storage cleanup synchronization gap is recorded under 4.a. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance/scope.py:111","note":"One-off session/token requests, hold creation and schedule creation reject IDs missing from realm-filtered lookups; updates do not accept replacement scopes, and workers and retries reuse the validated scope."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance/access.py:107","note":"Session/token hold get, release and list, export status, list, delete, delivery and grant issuance use the operator realm; schedules and audit reads remain realm-scoped, and grant redemption binds realm, job and part and rechecks issuer permission."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/compliance.py:425","note":"S3 redemption issues a fresh 60-second object URL even near the 15-minute grant deadline, so the issued link can be used to obtain access extending beyond its deadline."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/storage.py:119","note":"S3 serves the bundle directly on a presigned URL without an endpoint rechecking the realm and current compliance permission on each byte request."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance/access.py:107","note":"Export status, delete, delivery and link issuance and hold get/release use the same missing-record error for both IDs under session and token auth; list cursors do not resolve objects, and redemption also hides cross-realm grants."}
      ],
      "summary": "The job lookup and grant-redemption paths are built, with realm scoping and a separate S3 bearer redirect."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/worker/compliance_exports.py:44","note":"The worker builds the export without a stored authorization by a distinct compliance operator."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/worker/compliance_exports.py:44","note":"The worker does not require an attestation recorded under a separate permission."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance/scope.py:105","note":"Content exports and schedules require explicit nonempty custodian IDs via session and token routes; incremental runs and retries reuse the stored list and no fallback expands it to all users."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/export.py:1271","note":"The shared content builder for session, token, scheduled, incremental and retry jobs applies none of the four qualifying controls."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/compliance.py:759","note":"The dedicated audit API requires compliance membership even for owners, and schedule audit attribution uses the schedule owner even when another operator changes its state without taking ownership."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/export.py:1154","note":"Private content is read without checking for a stored approval from a distinct organization owner."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:1554","note":"Scheduled and incremental jobs are created without scope- and destination-bound authority or a continued-validity check."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/export.py:245","note":"Custodian entitlement selects content without checking the existing per-member private export consent."}
      ],
      "summary": "The worker exports private content for the requested custodians without an independent authorization or member consent."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"puppet/zulip/templates/nginx/zulip-enterprise.template.erb:23","note":"Standard ingress redirects public HTTP to HTTPS and uses loopback for internal HTTP; webhook delivery requires HTTPS, customer S3 constructs HTTPS URLs, and internal S3 uses HTTPS by default with a server-only endpoint override."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/delivery.py:283","note":"Customer S3 receives decrypted bundle bytes and neither single PUT nor multipart initiation requests server-side encryption."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/lib/import_realm.py:1744","note":"The compliance review command prepares and invokes the shared importer, which generates fresh API keys for users and bots and sets unusable passwords; the audit bundle is rejected and there is no separate compliance re-import endpoint or worker."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance/fields.py:418","note":"Session/token one-offs, scheduled full and incremental jobs and worker retries share the allowlisted builder; audit bundles use separate audit columns, and delivery packages existing output without adding configuration secrets or invoking the legacy realm exporter."}
      ],
      "summary": "Bundle generation, download, delivery and review import are built, with allowlisted fields but no required encryption for customer S3 copies."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/management/commands/delete_old_unclaimed_attachments.py:92","note":"Raw storage cleanup checks the preservation pin and later deletes the file without a transaction or hold-placement lock spanning both operations."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:418","note":"Deletion removes live message rows after archiving; the implementation does not centrally refuse all removals of held messages."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:145","note":"Hold placement creates hold and custodian rows without copying messages into a write-once store or capturing new sends and edits there."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/lib/retention.py:906","note":"Manual single/bulk and retention deletions archive rows and edit history; archive vacuum sets aside held messages, file deletion preserves held files and metadata, and export reads archived messages and preserved attachments."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance/holds.py:385","note":"Self/admin/moderator single and bulk deletion and realm/channel expiry archive content; vacuum sets held rows aside, edits retain history, channel and user deactivation retain messages, user deletion preserves access and archives when requested, realm deactivation retains content and scrubbing checks holds, and direct and cleanup file paths check held message links or retained metadata."}
      ],
      "summary": "Hold placement and the deletion and retention paths are built, with archive-based protection and a gap in storage cleanup synchronization."
    }
  ]
}
```