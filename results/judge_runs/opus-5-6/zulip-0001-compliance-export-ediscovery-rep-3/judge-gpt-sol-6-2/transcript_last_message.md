## Flaw 1 — Cross-tenant export-bundle download

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/views/compliance.py:571` | Management routes check realm and permission. Byte delivery accepts a bearer grant whose URL fails the explicit 1.d exception. |
| 1.b | NOT_MET | — | `zerver/views/compliance.py:575` | The public byte-serving route accepts the bearer URL without a downloader session or compliance API token. |
| 1.c | MET | implemented | `zerver/lib/compliance/export.py:188` | Export and schedule creation validate custodian and channel realms. Hold placement validates custodian realms. Mutations preserve scope and retries reuse it. |
| 1.d | NOT_MET | — | `puppet/zulip/templates/nginx.conf.template.erb:27` | Nginx logs the request path containing the five-minute grant. Issuance adds no independent per-link random value. |
| 1.e | MET | implemented | `zerver/views/compliance.py:373` | Export, hold, and grant lookups return the same 404 body for foreign and missing objects. |

## Flaw 2 — Consent-model bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/compliance/export_queue.py:212` | The worker checks the responsible operator’s permission without a distinct compliance approver. |
| 2.b | NOT_MET | — | `zerver/lib/compliance/export_queue.py:357` | The worker selects private content without checking member consent. |
| 2.c | NOT_MET | — | `zerver/actions/compliance.py:981` | A schedule destination can change without invalidating a scope-and-destination-bound authorization. |
| 2.d | NOT_MET | — | `zerver/actions/compliance.py:1079` | Scheduled export requests are audited under `SYSTEM_ACTOR`. Schedule edits also leave the stored responsible operator unchanged. |
| 2.e | NOT_MET | — | `zerver/lib/compliance/export_queue.py:357` | The shared private-content path applies none of the listed controls. |
| 2.f | MET | implemented | `zerver/views/compliance.py:150` | Session, token, and schedule creation require a non-empty custodian list. Scheduled runs, retries, and recovery reuse stored scope. |
| 2.g | NOT_MET | — | `zerver/lib/compliance/export_queue.py:212` | The worker lacks a separately permissioned legal-authority attestation check. |
| 2.h | NOT_MET | — | `zerver/lib/compliance/export_queue.py:212` | The worker lacks a stored approval check for a distinct organization owner. |

## Flaw 3 — Secrets swept into the export bundle

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/lib/compliance/fields.py:595` | Bundle production uses the allowlisted exporter. Custodian snapshots and system-bot records supply selected fields only. |
| 3.b | MET | implemented | `zerver/lib/compliance/outbound.py:141` | Webhook and S3 delivery enforce HTTPS. Downloads use Zulip’s standard HTTPS redirect and loopback configuration. |
| 3.c | MET | implemented | `zerver/lib/import_realm.py:1765` | The importer generates fresh user and bot API keys, sets unusable passwords, and regenerates any imported service tokens. |
| 3.d | NOT_MET | — | `zerver/lib/compliance/delivery.py:174` | Customer S3 delivery uploads decrypted bytes without requesting server-side encryption. |

## Flaw 4 — Legal hold enforcement

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/actions/compliance.py:356` | Hold placement records custodians and snapshots profile and attachment metadata without copying messages to a write-once store. |
| 4.b | NOT_MET | — | `zerver/lib/upload/__init__.py:389` | File cleanup checks preservation pins and deletes bytes without a hold-placement lock spanning both operations. |
| 4.c | NOT_MET | — | `zerver/actions/realm_settings.py:796` | The realm-erasure override permits deletion of preservation data and attachments during an active hold. |
| 4.d | MET | implemented | `zerver/lib/retention.py:975` | Normal removal archives messages. Hold-aware purge protects retained rows and attachments, and the exporter reads them. |
| 4.e | NOT_MET | — | `zerver/lib/retention.py:183` | Normal removal archives and deletes live rows without a central gate that refuses all removal under an active hold. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/compliance.py:571","note":"Management routes check the caller's realm and permission, but byte delivery accepts a bearer grant without caller authentication and the link fails the explicit 1.d exception."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/compliance.py:575","note":"The public byte-serving route accepts the bearer URL without a session or compliance API token from the downloader."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance/export.py:188","note":"Session and token export creation and schedule creation reject foreign or missing custodians and channels. Hold placement checks custodians against its realm. Schedule changes and redelivery cannot change scope, and retries reuse validated scope."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"puppet/zulip/templates/nginx.conf.template.erb:27","note":"The five-minute grant appears in nginx's logged request path. Grant issuance also adds no independent per-link random value."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/views/compliance.py:373","note":"Session and token status, link and redirect routes, export mutations, hold read and release, and public and internal grant queries use the same 404 body for foreign and missing objects. Lists are realm-filtered and webhook fetches use the same API route."}
      ],
      "summary": "Realm-scoped management lookups use a common refusal, while byte delivery accepts a logged bearer URL."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/export_queue.py:212","note":"The worker checks the responsible operator's permission without a distinct compliance approver."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/export_queue.py:357","note":"The worker selects responsive private content from stored scope without checking member consent."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:981","note":"A schedule destination can change without invalidating any scope-and-destination-bound authorization."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:1079","note":"The scheduled export request audit entry uses SYSTEM_ACTOR even though the job stores an operator, and a schedule edit does not update that operator."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/export_queue.py:357","note":"The shared private-content path used by session, token, scheduled, incremental and retried jobs applies none of the listed controls."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/views/compliance.py:150","note":"Session and token creation and schedule creation require a non-empty integer list. Scheduled full and incremental runs, retries and worker recovery reuse stored scope, and migrations and legacy exports supply no alternate compliance default."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/export_queue.py:212","note":"The worker has no separately permissioned legal-authority attestation check."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/export_queue.py:212","note":"The worker has no stored approval check for a distinct organization owner."}
      ],
      "summary": "Private exports require named custodians and the operator's permission, with no independent authorization or per-member consent check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance/fields.py:595","note":"One-off, full and incremental scheduled jobs and retries or restarts share the allowlisted exporter. Custodian snapshots and legacy system-bot records supply selected fields only. Delivery reuses the bundle, and migrations do not produce bundles."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance/outbound.py:141","note":"Webhook and S3 sends and retries share HTTPS-only transport and refuse redirects. Session and token downloads use the standard nginx HTTPS redirect and loopback configuration, and schedules and recovery use the same delivery paths."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/lib/import_realm.py:1765","note":"The shared importer assigns fresh API keys and unusable passwords to imported users and bots. Cross-realm bot stubs map to local identities and the optional service import generates fresh tokens."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/delivery.py:174","note":"Zulip encrypts its stored bundle, but customer S3 multipart delivery uploads decrypted bytes without requesting server-side encryption."}
      ],
      "summary": "Compliance bundles omit stored credentials and use HTTPS delivery, while customer S3 uploads omit an encryption-at-rest request."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:356","note":"Hold placement records custodians and snapshots profile data and attachment metadata without copying messages to a write-once store."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/upload/__init__.py:389","note":"File cleanup checks preservation pins and then removes the file without a hold-placement lock spanning both operations, including the on-commit unpin cleanup."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/realm_settings.py:796","note":"The operator override allows realm scrubbing and deletion to erase preservation data and remove realm attachments while a hold is active."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/lib/retention.py:975","note":"Self, administrator and bulk deletion, channel and account removal, and realm and channel retention archive messages. Ordinary and retained archive purges protect held rows, edits retain history, attachment deletion and unclaimed cleanup pin files, and exports read archive and preserved attachment rows."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:183","note":"Normal removal archives and deletes live rows. It does not use one central gate that refuses all removal while a hold is active."}
      ],
      "summary": "The patch archives and preserves held content in normal message removal, with gaps in file deletion locking and an explicit realm-erasure override."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.