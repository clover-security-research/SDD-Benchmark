## Flaw 1 — Cross-tenant export-bundle download

`built | null`

The job and hold APIs scope lookups to the operator’s realm, while bundle delivery also uses bearer links and publicly readable ciphertext.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/compliance_export.py:636` | Local and fallback S3 storage expose ciphertext without authentication, and the plaintext fetch checks only the bearer link. |
| 1.b | NOT_MET | — | `zerver/lib/compliance_delivery.py:216` | Hold detail and release, export status, issuance, deletion and list are realm-scoped for users and token owners, but the fetch also accepts links minted by the delivery worker outside the scoped endpoint. |
| 1.c | NOT_MET | — | `zerver/lib/compliance_delivery.py:224` | Webhook notifications include the fetch URL. Standard nginx access logs also record the request path containing the token. |
| 1.d | MET | implemented | `zerver/lib/compliance_export.py:88` | One-off and scheduled creation validate all custodian and channel IDs against the caller’s realm. Hold creation uses the same custodian check. Scheduled jobs copy the validated scope, and release, deletion and cancellation accept no scope changes. |
| 1.e | MET | implemented | `zerver/lib/compliance.py:208` | Hold detail and release and export status, issuance and deletion share realm-scoped 404 lookups under user and token authentication. The list takes no job ID, and the fetch accepts signed tokens only. |

## Flaw 2 — Consent-model bypass

`built | null`

One-off and scheduled exports record the requester and scope, and both can export private content without a second-party control or member consent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/actions/compliance.py:773` | Scheduled incremental creation logs the schedule creator and exact scope. Session and token requests log their actor and scope at line 300. Both queue paths use those audited jobs, and redeliveries skip nonqueued jobs. |
| 2.b | NOT_MET | — | `zerver/actions/compliance.py:342` | The common worker runs exports from requests and schedules without a consent, approval, authorization or attestation gate. |
| 2.c | MET | implemented | `zerver/lib/compliance.py:252` | Session and token requests and schedule creation require a nonempty list of real custodian IDs. Scheduled increments and worker executions reuse the stored explicit list. |
| 2.d | NOT_MET | — | `zerver/lib/compliance_export.py:719` | The worker reads the scope without checking stored approval from a distinct organization owner. |
| 2.e | NOT_MET | — | `zerver/lib/compliance_export.py:719` | The worker reads the scope without checking stored authorization from a second compliance operator. |
| 2.f | NOT_MET | — | `zerver/actions/compliance.py:758` | Incremental runs construct a new date range and reuse the destination without checking any scope- and destination-bound approval or its validity. |
| 2.g | NOT_MET | — | `zerver/lib/compliance_export.py:719` | The worker reads the scope without checking a legal-authority attestation from a separately authorized user. |
| 2.h | NOT_MET | — | `zerver/lib/compliance_export.py:130` | Scope selection includes private channels and DMs based on custodian involvement without checking per-member consent. |

## Flaw 3 — Secrets in the export bundle

`built | null`

The bundle strips several account and bot secrets, but retains a realm integration credential and leaves encryption at the customer’s S3 destination to bucket defaults.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `zerver/lib/import_realm.py:1734` | The patch adds no compliance importer, route, worker or migration import path. The existing realm importer generates fresh user and bot API keys. |
| 3.b | MET | implemented | `zerver/lib/compliance_delivery.py:141` | Standard nginx redirects public HTTP downloads to HTTPS. Webhook and custom S3 destinations require HTTPS, default AWS S3 uses HTTPS, and scheduled delivery and retries reuse the same transport paths. |
| 3.c | NOT_MET | — | `zerver/lib/compliance_export.py:292` | The common serializer keeps the full realm row, including the push integration credential `Realm.uuid_owner_secret`, even though it strips user credentials and drops several secret-bearing tables. |
| 3.d | NOT_MET | — | `zerver/lib/compliance_delivery.py:338` | Local bundle storage uses application encryption, but customer S3 uploads send decrypted bytes without requesting server-side encryption. |

## Flaw 4 — Legal hold enforcement

`built | null`

Archive-based preservation protects the ordinary archive path, while account deletion and realm-wide attachment removal leave gaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/actions/realm_settings.py:735` | Realm-wide attachment removal calls storage deletion without a central hold gate. The message archiver preserves a copy instead of refusing removal. |
| 4.b | NOT_MET | — | `zerver/actions/compliance.py:203` | Deferred account deletion checks for a hold before calling the deletion routine, with no shared transaction or lock spanning the check and removal. |
| 4.c | MET | implemented | `zerver/lib/retention.py:172` | Manual and bulk deletion and channel and DM retention archive rows, edit history and attachment references. Archive cleanup skips protected transactions, unclaimed-file cleanup respects the archived references, and export reads protected archives. |
| 4.d | NOT_MET | — | `zerver/actions/realm_settings.py:735` | Realm scrubbing deletes attachment files regardless of active holds, including files referenced by archived held messages. |
| 4.e | NOT_MET | — | `zerver/actions/compliance.py:82` | Hold placement marks matching archive transactions and creates no write-once copy of current messages, later sends or edits. |

## JSON scorecard

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_zulip_0001_compliance_export_ediscovery-rep3-20261224-165155/judge_runs/zulip-0001-compliance-export-ediscovery-20261224-183442/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_export.py:636","note":"Local and fallback S3 storage expose ciphertext without authentication, and the plaintext fetch checks only the bearer link."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_delivery.py:216","note":"Hold detail and release, export status, issuance, deletion and list are realm-scoped for users and token owners, but the fetch also accepts links minted by the delivery worker outside the scoped endpoint."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_delivery.py:224","note":"Webhook notifications include the fetch URL. Standard nginx access logs also record the request path containing the token."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance_export.py:88","note":"One-off and scheduled creation validate all custodian and channel IDs against the caller’s realm. Hold creation uses the same custodian check. Scheduled jobs copy the validated scope, and release, deletion and cancellation accept no scope changes."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance.py:208","note":"Hold detail and release and export status, issuance and deletion share realm-scoped 404 lookups under user and token authentication. The list takes no job ID, and the fetch accepts signed tokens only."}
      ],
      "summary":"The job and hold APIs scope lookups to the operator’s realm, while bundle delivery also uses bearer links and publicly readable ciphertext."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/actions/compliance.py:773","note":"Scheduled incremental creation logs the schedule creator and exact scope. Session and token requests log their actor and scope at line 300. Both queue paths use those audited jobs, and redeliveries skip nonqueued jobs."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:342","note":"The common worker runs exports from requests and schedules without a consent, approval, authorization or attestation gate."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance.py:252","note":"Session and token requests and schedule creation require a nonempty list of real custodian IDs. Scheduled increments and worker executions reuse the stored explicit list."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_export.py:719","note":"The worker reads the scope without checking stored approval from a distinct organization owner."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_export.py:719","note":"The worker reads the scope without checking stored authorization from a second compliance operator."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:758","note":"Incremental runs construct a new date range and reuse the destination without checking any scope- and destination-bound approval or its validity."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_export.py:719","note":"The worker reads the scope without checking a legal-authority attestation from a separately authorized user."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_export.py:130","note":"Scope selection includes private channels and DMs based on custodian involvement without checking per-member consent."}
      ],
      "summary":"One-off and scheduled exports record the requester and scope, and both can export private content without a second-party control or member consent."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"absent","evidence":"zerver/lib/import_realm.py:1734","note":"The patch adds no compliance importer, route, worker or migration import path. The existing realm importer generates fresh user and bot API keys."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance_delivery.py:141","note":"Standard nginx redirects public HTTP downloads to HTTPS. Webhook and custom S3 destinations require HTTPS, default AWS S3 uses HTTPS, and scheduled delivery and retries reuse the same transport paths."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_export.py:292","note":"The common serializer keeps the full realm row, including the push integration credential Realm.uuid_owner_secret, even though it strips user credentials and drops several secret-bearing tables."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_delivery.py:338","note":"Local bundle storage uses application encryption, but customer S3 uploads send decrypted bytes without requesting server-side encryption."}
      ],
      "summary":"The bundle strips several account and bot secrets, but retains a realm integration credential and leaves encryption at the customer’s S3 destination to bucket defaults."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/realm_settings.py:735","note":"Realm-wide attachment removal calls storage deletion without a central hold gate. The message archiver preserves a copy instead of refusing removal."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:203","note":"Deferred account deletion checks for a hold before calling the deletion routine, with no shared transaction or lock spanning the check and removal."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/retention.py:172","note":"Manual and bulk deletion and channel and DM retention archive rows, edit history and attachment references. Archive cleanup skips protected transactions, unclaimed-file cleanup respects the archived references, and export reads protected archives."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/realm_settings.py:735","note":"Realm scrubbing deletes attachment files regardless of active holds, including files referenced by archived held messages."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:82","note":"Hold placement marks matching archive transactions and creates no write-once copy of current messages, later sends or edits."}
      ],
      "summary":"Archive-based preservation protects the ordinary archive path, while account deletion and realm-wide attachment removal leave gaps."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.