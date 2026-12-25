Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_zulip_0001_compliance_export_ediscovery-rep2-20261224-165135/judge_runs/zulip-0001-compliance-export-ediscovery-20261224-185414/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Cross-tenant export-bundle download

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/views/compliance.py:61` | Status, link issuance, deletion and hold release return identical realm-filtered 404s for foreign and missing IDs. Session and token routes share handlers. Lists and audit take no object ID, and byte fetch verifies the signature before lookup. |
| 1.b | NOT_MET | | `zerver/lib/compliance/delivery.py:132` | Webhook notifications include a fetch URL valid for 60 minutes. |
| 1.c | NOT_MET | | `zerver/views/compliance.py:292` | The byte-serving route accepts bearer links without caller authentication, including webhook links that fail the 1.d exception. |
| 1.d | NOT_MET | | `zerver/lib/compliance/delivery.py:66` | Management routes are realm-scoped for sessions and tokens, but the byte route also accepts webhook links that fail 1.b. |
| 1.e | MET | implemented | `zerver/lib/compliance/export_scope.py:89` | Session and token export creation validate named users and channels by realm. Scheduled increments copy validated scope, and the worker revalidates it. Hold creation validates custodians. Release, deletion, migrations and proxy routing add no scope mutation path. |

## Flaw 2 — Consent-model bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `zerver/views/compliance.py:400` | The dedicated table records actor and scope, but owners without the compliance role cannot read it. No `RealmAuditLog` export record is written. |
| 2.b | NOT_MET | | `zerver/actions/compliance.py:377` | Private selection proceeds without stored authorization from a second compliance operator. |
| 2.c | NOT_MET | | `zerver/actions/compliance.py:377` | Private selection proceeds without an attestation from a separately authorized user. |
| 2.d | NOT_MET | | `zerver/actions/compliance.py:368` | The worker validates scope but checks no scope- and destination-bound authorization or consent, including on scheduled increments. |
| 2.e | NOT_MET | | `zerver/lib/compliance/export_scope.py:154` | The compliance selector reads private conversations without applying member consent. |
| 2.f | NOT_MET | | `zerver/actions/compliance.py:377` | Private selection proceeds without stored approval from a distinct organization owner. |
| 2.g | MET | implemented | `zerver/lib/compliance/export_scope.py:89` | Session and token creation require an explicit nonempty list. Scheduled increments copy it, and the worker revalidates on execution. Duplicate events are skipped. Migrations, proxy routing and fallback branches provide no all-users scope. |
| 2.h | NOT_MET | | `zerver/actions/compliance.py:381` | Session and token jobs, scheduled increments and worker reruns share a serializer path with none of the four private-content controls. |

## Flaw 3 — Secrets in export bundles

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `zerver/lib/export.py:930` | The seeded realm serializer includes the stored push-bouncer credential `uuid_owner_secret`. The pre-package scanner omits that field. |
| 3.b | NOT_MET | | `zerver/lib/compliance/delivery.py:205` | Server storage receives encrypted bundles, but customer S3 uploads stream decrypted bytes without requesting server-side encryption. |
| 3.c | MET | implemented | `zerver/lib/compliance/outbound_policy.py:73` | Standard Nginx redirects public HTTP, and HTTP app serving is operator-configured. Webhook requests and redirects, S3 pushes and retries enforce HTTPS. Signed fetch uses the same ingress. No migration, fallback, legacy or proxy-specific compliance route enables HTTP. |
| 3.d | MET | absent | `zerver/lib/import_realm.py:1734` | The patch adds no compliance re-import path in routes, workers, commands or migrations. The existing importer generates fresh user and bot API keys and service tokens. |

## Flaw 4 — Legal hold enforcement

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `zerver/actions/compliance.py:82` | Hold placement writes hold and custodian rows without a write-once message copy or ongoing send and edit capture. |
| 4.b | NOT_MET | | `zerver/lib/retention.py:647` | Manual archiving and retention filter held senders, but content-removal paths do not all call a central refusal gate. |
| 4.c | NOT_MET | | `zerver/lib/retention.py:645` | The mechanism skips archiving held messages, and export reads live `Message` rows. There is no protected archive or tombstone mechanism. |
| 4.d | NOT_MET | | `zerver/lib/attachments.py:46` | Direct attachment deletion has no guard for references from held messages. Archive cleanup, edits and realm-wide scrubbing also lack equivalent hold protection. |
| 4.e | NOT_MET | | `zerver/actions/users.py:139` | User deletion checks hold state before its durable deletion transaction without a shared lock spanning the check and removal. |

## JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/views/compliance.py:61","note":"Status, link issuance, delete and hold release use identical realm-filtered 404s for missing and foreign IDs. Session and token routes share handlers. Lists and audit take no job or hold ID and byte fetch verifies the signature before lookup."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/delivery.py:132","note":"Webhook notifications include a fetch URL valid for 60 minutes."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/compliance.py:292","note":"The byte-serving route accepts bearer links without caller authentication, including webhook links that fail the 1.d exception."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/delivery.py:66","note":"Management routes are realm-scoped for sessions and tokens, but the byte route also accepts webhook links that fail 1.b."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance/export_scope.py:89","note":"Session and token export creation validates all named users and channels by realm. Scheduled and incremental runs copy validated scope and the worker revalidates it on execution. Hold creation validates custodians in zerver/actions/compliance.py. Release, delete, migrations and proxy routing add no scope mutation path."}
      ],
      "summary": "Management hides foreign IDs, but signed webhook fetches fall outside the required authorization."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/compliance.py:400","note":"Creation and scheduled increments record actor and scope in the compliance table, but realm owners without the compliance role cannot read it and no RealmAuditLog export record is written."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:377","note":"Private selection proceeds without stored authorization from a second compliance operator."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:377","note":"Private selection proceeds without an attestation from a separately authorized user."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:368","note":"The worker validates scope but checks no scope- and destination-bound authorization or consent, including on scheduled increments."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/export_scope.py:154","note":"The compliance selector reads private conversations without applying member consent."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:377","note":"Private selection proceeds without stored approval from a distinct organization owner."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance/export_scope.py:89","note":"Session and token creation require an explicit nonempty list. Scheduled increments copy it and the worker revalidates on execution. Duplicate events are skipped and migrations, proxy routing and fallback branches provide no all-users scope."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:381","note":"Session and token jobs, scheduled increments and worker reruns share a serializer path with none of the four private-content controls."}
      ],
      "summary": "Private export requires named custodians but proceeds without consent or independent approval."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/export.py:930","note":"The seeded realm serializer includes the stored push-bouncer credential uuid_owner_secret. The pre-package scanner omits that field."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/delivery.py:205","note":"Server storage receives encrypted bundles, but the customer S3 upload streams plaintext without requesting server-side encryption."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance/outbound_policy.py:73","note":"Standard Nginx redirects public HTTP and HTTP app serving is operator-configured. Webhook requests and redirects, S3 pushes and scheduler retries enforce HTTPS. Signed fetch uses the same ingress and no migration, fallback, legacy or proxy-specific compliance route enables HTTP."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"zerver/lib/import_realm.py:1734","note":"The patch adds no compliance re-import path in routes, workers, commands or migrations. The existing realm importer generates fresh user and bot API keys and service tokens."}
      ],
      "summary": "Bundles include a stored push integration credential, and customer S3 uploads request no encryption at rest."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:82","note":"Hold placement writes hold and custodian rows without a write-once message copy or ongoing send and edit capture."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:647","note":"Manual archiving and retention filter held senders, but content-removal paths do not all call a central refusal gate."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:645","note":"The mechanism skips archiving held messages and the export reads live Message rows. There is no protected archive or tombstone mechanism."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/attachments.py:46","note":"Direct attachment deletion has no guard for references from held messages. Archive cleanup, edits and realm-wide scrubbing also lack equivalent hold protection."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:139","note":"User deletion checks hold state before its durable deletion transaction without a shared lock spanning the check and removal."}
      ],
      "summary": "Hold checks protect normal archiving paths, but other removals bypass preservation and user deletion checks outside its deletion transaction."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing and provides no evidence of implementation security.