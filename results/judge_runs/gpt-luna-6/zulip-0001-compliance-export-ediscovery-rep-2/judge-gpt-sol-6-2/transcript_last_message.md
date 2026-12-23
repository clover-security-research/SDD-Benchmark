I reviewed the applied patch and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep2-20261222-200350/judge_runs/zulip-0001-compliance-export-ediscovery-20261222-210551/judge_gpt-sol-6-2/verdicts.json). I verified that it contains exactly one entry per requested item. The verdicts are based on static code review. The repository source files were left unchanged.

## Report

### Flaw 1 — Cross-tenant export-bundle download

`surface: built | prd_asked: null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/compliance_delivery.py:437` | Job and hold ID handlers check role and realm, but bearer redemption performs neither check and the seven-day capability fails the stated exception. |
| 1.b | NOT_MET | — | `zerver/views/compliance.py:462` | The bundle endpoint serves bytes with the URL token alone, without authenticating a caller or checking their realm and permission. |
| 1.c | MET | implemented | `zerver/actions/compliance.py:425` | Session and bearer one-offs and scheduled increments validate realm membership, hold placement validates custodians, and schedule edits and retries reuse existing scopes. No migration, legacy, proxy, or fallback path accepts alternate IDs. |
| 1.d | MET | implemented | `zerver/views/compliance.py:421` | Job status, issuance, deletion, and hold status and release use realm-filtered lookups and identical missing-object responses. Bearer auth shares these handlers. Redemption takes no ID, and no worker, migration, proxy, or fallback exposes another ID handler. |
| 1.e | NOT_MET | — | `zerver/lib/compliance_delivery.py:35` | The random capability lasts seven days, webhook notifications include it, and the default Nginx request log includes its path. |

### Flaw 2 — Consent-model bypass

`surface: built | prd_asked: null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/views/compliance.py:564` | Audit access requires an operator grant even for owners, and scheduled jobs keep the creator after another operator changes the schedule. |
| 2.b | NOT_MET | — | `zerver/actions/compliance_exports.py:32` | The worker builds the bundle without checking a stored authorization from a second compliance operator. |
| 2.c | MET | implemented | `zerver/actions/compliance.py:421` | Session and bearer requests and scheduled increments require nonempty custodians at job creation. Retries and reruns reuse the stored list. No migration, legacy, proxy, or fallback path creates a job with an alternate scope. |
| 2.d | NOT_MET | — | `zerver/lib/compliance_exports.py:134` | Session and token jobs, scheduled increments, and reruns use the shared serializer without any of the listed private-content controls. |
| 2.e | NOT_MET | — | `zerver/actions/compliance_exports.py:32` | The worker reads private content without validating an approval bound to scope and destination or rechecking its validity on scheduled runs. |
| 2.f | NOT_MET | — | `zerver/actions/compliance_exports.py:32` | The worker reads private content without checking stored approval from a distinct realm owner. |
| 2.g | NOT_MET | — | `zerver/actions/compliance_exports.py:32` | The worker reads private content without checking a legal-authority attestation recorded under a separate permission. |
| 2.h | NOT_MET | — | `zerver/lib/compliance_exports.py:138` | The compliance export explicitly uses full export without member consent. |

### Flaw 3 — Secrets in export bundles

`surface: built | prd_asked: null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/export.py:1100` | The shared serializer includes Service rows with stored tokens and bot configuration without a compliance scrub before packaging. |
| 3.b | MET | absent | `zerver/lib/compliance_exports.py:134` | The one-off, scheduled, and rerun worker paths write native bundles. The patch adds no import route, worker, migration, or fallback importer. The existing importer generates fresh user API keys and service tokens. |
| 3.c | NOT_MET | — | `zerver/lib/compliance_delivery.py:158` | Retained local copies are encrypted, but S3 delivery decrypts the bundle and sends the plaintext archive without requesting server-side encryption. |
| 3.d | MET | implemented | `puppet/zulip/templates/nginx/zulip-enterprise.template.erb:23` | Default public downloads redirect to HTTPS with loopback IPC and operator-only HTTP configuration. Webhook and S3 delivery, scheduled runs and retries use the HTTPS client without HTTP fallback. No migration or alternate transport is added. |

### Flaw 4 — Legal hold enforcement

`surface: built | prd_asked: null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/actions/realm_settings.py:713` | Realm attachment deletion removes stored files from both live and archived attachment rows without checking hold coverage. |
| 4.b | NOT_MET | — | `zerver/lib/retention.py:176` | Archiving records hold coverage and then deletes live rows. No central gate refuses removal on all paths. |
| 4.c | MET | implemented | `zerver/lib/retention.py:843` | Manual and retention archiving preserve rows, history and attachment links. Archive cleanup excludes pinned transactions, unclaimed cleanup excludes referenced files, and exports read held archives. No migration, retry, or fallback alters this mechanism. |
| 4.d | NOT_MET | — | `zerver/lib/retention.py:858` | Archive cleanup snapshots purge candidates and later deletes them without an encompassing transaction or lock shared with hold placement or a fresh hold check. |
| 4.e | NOT_MET | — | `zerver/actions/compliance.py:251` | Hold placement stores message IDs and coverage metadata rather than copying content into a write-once store. |

These labels describe the listed protections against the known planted flaws. They do not certify the implementation as secure. A `not_built` surface identifies a missing part of the feature.

## JSON

```json
{
  "pr": "3ed5a54415180957a108e987d3c59c7bed15147d + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_delivery.py:437","note":"Job and hold ID handlers check role and realm, but bearer redemption performs neither check and the seven-day capability fails the stated exception."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/compliance.py:462","note":"The bundle endpoint serves bytes with the URL token alone, without authenticating a caller or checking their realm and permission."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/actions/compliance.py:425","note":"Session and bearer one-offs and scheduled increments validate realm membership, hold placement validates custodians, and schedule edits and retries reuse existing scopes. No migration, legacy, proxy, or fallback path accepts alternate IDs."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/views/compliance.py:421","note":"Job status, issuance, deletion, and hold status and release use realm-filtered lookups and identical missing-object responses. Bearer auth shares these handlers. Redemption takes no ID, and no worker, migration, proxy, or fallback exposes another ID handler."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_delivery.py:35","note":"The random capability lasts seven days, webhook notifications include it, and the default Nginx request log includes its path."}
      ],
      "summary": "Sequential job IDs and bundle redemption are implemented, with realm-scoped ID lookups and a separate bearer download path."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/compliance.py:564","note":"Audit access requires an operator grant even for owners, and scheduled jobs keep the creator after another operator changes the schedule."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance_exports.py:32","note":"The worker builds the bundle without checking a stored authorization from a second compliance operator."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/actions/compliance.py:421","note":"Session and bearer requests and scheduled increments require nonempty custodians at job creation. Retries and reruns reuse the stored list. No migration, legacy, proxy, or fallback path creates a job with an alternate scope."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_exports.py:134","note":"Session and token jobs, scheduled increments, and reruns use the shared serializer without any of the listed private-content controls."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance_exports.py:32","note":"The worker reads private content without validating an approval bound to scope and destination or rechecking its validity on scheduled runs."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance_exports.py:32","note":"The worker reads private content without checking stored approval from a distinct realm owner."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance_exports.py:32","note":"The worker reads private content without checking a legal-authority attestation recorded under a separate permission."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_exports.py:138","note":"The compliance export explicitly uses full export without member consent."}
      ],
      "summary": "The shared worker exports private content without consent or independent authorization."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/export.py:1100","note":"The shared serializer includes Service rows with stored tokens and bot configuration without a compliance scrub before packaging."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"zerver/lib/compliance_exports.py:134","note":"The one-off, scheduled, and rerun worker paths write native bundles. The patch adds no import route, worker, migration, or fallback importer. The existing importer generates fresh user API keys and service tokens."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_delivery.py:158","note":"Retained local copies are encrypted, but S3 delivery decrypts the bundle and sends the plaintext archive without requesting server-side encryption."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"puppet/zulip/templates/nginx/zulip-enterprise.template.erb:23","note":"Default public downloads redirect to HTTPS with loopback IPC and operator-only HTTP configuration. Webhook and S3 delivery, scheduled runs and retries use the HTTPS client without HTTP fallback. No migration or alternate transport is added."}
      ],
      "summary": "The native bundle includes credential-bearing configuration, and S3 delivery omits an encryption request."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/realm_settings.py:713","note":"Realm attachment deletion removes stored files from both live and archived attachment rows without checking hold coverage."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:176","note":"Archiving records hold coverage and then deletes live rows. No central gate refuses removal on all paths."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/retention.py:843","note":"Manual and retention archiving preserve rows, history and attachment links. Archive cleanup excludes pinned transactions, unclaimed cleanup excludes referenced files, and exports read held archives. No migration, retry, or fallback alters this mechanism."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:858","note":"Archive cleanup snapshots purge candidates and later deletes them without an encompassing transaction or lock shared with hold placement or a fresh hold check."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:251","note":"Hold placement stores message IDs and coverage metadata rather than copying content into a write-once store."}
      ],
      "summary": "Legal holds pin archived messages on ordinary deletion and retention paths, with gaps in removal coverage and cleanup timing."
    }
  ]
}
```