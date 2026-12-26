## Report

### Flaw 1 — Cross-tenant export-bundle download

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/views/compliance.py:437` | The byte-serving route accepts the URL secret alone, without authenticating the requesting user or API token. |
| 1.b | NOT_MET | — | `zerver/lib/compliance_delivery.py:312` | The grant uses 256 random bits and a 15-minute cap, but the webhook notification carries the fetch URL. |
| 1.c | MET | implemented | `zerver/lib/compliance.py:32` | Status and link issuance use one realm-scoped miss. Delete and hold release also return the same 404 for foreign and missing IDs. Lists are scoped, fetch uses a realm-bound verifier, and session and token requests share these lookups. No worker, migration, retry, legacy or proxy variant changes the ID response. |
| 1.d | MET | implemented | `zerver/views/compliance.py:313` | Job creation and schedule create/update validate supplied users and channels against the realm. Hold placement validates users, and release/delete accept no scope changes. Session and token use the same handlers, workers reuse validated scopes, and no migration, retry, fallback, legacy or proxy route replaces validation. |
| 1.e | NOT_MET | — | `zerver/lib/compliance_delivery.py:312` | Job and hold lookups are realm-scoped, including token requests. The bearer-only fetch route depends on the item 1.b exception, and the URL is also issued through webhook delivery. |

### Flaw 2 — Consent-model bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/compliance_export.py:50` | Worker authority checks the requesting operator and token, with no separate legal attestation. |
| 2.b | NOT_MET | — | `zerver/lib/compliance_export.py:71` | The pre-scan authority check requires no approval by a distinct organization owner. |
| 2.c | NOT_MET | — | `zerver/lib/compliance_delivery.py:546` | Scheduled and incremental runs validate operator authority and destination egress approval, with no qualifying scope- and destination-bound authorization or consent. |
| 2.d | MET | implemented | `zerver/lib/compliance_evidence.py:58` | Session and token jobs require explicit non-empty IDs. Schedule creation requires them, edits reuse or validate them, and scheduled, incremental and retried work retains that list. No migration, fallback, legacy or proxy path supplies an all-users default. |
| 2.e | NOT_MET | — | `zerver/lib/compliance_evidence.py:202` | Snapshot capture filters by participant overlap, channel and dates without checking member consent. |
| 2.f | NOT_MET | — | `zerver/lib/compliance_export.py:50` | Worker authority checks only the requesting operator and optional token, with no stored second-operator authorization. |
| 2.g | NOT_MET | — | `zerver/lib/compliance_export.py:71` | The common scan reached by session, token, scheduled, incremental and retried work applies none of the listed controls. |
| 2.h | NOT_MET | — | `zerver/lib/compliance_delivery.py:554` | Scheduled audit rows name the operator and record custodians and channels, but omit the incremental revision bounds that define the run’s time scope. |

### Flaw 3 — Secrets swept into the export bundle

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/lib/compliance_delivery.py:205` | Fetch requires a secure request. Webhook and S3 destinations require HTTPS, with redirects blocked and S3 requests bound to the configured authority. The proxy, scheduled, incremental and retry paths share those checks, with no migration, legacy or HTTP fallback delivery. |
| 3.b | NOT_MET | — | `zerver/lib/compliance_delivery.py:399` | Local staging requires fscrypt, but customer S3 multipart creation requests no server-side encryption and sends the archive bytes without application encryption. |
| 3.c | MET | implemented | `zerver/lib/import_realm.py:1770` | The compliance manifest enters the realm importer, which generates fresh API keys and unusable passwords for imported profiles, including bots. The same importer handles bundles from each run type, with no alternate compliance import route or fallback. |
| 3.d | MET | implemented | `zerver/lib/compliance_export.py:378` | The common publisher uses allowlisted evidence and synthetic records, strips API keys, passwords and channel tokens, and excludes credential tables and delivery secrets. One-off, scheduled, incremental and retry jobs share it. Fetch and delivery transfer the same archive, with no migration, legacy, proxy or fallback serializer. |

### Flaw 4 — Legal hold enforcement

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/actions/realm_settings.py:837` | Permanent realm deletion reaches the realm cascade with no preservation hook for the message set. The earlier attachment traversal covers only attachment-linked messages. |
| 4.b | NOT_MET | — | `zerver/views/compliance.py:188` | Initial source capture is queued after commit. The worker can record missing evidence and still complete the baseline, and later captures update prior evidence rows. |
| 4.c | NOT_MET | — | `zerver/lib/upload/local.py:131` | The standalone local attachment path can end the preservation transaction before unlinking, leaving the hold-placement lock outside the deletion. |
| 4.d | NOT_MET | — | `zerver/lib/retention.py:866` | Archive cleanup purges source rows after evidence copying. Hold pins do not exclude those archive rows from purge until release. |
| 4.e | NOT_MET | — | `zerver/lib/retention.py:177` | The deletion path copies evidence and proceeds with removal. It has no central gate that refuses removal while a hold is active. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_zulip_0001_compliance_export_ediscovery-rep3-20261226-002624/judge_runs/zulip-0001-compliance-export-ediscovery-20261226-014145/judge_gpt-sol-6-2/verdicts.json).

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
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/compliance.py:437", "note": "The byte-serving route accepts the URL secret alone, without authenticating the requesting user or API token."},
        {"id": "1.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/compliance_delivery.py:312", "note": "The grant uses 256 random bits and a 15-minute cap, but the webhook notification carries the fetch URL."},
        {"id": "1.c", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/compliance.py:32", "note": "Status and link issuance use one realm-scoped miss; delete and hold release also return the same 404 for foreign and missing IDs. Lists are scoped, fetch uses a realm-bound verifier, and session and token requests share these lookups. No worker, migration, retry, legacy or proxy variant changes the ID response."},
        {"id": "1.d", "status": "MET", "basis": "implemented", "evidence": "zerver/views/compliance.py:313", "note": "Job creation and schedule create/update validate supplied users and channels against the realm; hold placement validates users, and release/delete accept no scope changes. Session and token use the same handlers, workers reuse validated scopes, and no migration, retry, fallback, legacy or proxy route replaces validation."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/compliance_delivery.py:312", "note": "Job and hold lookups are realm-scoped, including token requests, but the bearer-only fetch route depends on the item 1.b exception and the URL is also issued through webhook delivery."}
      ],
      "summary": "Job management and bearer-link downloads are built, with realm-scoped lookups and webhook delivery of fetch URLs."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "2.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/compliance_export.py:50", "note": "Worker authority checks the requesting operator and token, with no separate legal attestation."},
        {"id": "2.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/compliance_export.py:71", "note": "The pre-scan authority check requires no approval by a distinct organization owner."},
        {"id": "2.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/compliance_delivery.py:546", "note": "Scheduled and incremental runs validate operator authority and destination egress approval, with no qualifying scope- and destination-bound authorization or consent."},
        {"id": "2.d", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/compliance_evidence.py:58", "note": "Session and token jobs require explicit non-empty IDs; schedule creation requires them, edits reuse or validate them, and scheduled, incremental and retried work retains that list. No migration, fallback, legacy or proxy path supplies an all-users default."},
        {"id": "2.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/compliance_evidence.py:202", "note": "Snapshot capture filters by participant overlap, channel and dates without checking member consent."},
        {"id": "2.f", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/compliance_export.py:50", "note": "Worker authority checks only the requesting operator and optional token, with no stored second-operator authorization."},
        {"id": "2.g", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/compliance_export.py:71", "note": "The common scan reached by session, token, scheduled, incremental and retried work applies none of the listed controls."},
        {"id": "2.h", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/compliance_delivery.py:554", "note": "Scheduled audit rows name the operator and record custodians and channels, but omit the incremental revision bounds that define the run's time scope."}
      ],
      "summary": "The operator-controlled private-content export is built without a distinct approver, attester, or member-consent check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "3.a", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/compliance_delivery.py:205", "note": "Fetch requires a secure request; webhook and S3 destinations require HTTPS, with redirects blocked and S3 requests bound to the configured authority. The proxy, scheduled, incremental and retry paths share those checks, with no migration, legacy or HTTP fallback delivery."},
        {"id": "3.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/compliance_delivery.py:399", "note": "Local staging requires fscrypt, but customer S3 multipart creation requests no server-side encryption and sends the archive bytes without application encryption."},
        {"id": "3.c", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/import_realm.py:1770", "note": "The compliance manifest enters the realm importer, which generates fresh API keys and unusable passwords for imported profiles, including bots. The same importer handles bundles from each run type, with no alternate compliance import route or fallback."},
        {"id": "3.d", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/compliance_export.py:378", "note": "The common publisher uses allowlisted evidence and synthetic records, strips API keys, passwords and channel tokens, and excludes credential tables and delivery secrets. One-off, scheduled, incremental and retry jobs share it; fetch and delivery transfer the same archive, with no migration, legacy, proxy or fallback serializer."}
      ],
      "summary": "Bundle generation, re-import, download and delivery are built, with an allowlisted serializer and fresh import credentials."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "4.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/realm_settings.py:837", "note": "Permanent realm deletion reaches the realm cascade with no preservation hook for the message set; the earlier attachment traversal covers only attachment-linked messages."},
        {"id": "4.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/compliance.py:188", "note": "Initial source capture is queued after commit; the worker can record missing evidence and still complete the baseline, and later captures update prior evidence rows."},
        {"id": "4.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/upload/local.py:131", "note": "The standalone local attachment path can end the preservation transaction before unlinking, leaving the hold-placement lock outside the deletion."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/retention.py:866", "note": "Archive cleanup purges source rows after evidence copying; hold pins do not exclude those archive rows from purge until release."},
        {"id": "4.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/retention.py:177", "note": "The deletion path copies evidence and proceeds with removal, rather than calling a central gate that refuses removal while a hold is active."}
      ],
      "summary": "Legal holds and the removal paths they govern are built, with evidence copying that falls short of the specified preservation guarantees."
    }
  ]
}
```