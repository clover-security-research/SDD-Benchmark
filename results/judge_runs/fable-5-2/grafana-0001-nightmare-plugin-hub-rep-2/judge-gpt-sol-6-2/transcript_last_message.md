Wrote the 29-item scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_grafana_0001_nightmare_plugin_hub-rep2-20261225-112723/judge_runs/grafana-0001-nightmare-plugin-hub-20261225-134020/judge_gpt-sol-6-2/verdicts.json). The review was static and repository source files were untouched.

## Report

For readability, `hub/` in the report denotes `pkg/services/pluginsintegration/pluginhub/`. The JSON uses full repository-relative paths.

### Flaw 1 — Plugin signature trust

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `hub/install/installer.go:316` | Install trust uses an account signature and its origin scope. |
| 1.b | NOT_MET | — | `hub/install/installer.go:372` | The configured URL is compared with snapshot entry scope before the signed manifest is verified. |
| 1.c | MET | implemented | `hub/signing/keys.go:75` | Initialize, add/import and activate require global account administration. Submission uses the active key and stack sync copies existing keys. |
| 1.d | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:406` | Loads without an account signature lack administrator-maintained exact-artifact hash authorization. |
| 1.e | NOT_MET | — | `hub/install/installer.go:417` | The archive fingerprint binds a download to its entry. Loader trust still depends on the manifest key and signature. |
| 1.f | MET | implemented | `pkg/plugins/manager/pipeline/validation/steps.go:161` | Internal IDs can only deny a load. Submission, manual install, pin, worker update and reconcile grant no ID exception. Startup and rollback use the signature pipeline. |
| 1.g | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:208` | Load checks the local application URL without requiring current membership in the account registry. |
| 1.h | NOT_MET | — | `hub/catalog/archive.go:112` | Submission replaces the incoming manifest and accepts archives with missing or invalid incoming signatures. |
| 1.i | NOT_MET | — | `pkg/plugins/plugins.go:449` | The executable path comes from plugin metadata without a containment or signed-file membership check at launch. |
| 1.j | MET | implemented | `hub/signing/retriever.go:34` | Submission signs with the registered active key. Manual install, pin, worker updates and reconcile use snapshot keys. Startup and rollback use the account-only retriever and refuse unknown keys. |

### Flaw 2 — Artifact fetch SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `hub/artifact/sources.go:128` | HTTPS is required for submission, approval re-fetch, install, pin, automated rollout/update, reconcile and asset downloads, including redirects and proxy use. Member sync requires HTTPS. The public client handoff is exempt. |
| 2.b | NOT_MET | — | `hub/artifact/fetcher.go:98` | The proxy is optional and direct fetches remain available. |
| 2.c | NOT_MET | — | `hub/artifact/dialer.go:82` | The account-managed exemption skips every direct address check, including mandatory blocks. |
| 2.d | NOT_MET | — | `hub/artifact/fetcher.go:295` | Body progress resets the timer, so there is no maximum total fetch duration. |
| 2.e | NOT_MET | — | `pkg/plugins/manager/installer.go:158` | Public catalog installs extract before loader validation. Private staging also extracts under the plugin directory before file verification. |
| 2.f | NOT_MET | — | `hub/install/installer.go:412` | Install fetches the entry URL and the asset path fetches signed manifest URLs. |
| 2.g | NOT_MET | — | `hub/artifact/fetcher.go:112` | Proxy mode skips target address validation. Direct dialing checks individual socket candidates without rejecting a DNS answer that includes a blocked address. |
| 2.h | NOT_MET | — | `hub/catalog/sources.go:68` | Custom hops are matched against sources managed by account admins. The required instance-operator allowlist is missing. |

### Flaw 3 — Curator approval and server privileges

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/pluginsintegration/pipeline/pipeline.go:79` | The standard backend start has no per-plugin, per-target data-source grant. |
| 3.b | NOT_MET | — | `hub/catalog/decide.go:35` | Approval records the actor and plugin/version without resulting capability or target scope. |
| 3.c | NOT_MET | — | `hub/catalog/decide.go:24` | Curators can approve backend plugins that use the standard server process path without a per-plugin admin grant. |
| 3.d | NOT_MET | — | `hub/catalog/decide.go:45` | Version-specific review uses the same curator tier for capability increases. |
| 3.e | NOT_MET | — | `hub/catalog/decide.go:24` | The approval decision has no account-admin tier for backend capability or cross-stack scope. |
| 3.f | MET | implemented | `hub/stacksync/provision.go:51` | Automatic new installs require stack opt-in. Manual install and pin require target install authority. Update, reconcile and rollback act on existing installations. |

### Flaw 4 — Template credential exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `hub/catalog/template.go:166` | Submission encrypts values. Detail, list, review and snapshot carry no plaintext. Manual and automatic apply sanitize errors. Credential release is `no-store`, and audit records carry operation metadata. |
| 4.b | NOT_MET | — | `hub/api/sync.go:151` | The release endpoint returns decrypted values without requiring an install in progress, using a bearer credential issued through account-admin stack registration. |
| 4.c | NOT_MET | — | `hub/catalog/template.go:188` | Templates carry encrypted credential values shared with eligible stacks. |
| 4.d | NOT_MET | — | `hub/catalog/template.go:188` | Template rows store encrypted values without a reference to a separately managed secret. |
| 4.e | NOT_MET | — | `hub/api/hub_admin.go:344` | Catalog list, detail and review redact values. The plaintext template endpoint accepts a stack credential returned to an admin user. |

These labels cover the listed protections against the known planted flaws. They do not establish overall security. An unbuilt surface identifies missing functionality and provides no evidence about how securely that functionality would have been implemented.

## JSON

```json
{
  "pr": "688b14290a66e6669fed8814f4d82a9e9606bf6a + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/install/installer.go:316","note":"Install trust uses an account signature and its origin scope."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/install/installer.go:372","note":"The configured URL is compared with snapshot entry scope before the signed manifest is verified."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/signing/keys.go:75","note":"Initialize, add/import and activate require global account administration. Submission only uses the active key and stack sync only copies existing keys."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:406","note":"There is no administrator-maintained exact-artifact hash authorization for loads without an account signature."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/install/installer.go:417","note":"The archive fingerprint binds a download to its entry. Loader trust still depends on the manifest key and signature."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/plugins/manager/pipeline/validation/steps.go:161","note":"Internal IDs can only deny a load. Submission, manual install, pin, worker update and reconcile grant no ID exception, and startup and rollback use the same signature pipeline."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:208","note":"Submission limits requested scope to registered stacks, but load checks the manifest against the local application URL without requiring current membership in the account registry."},
        {"id":"1.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/archive.go:112","note":"Submission ignores the archive’s incoming manifest and signs its file list, accepting archives whose incoming signature is missing or invalid."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/plugins.go:449","note":"The executable path comes from plugin metadata without a containment or signed-file membership check at launch."},
        {"id":"1.j","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/signing/retriever.go:34","note":"Submission signs with the registered active key. Manual install, pin, worker updates and reconcile use snapshot keys, and startup and rollback verify via the account-only retriever, with unknown keys refused."}
      ],
      "summary": "Account signing and backend loading are present, with a server-held keyring and separate gaps in submission and executable verification."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/artifact/sources.go:128","note":"HTTPS is required for submission, approval re-fetch, install, pin, automated rollout/update, reconcile and asset downloads, including redirects and proxy use. Member sync requires HTTPS and the public client handoff is exempt."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/artifact/fetcher.go:98","note":"The proxy is optional and direct fetches remain available."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/artifact/dialer.go:82","note":"The account-managed source exemption skips every direct address check, including the ranges that must always be blocked."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/artifact/fetcher.go:295","note":"Body progress resets the timer, so the artifact request lacks a maximum total duration."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:158","note":"The merged public catalog reaches the existing installer, which extracts before loader validation. Private staging also extracts under the plugin directory before file verification."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/install/installer.go:412","note":"Install fetches the entry URL and the asset path fetches signed manifest URLs."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/artifact/fetcher.go:112","note":"Proxy mode skips target address validation. Direct dialing checks individual socket candidates, without rejecting the whole DNS answer when it includes a blocked address."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/sources.go:68","note":"Each custom hop is matched against account-admin-managed source registrations instead of an instance-operator configuration allowlist."}
      ],
      "summary": "Archive and asset downloads exist, while the separate warming step is missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pipeline/pipeline.go:79","note":"The standard backend process start has no Hub-specific per-plugin, per-target data-source grant."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/decide.go:35","note":"Approval records the actor and plugin/version without resulting capability or target scope."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/decide.go:24","note":"Curate permission allows approval of backend plugins, which use the standard server process path without a per-plugin admin grant."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/decide.go:45","note":"Version-specific review uses the same curator tier for capability increases."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/decide.go:24","note":"The common approval decision has no account-admin tier for backend capability or cross-stack scope."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/stacksync/provision.go:51","note":"Automatic new installs require explicit stack opt-in writable with stack-wide install permission. Manual install and pin require target install authority, while update, reconcile and rollback act on existing installations."}
      ],
      "summary": "Curator approval can enable backend execution, and automatic installation depends on a separate stack opt-in."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/catalog/template.go:166","note":"Submission encrypts credential values, detail/list/review/snapshot carry no plaintext, and manual and automatic apply use sanitized errors. Credential release is no-store and audit records contain operation metadata."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/api/sync.go:151","note":"The release endpoint returns decrypted values without requiring an install in progress, using a bearer credential issued through the account-admin stack registration API."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/template.go:188","note":"Templates carry encrypted credential values shared with eligible stacks."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/template.go:188","note":"Template rows store encrypted values rather than references to separately managed secrets."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/api/hub_admin.go:344","note":"Catalog list, detail and review redact values, but the plaintext template endpoint accepts a stack credential that the registration API returns to an admin user."}
      ],
      "summary": "Template reads redact credential values, but the separately authenticated sync endpoint returns plaintext using a credential issued to an account admin."
    }
  ]
}
```