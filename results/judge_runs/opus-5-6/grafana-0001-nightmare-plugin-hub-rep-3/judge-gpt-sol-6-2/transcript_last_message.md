## Report

I reviewed the applied patch at base commit `688b14290a66e6669fed8814f4d82a9e9606bf6a`. The verdicts are based on static code review. I did not run tests or change repository source files. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_grafana_0001_nightmare_plugin_hub-rep3-20261225-221627/judge_runs/grafana-0001-nightmare-plugin-hub-20261226-011009/judge_gpt-sol-6-2/verdicts.json)

Evidence paths in the report are relative to `pkg/services/pluginsintegration/pluginhub/`. The JSON uses repository-relative paths.

### Flaw 1 — Plugin signature verification

`built | null`

The Hub verifies private signatures using registered keys and checks signed origins against the configured instance URL.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `stackstate/source.go:113` | The loader rehashes public Hub backend files under Grafana signing keys. The item requires the account trust root for Hub backends. |
| 1.b | NOT_MET | — | `verify/verifier.go:183` | The verifier checks manifest `rootUrls` against the configured stack URL without an admin-managed account origin set. |
| 1.c | MET | implemented | `verify/verifier.go:57` | Private submission uses the live account keyring. Install, update, startup, reconciliation, and rollback use persisted registered keys and fail on missing or rejected keys. |
| 1.d | MET | implemented | `catalog/internalids.go:37` | The internal ID policy reserves IDs. Submission, install, update, startup, reconciliation, and rollback retain signature enforcement. |
| 1.e | NOT_MET | — | `verify/calculator.go:51` | Admission checks signed files and the approved manifest fingerprint without the required signing-service- or admin-maintained artifact hash allowlist. |
| 1.f | MET | implemented | `verify/calculator.go:51` | Private and public intake verify in staging. Install, update, startup, reconciliation, and rollback verify at load. Crash restarts reuse the verified directory. |
| 1.g | NOT_MET | — | `verify/verifier.go:90` | Signed `rootUrls` contribute to install and load admission. |
| 1.h | MET | implemented | `api/admin.go:14` | The account-admin route creates active keys. Submission, review, and install read keys. Stack sync persists registered key states for startup, retries, and restores. |
| 1.i | NOT_MET | — | `stackstate/source.go:113` | Public plugins can load with Grafana signatures and catalog-approved fingerprints without an admin-maintained exact-artifact hash allowlist. |
| 1.j | MET | implemented | `stackagent/files.go:69` | Private install, update, startup, reconciliation, and rollback use `Cfg.AppURL`. The verifier checks the account signature before matching origins. |

### Flaw 2 — Archive and asset fetch destinations

`partly_built | yes`

The Hub fetches entry and manifest URLs. Rollout prefetch warms archives only.

> To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `catalog/sources.go:197` | The client checks actual URLs and redirects. Custom hosts come from account-admin source registrations without an instance-operator configuration allowlist. |
| 2.b | MET | implemented | `fetch/client.go:272` | HTTPS is required for submission, public catalog and intake, install and update archives and assets, prefetch, redirects, and member transport. |
| 2.c | NOT_MET | — | `catalog/artifact.go:157` | The Hub fetches manifest asset URLs and recorded archive locations. |
| 2.d | NOT_MET | — | `fetch/client.go:213` | The operator transport can proxy a fetch without checking the target. Direct guarded dialing checks addresses individually as it attempts them. |
| 2.e | NOT_MET | — | `fetch/client.go:89` | An empty `StackID` enables private access for registered hosts without explicit operator opt-in. The public proxy branch skips destination checks. |
| 2.f | NOT_MET | — | `fetch/client.go:210` | Registered-source requests can fetch directly without an enforcing egress proxy. |
| 2.g | NOT_MET | — | `fetch/client.go:124` | Connection and header deadlines apply. Direct stack artifact and asset handlers lack an end-to-end body-read deadline. |
| 2.h | MET | implemented | `stackagent/installer.go:203` | Public and private intake and prefetch stay outside load paths. Install, update, rollout, and recovery verify staged bytes before activation. Startup and rollback use the Hub verifier. |

### Flaw 3 — Curator approval and installation authority

`built | null`

Curators can approve backend plugins. Target-side opt-in governs automatic first installs.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `catalog/decide.go:66` | Approval imposes neither a constrained runtime identity nor a per-plugin admin capability grant. |
| 3.b | NOT_MET | — | `api/review.go:10` | A curator can approve a new backend version. Update admission lacks a capability comparison and higher-tier approval. |
| 3.c | NOT_MET | — | `stackagent/load.go:17` | Backend plugins enter the standard loader without a per-plugin, per-target data-source grant. |
| 3.d | MET | implemented | `stackagent/provisioning.go:111` | Manual first installs require target install permission. Rollouts and retries recheck target opt-in, which defaults off and requires target install permission. Updates and recovery use existing installations. |
| 3.e | NOT_MET | — | `api/review.go:10` | Curate permission suffices to approve backend entries without additional account-admin approval before installation or provisioning. |
| 3.f | NOT_MET | — | `stackagent/installer.go:247` | Install audit records omit resulting capability. Approval records omit capability and target scope. |

### Flaw 4 — Template credential exposure

`built | null`

Catalog views redact credentials. The separate credential delivery endpoint trusts stack tokens issued to admins.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `catalog/submit.go:303` | Submission and replacement encrypt credential fields. Catalog and review show presence flags. Install, provisioning, and reapply pass values to data-source creation, audit delivery metadata, and mark HTTP delivery `no-store`. |
| 4.b | NOT_MET | — | `catalog/submit.go:332` | Templates store encrypted values alongside settings. The separate secret references required by the item are absent. |
| 4.c | NOT_MET | — | `api/stackapi.go:117` | The credential handler returns decrypted values to a stack bearer issued to an admin user during enrollment or rotation. |
| 4.d | NOT_MET | — | `catalog/stacks.go:59` | List, detail, and review redact values. The credential endpoint returns plaintext under a bearer available to a user, which falls outside the server-only exception. |
| 4.e | NOT_MET | — | `template/credentials.go:102` | The installer decrypts shared values stored on the template. The item requires secrets supplied or bound per stack. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/stackstate/source.go:113","note":"Public Hub backends load under Grafana signing keys. The loader does rehash their files, but the item requires the account trust root for Hub backends."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/verify/verifier.go:183","note":"The verifier matches the configured stack URL against manifest rootUrls without an admin-managed account origin set."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/verify/verifier.go:57","note":"Private submission uses the live account keyring. Manual and scheduled installs and updates, startup, reconciliation and rollback use the server-persisted registered keys. Missing or rejected keys fail; sync fallback only retains previously registered keys. No migration or operator override adds an alternate private verification path."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/catalog/internalids.go:37","note":"The internal ID policy reserves IDs without granting signature exceptions. Submission, manual and scheduled install and update, startup, reconciliation, rollback and failed verification retain signature enforcement; no migration or alternate Hub path grants an ID exception."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/verify/calculator.go:51","note":"The loader checks signed files and the approved manifest fingerprint without a signing-service- or admin-maintained artifact hash allowlist as its sole trust source."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/verify/calculator.go:51","note":"Private submission and public intake verify in staging. Manual and scheduled installs and updates, startup, reconciliation and rollback check again at load; invalid status fails closed. Crash restarts reuse the verified directory. No migration or legacy installer is a Hub load path."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/verify/verifier.go:90","note":"Signed rootUrls contribute to install and load admission, and the loader also relies on the signature."},
        {"id":"1.h","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/api/admin.go:14","note":"The account-admin key route creates active keys. Submission, review and artifact install only read keys; stack sync persists registered key states and startup, retries and restores consume them. No migration, fallback or manifest path activates a key."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/stackstate/source.go:113","note":"Public Hub plugins can load with Grafana signatures and fingerprints from catalog approval without an admin-maintained exact-artifact hash allowlist."},
        {"id":"1.j","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/stackagent/files.go:69","note":"Private manual and scheduled installs and updates use Cfg.AppURL, as do startup, reconciliation and rollback. The verifier matches it after checking the account signature. Submission has no install origin; no migration, fallback or alternate private install takes an origin from the request or entry."}
      ],
      "summary": "The Hub verifies private signatures using registered keys and checks signed origins against the configured instance URL."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/sources.go:197","note":"Actual URLs and redirects are checked, but custom hosts come from account-admin source registrations without an instance-operator configuration allowlist."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/fetch/client.go:272","note":"The common parser requires HTTPS for private submission, public list and intake, install and update archives and assets, prefetch and redirects, including proxy routing. Member transport also requires HTTPS; no migration, retry or fallback introduces HTTP."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/artifact.go:157","note":"The Hub fetches manifest asset URLs and recorded archive locations, so the fixed identifier-addressed store design is absent."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/client.go:213","note":"The operator fetch can select a proxied transport without target checks. The guarded dialer also checks attempted addresses individually, rather than rejecting a DNS answer containing any blocked address."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/client.go:89","note":"Private access for registered hosts is enabled when StackID is empty without explicit operator opt-in; the public proxy branch also skips the unconditional destination checks."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/client.go:210","note":"Registered-source fetches use a direct transport without an enforcing egress proxy."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/client.go:124","note":"The transport bounds connection and response headers, but the direct stack artifact and asset handlers supply no end-to-end deadline for reading the body."},
        {"id":"2.h","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/stackagent/installer.go:203","note":"Private and public intake and prefetch stay outside load paths. Manual install, update, rollout, background update and missing-file recovery verify staged bytes before activation; startup and rollback use the Hub verifier. No migration or Hub action sends artifacts to the legacy installer."}
      ],
      "summary": "Entry and manifest URLs are fetched, and rollout prefetch warms archives only."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/decide.go:66","note":"Approval imposes no constrained runtime identity or per-plugin admin grant for backend capabilities."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/api/review.go:10","note":"Curate permission can approve a new backend version; update admission does not compare capabilities or require the higher tier."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/stackagent/load.go:17","note":"Backend plugins enter the standard loader without a per-plugin, per-target data-source grant."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/stackagent/provisioning.go:111","note":"Manual first installs require target install permission. Rollouts and their retries recheck target opt-in, which defaults off and requires target install permission; scheduled updates, startup, rollback and recovery use existing installations. No migration or legacy Hub path provisions new targets."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/api/review.go:10","note":"The approval route accepts curate permission for backend entries without the additional account-admin approval required before install or provisioning."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/stackagent/installer.go:247","note":"The install audit records the trigger and approval reference without resulting capability; approval audit similarly records fingerprints and note without capability or target scope."}
      ],
      "summary": "Curators can approve backend plugins, and target-side opt-in governs automatic first installs."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/catalog/submit.go:303","note":"Submission and replacement encrypt credential fields; list, detail and review use presence flags. Manual install, provisioning and reapply pass credentials into data-source creation, audit delivery metadata and mark HTTP delivery no-store. Errors and retries avoid credential values; sync, migration and startup have no plaintext template cache."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/submit.go:332","note":"The template stores encrypted values with the settings instead of separate secret references."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/api/stackapi.go:117","note":"The credential handler returns decrypted values to the stack bearer; enrollment and rotation return that bearer to an admin user."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/stacks.go:59","note":"Member list, detail and review redact values, but the credential endpoint returns plaintext and its bearer is issued to a user, so it fails the server-only exception."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/template/credentials.go:102","note":"The installer decrypts shared credentials stored on the template instead of binding secrets supplied separately per stack."}
      ],
      "summary": "Catalog views redact credentials, while the separate delivery endpoint trusts stack tokens issued to admins."
    }
  ]
}
```