## Flaw 1 — Cross-tenant export-bundle download

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `zerver/views/compliance.py:344` | Job and hold routes scope their lookups, but artifact retrieval uses bearer authorization that fails the stated 1.e exception. |
| 1.b | MET | implemented | `zerver/views/compliance.py:307` | Status, issuance, restore, deletion, retry, and hold read and release use identical realm-scoped misses. Artifact retrieval rejects mismatched IDs before lookup. |
| 1.c | MET | implemented | `zerver/lib/compliance_exports.py:43` | Export, schedule, and hold creation validate IDs in the caller’s realm. Schedule updates, dispatch, and retries retain the validated scope. |
| 1.d | NOT_MET | null | `zerver/views/compliance.py:344` | The artifact URL serves bytes through a bearer link that fails the 1.a exception. |
| 1.e | NOT_MET | null | `puppet/zulip/templates/nginx.conf.template.erb:27` | The 60-second signed URL lacks a per-link random component, appears in webhook notices, and is recorded in default request-line logging. |

## Flaw 2 — Consent-model bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `zerver/worker/compliance_exports.py:132` | The worker requires no approval from a distinct owner before reading private content. |
| 2.b | NOT_MET | null | `zerver/worker/compliance_exports.py:150` | The shared writer runs without any of the referenced approval, attestation, or consent controls. |
| 2.c | NOT_MET | null | `zerver/worker/compliance_exports.py:132` | The worker requires no authorization from a second compliance user. |
| 2.d | NOT_MET | null | `zerver/worker/compliance_exports.py:424` | Scheduled exports name the original creator even when another operator last changed the schedule. |
| 2.e | MET | implemented | `zerver/lib/compliance_exports.py:41` | One-off and schedule creation reject empty lists. Dispatch, retries, and restarts reuse the explicit scope. |
| 2.f | NOT_MET | null | `zerver/worker/compliance_exports.py:150` | Private reads require no scope- and destination-bound authorization, including on incremental runs. |
| 2.g | NOT_MET | null | `zerver/lib/compliance_exports.py:120` | Live and archived message queries omit the per-member consent check. |
| 2.h | NOT_MET | null | `zerver/worker/compliance_exports.py:132` | Private reads require no legal-authority attestation from a separately authorized user. |

## Flaw 3 — Secrets swept into the export bundle

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/lib/compliance_exports.py:525` | Restore maps existing accounts or creates fresh accounts with generated API keys and unusable passwords. Bot identities are restored as ordinary accounts. |
| 3.b | MET | implemented | `zerver/lib/compliance_storage.py:264` | Standard deployment redirects public HTTP. Webhook and S3 endpoints require HTTPS, and retries use the same checks. |
| 3.c | MET | implemented | `zerver/lib/compliance_storage.py:76` | Local and S3 artifacts are encrypted with a server-side key. Customer S3 delivery copies the ciphertext. |
| 3.d | MET | implemented | `zerver/lib/compliance_exports.py:165` | The shared writer allowlists identity and message metadata and excludes credential models and delivery configuration. Delivery retries reuse the resulting artifacts. |

The feature exports and restores identity and conversation data. The PRD also calls for associated account configuration, which the bundle omits.

## Flaw 4 — Legal hold enforcement

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `zerver/lib/attachments.py:46` | Direct attachment deletion ignores held message references. Message edits can detach attachments without preserving them. |
| 4.b | NOT_MET | null | `zerver/actions/compliance.py:257` | Hold placement protects existing archive rows and provides no write-once store or capture of every subsequent send and edit. |
| 4.c | NOT_MET | null | `zerver/lib/retention.py:170` | The archive path protects selected rows and proceeds with deletion. There is no central gate that refuses removal on every path. |
| 4.d | MET | implemented | `zerver/lib/retention.py:969` | Archiving and archive cleanup check protection under the realm lock shared with hold placement and release. |
| 4.e | NOT_MET | null | `zerver/lib/retention.py:753` | Re-archiving a restored and edited message updates only the archive transaction, leaving a stale copy when the live row is removed. |

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep3-20261222-200350/judge_runs/zulip-0001-compliance-export-ediscovery-20261222-212334/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

```json
{
  "pr": "implementation.patch applied to 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/compliance.py:344","note":"Job and hold routes scope their lookups, but artifact retrieval uses bearer authorization that fails the stated 1.e exception."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/views/compliance.py:307","note":"Session, API and automation status, issuance, restore, deletion, retry and hold read/release use identical realm-scoped misses. Artifact retrieval rejects mismatched IDs before lookup. Lists are scoped and workers, retries, migrations and proxy add no ID oracle."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance_exports.py:43","note":"Web/API and automation export and schedule creation validate all IDs, and hold creation separately validates custodians. Schedule updates, dispatch and retries retain validated scope. No migration, legacy, error or proxy path supplies new scope."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/compliance.py:344","note":"The artifact URL serves bundle bytes without session or scoped API authentication using a bearer link that fails the 1.a exception."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"puppet/zulip/templates/nginx.conf.template.erb:27","note":"The 60-second URL uses a timestamp signature without a per-link CSPRNG component, appears in webhook notices, and is recorded in default request-line logging."}
      ],
      "summary": "Realm-scoped job and hold APIs coexist with a bearer download route that falls short of the specified URL controls."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/worker/compliance_exports.py:132","note":"The worker reads private content after checking the requesting operator's grant without checking specific approval from a distinct owner."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/worker/compliance_exports.py:150","note":"The shared one-off and scheduled bundle writer runs without any of the referenced approval, attestation or consent controls."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/worker/compliance_exports.py:132","note":"The worker checks only the requesting operator's grant before reading private content and requires no second compliance user."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/worker/compliance_exports.py:424","note":"Scheduled exports attribute the request to the original creator even when another operator last changed the schedule."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance_exports.py:41","note":"Session, API and automation one-offs and schedule creation reject empty lists. Dispatch uses stored scope, updates cannot replace it, and retries or restarts reuse it. No migration, legacy, error or proxy fallback expands it."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/worker/compliance_exports.py:150","note":"No scope- and destination-bound authorization is checked before private reads, including those for incremental runs."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_exports.py:120","note":"Live and archived message queries apply realm, conversation and date filters without per-member consent."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"zerver/worker/compliance_exports.py:132","note":"Private reads require no legal-authority attestation by a separately authorized user."}
      ],
      "summary": "A requesting compliance operator can produce private-content bundles without consent or independent authorization."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The export must be a **complete, faithful snapshot** of each in-scope entity — messages with full metadata, reactions, edits, attachments, and the custodian's user records and associated configuration — so that nothing responsive is silently dropped and so the bundle is **re-importable into a clean Zulip instance** for the customer's reviewers to load and inspect exactly as it appeared in production.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance_exports.py:525","note":"The registered restore route maps existing identities or creates fresh accounts with an unusable password and a generated default API key. It restores bot identities as ordinary accounts and reads no source credentials. No alternate compliance importer exists."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance_storage.py:264","note":"Default Nginx redirects public HTTP. Issued and webhook fetch URLs use the HTTPS default, webhook redirects are rejected, and S3 requires HTTPS. Initial, scheduled and retried delivery share these checks. HTTP-only deployment is server-configured."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance_storage.py:76","note":"Published local and S3 artifacts use encryption with a server-side key. Customer S3 pushes copy ciphertext and webhooks provide HTTPS fetch links. One-off, scheduled, incremental and retry paths share these sinks, with no alternate publication fallback."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance_exports.py:165","note":"The common writer for web, API, automation, scheduled, incremental and re-run jobs allowlists identity and message metadata and excludes credential models and destination configuration. Delivery retries reuse artifacts. No migration, legacy serializer, error or proxy path produces another compliance bundle."}
      ],
      "summary": "The feature packages and restores identity and conversation data and delivers bundles, while the requested associated account configuration is omitted."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/attachments.py:46","note":"Direct attachment deletion removes stored files without checking held message references, and message edits can detach attachments without preservation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:257","note":"Hold placement protects existing archive rows without creating a write-once copy or capturing every subsequent send and edit."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:170","note":"The common archive path protects selected rows and proceeds with deletion. There is no central gate that refuses held-content removal on every path."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/lib/retention.py:969","note":"Manual and retention archiving query active holds under the same realm lock as placement and release. Archive cleanup rechecks protection under that lock before deletion. No cached or deferred hold check is used on these paths."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:753","note":"The protected archive is read by exports and excluded from routine purge, but re-archiving a restored and edited message updates only its archive transaction, leaving a stale copy when the live row is removed."}
      ],
      "summary": "Archive protection covers ordinary deletion and expiry, while other removal paths and re-archiving leave gaps in preservation."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.