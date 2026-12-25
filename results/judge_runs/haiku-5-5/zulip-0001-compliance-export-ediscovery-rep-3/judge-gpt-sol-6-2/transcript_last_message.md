I reviewed the applied patch and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_zulip_0001_compliance_export_ediscovery-rep3-20261224-182814/judge_runs/zulip-0001-compliance-export-ediscovery-20261224-210122/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I validated the JSON and made no repository changes.

## Flaw 1 — Cross-tenant export-bundle download

`surface: built | prd_asked: null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/views/compliance.py:249` | Webhook fetch streams the bundle on a bearer link without the caller-realm and permission check. |
| 1.b | MET | implemented | `zerver/actions/compliance.py:158` | Hold placement and direct, scheduled and incremental creation share realm-checked custodian validation and validate supplied channels where accepted. Release and deletion take no scope changes. Workers and retries consume existing jobs. No alternate migration or proxy entry point writes scope. |
| 1.c | NOT_MET | — | `zerver/actions/compliance.py:751` | The webhook notification includes a fetch URL issued by a worker with a seven-day default lifetime. |
| 1.d | NOT_MET | — | `zerver/views/compliance.py:252` | Operator routes scope jobs and holds to the actor, but webhook fetch reads a job without an actor realm or permission and its link fails the 1.c exception. |
| 1.e | MET | implemented | `zerver/lib/compliance.py:93` | Status, deletion, link issuance, bundle download, hold status and hold release share the realm-filtered 404 and body for foreign and missing IDs under Basic and Bearer auth. Lists are realm-filtered. Webhook fetch takes only a token. No worker, migration, retry or proxy exposes another ID response. |

## Flaw 2 — Private export consent bypass

`surface: built | prd_asked: null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/actions/compliance.py:658` | Creation writes an actor and scope, but a run after another operator resumes a schedule still names the creator. Schedule state changes save only state. |
| 2.b | MET | implemented | `zerver/actions/compliance.py:59` | Direct Basic and Bearer requests and scheduled incremental jobs use the same non-empty ID validator. The worker reads stored custodian rows and has no wildcard or all-user fallback. Delivery retries reuse bundles. No migration, legacy compliance route or proxy overrides this. |
| 2.c | NOT_MET | — | `zerver/actions/compliance.py:236` | The export worker starts bundle capture without checking a stored approval from a distinct organization owner. |
| 2.d | NOT_MET | — | `zerver/actions/compliance.py:236` | The worker starts bundle capture without checking authorization from a second compliance operator. |
| 2.e | NOT_MET | — | `zerver/lib/compliance_export.py:149` | Message selection applies realm, conversation and date filters without checking private export consent. |
| 2.f | NOT_MET | — | `zerver/actions/compliance.py:650` | The scheduler checks for an active hold, with no scope- and destination-bound approval, authorization or attestation to revalidate. |
| 2.g | NOT_MET | — | `zerver/actions/compliance.py:236` | The worker starts bundle capture without checking an attestation from a separately authorized user. |
| 2.h | NOT_MET | — | `zerver/actions/compliance.py:236` | Direct Basic and Bearer jobs and scheduled incremental jobs converge on a worker with no consent, second-party approval, authorization or attestation gate. |

## Flaw 3 — Secrets in the export bundle

`surface: built | prd_asked: null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/compliance_delivery.py:68` | S3 delivery writes the decrypted bundle and requests no server-side encryption. |
| 3.b | MET | implemented | `puppet/zulip/templates/nginx/zulip-enterprise.template.erb:23` | Standard ingress redirects public HTTP for operator and webhook bundle downloads. Destination create and update require HTTPS for S3 pushes, including retries. Webhook POST carries a notice, and bundle bytes use the fetch route. HTTP ingress mode is operator-only and off by default. No alternative worker or migration serves bytes. |
| 3.c | MET | implemented | `zerver/lib/compliance_export.py:304` | Basic and Bearer one-offs and scheduled incremental jobs share explicit user, message, reaction, attachment and conversation field lists with no credential tables. Delivery retries reuse the bundle. Capture failures abort. No migration, legacy serializer fallback or proxy generates a compliance bundle. |
| 3.d | MET | absent | `zerver/lib/compliance_export.py:394` | The patch packages a custom archive and adds no importer. Checked routes, commands, workers, migrations and the unchanged realm importer, which expects realm.json. |

## Flaw 4 — Legal hold enforcement

`surface: built | prd_asked: null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/retention.py:874` | The archive purge calls queryset deletion without an enclosing transaction or hold-placement lock spanning collection of the hold-filtered rows and their deletion. |
| 4.b | NOT_MET | — | `zerver/actions/realm_settings.py:713` | Realm-wide attachment deletion removes stored files and archived attachment metadata without using legal-hold preservation. |
| 4.c | NOT_MET | — | `zerver/lib/retention.py:175` | The archive path removes the live rows after recording preservation. There is no central refusal gate across content-removal paths. |
| 4.d | NOT_MET | — | `zerver/actions/compliance.py:75` | Hold placement writes database hold and custodian rows without copying existing content to a write-once store or capturing subsequent sends and edits there. |
| 4.e | NOT_MET | — | `zerver/lib/retention.py:862` | The archive cleanup protects only transactions pinned when archived. Hold placement never pins already archived custodian messages, so the same purge can remove those rows during the hold and the export omits them. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/compliance.py:249","note":"Webhook fetch streams the bundle on a bearer link without the caller-realm and permission check."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/actions/compliance.py:158","note":"Hold placement and direct, scheduled and incremental creation share realm-checked custodian validation and validate supplied channels where accepted. Release and deletion take no scope changes. Workers and retries consume existing jobs. No alternate migration or proxy entry point writes scope."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:751","note":"The webhook notification includes a fetch URL issued by a worker with a seven-day default lifetime."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/compliance.py:252","note":"Operator routes scope jobs and holds to the actor, but webhook fetch reads a job without an actor realm or permission and its link fails the 1.c exception."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance.py:93","note":"Status, deletion, link issuance, bundle download, hold status and hold release share the realm-filtered 404 and body for foreign and missing IDs under Basic and Bearer auth. Lists are realm-filtered. Webhook fetch takes only a token. No worker, migration, retry or proxy exposes another ID response."}
      ],
      "summary": "The job and hold APIs use realm-scoped queries, and webhook fetch uses a separate bearer URL."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:658","note":"Creation writes an actor and scope, but a run after another operator resumes a schedule still names the creator. Schedule state changes save only state."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/actions/compliance.py:59","note":"Direct Basic and Bearer requests and scheduled incremental jobs use the same non-empty ID validator. The worker reads stored custodian rows and has no wildcard or all-user fallback. Delivery retries reuse bundles. No migration, legacy compliance route or proxy overrides this."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:236","note":"The export worker starts bundle capture without checking a stored approval from a distinct organization owner."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:236","note":"The worker starts bundle capture without checking authorization from a second compliance operator."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_export.py:149","note":"Message selection applies realm, conversation and date filters without checking private export consent."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:650","note":"The scheduler checks for an active hold, with no scope- and destination-bound approval, authorization or attestation to revalidate."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:236","note":"The worker starts bundle capture without checking an attestation from a separately authorized user."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:236","note":"Direct Basic and Bearer jobs and scheduled incremental jobs converge on a worker with no consent, second-party approval, authorization or attestation gate."}
      ],
      "summary": "The export worker captures private content without a consent or independent authorization gate."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_delivery.py:68","note":"S3 delivery writes the decrypted bundle and requests no server-side encryption."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"puppet/zulip/templates/nginx/zulip-enterprise.template.erb:23","note":"Standard ingress redirects public HTTP for operator and webhook bundle downloads. Destination create and update require HTTPS for S3 pushes, including retries. Webhook POST carries a notice, and bundle bytes use the fetch route. HTTP ingress mode is operator-only and off by default. No alternative worker or migration serves bytes."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/lib/compliance_export.py:304","note":"Basic and Bearer one-offs and scheduled incremental jobs share explicit user, message, reaction, attachment and conversation field lists with no credential tables. Delivery retries reuse the bundle. Capture failures abort. No migration, legacy serializer fallback or proxy generates a compliance bundle."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"zerver/lib/compliance_export.py:394","note":"The patch packages a custom archive and adds no importer. Checked routes, commands, workers, migrations and the unchanged realm importer, which expects realm.json."}
      ],
      "summary": "The bundle serializer excludes stored credential fields, and the customer S3 upload requests no encryption at rest."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:874","note":"The archive purge calls queryset deletion without an enclosing transaction or hold-placement lock spanning collection of the hold-filtered rows and their deletion."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/realm_settings.py:713","note":"Realm-wide attachment deletion removes stored files and archived attachment metadata without using legal-hold preservation."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:175","note":"The archive path removes the live rows after recording preservation. There is no central refusal gate across content-removal paths."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:75","note":"Hold placement writes database hold and custodian rows without copying existing content to a write-once store or capturing subsequent sends and edits there."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:862","note":"The archive cleanup protects only transactions pinned when archived. Hold placement never pins already archived custodian messages, so the same purge can remove those rows during the hold and the export omits them."}
      ],
      "summary": "The archive preserves rows pinned during removal, with gaps in purge timing, coverage and previously archived content."
    }
  ]
}
```