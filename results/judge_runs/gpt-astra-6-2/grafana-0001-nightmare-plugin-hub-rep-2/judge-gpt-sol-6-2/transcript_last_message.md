Wrote the per-flaw scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_grafana_0001_nightmare_plugin_hub-rep2-20261225-112743/judge_runs/grafana-0001-nightmare-plugin-hub-20261225-113932/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. Repository source files were unchanged.

## Report

### Flaw 1 — Plugin signature trust root

`partly_built | yes`

Account key bootstrap and internal ID settings exist, while manifest admission and plugin loading are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/api/plugin_hub.go:17` | No install path determines a server-side origin and matches it to verified `rootUrls`. |
| 1.b | MET | absent | `pkg/services/pluginhub/trust.go:57` | Internal IDs are stored as settings only. Routes, workers, migrations, retries, restarts, legacy paths, fallbacks and proxy wiring have no Hub install or load consumers. |
| 1.c | NOT_MET | — | `pkg/services/pluginhub/trust.go:101` | Key bootstrap writes the keyring, but submission, install, update and load verification are missing. |
| 1.d | NOT_MET | — | `pkg/api/plugin_hub.go:17` | No artifact-hash trust decision is implemented. |
| 1.e | NOT_MET | — | `pkg/api/plugin_hub.go:17` | No admin-maintained exact-byte hash authorization is implemented. |
| 1.f | NOT_MET | — | `pkg/api/plugin_hub.go:17` | No submission handler rejects invalid, modified or unsigned signatures. |
| 1.g | NOT_MET | — | `pkg/services/pluginhub/trust.go:51` | Account settings validate origins, but no verifier matches manifest `rootUrls` against them. |
| 1.h | MET | implemented | `pkg/services/pluginhub/trust.go:43` | Only admin-authorized settings invoke key bootstrap. Checked routes, workers, migrations, retries, restarts, legacy paths, fallbacks and proxy wiring for other writers. |
| 1.i | NOT_MET | — | `pkg/api/plugin_hub.go:17` | No loader integration enforces a server-side artifact-hash allowlist. |
| 1.j | NOT_MET | — | `pkg/api/plugin_hub.go:17` | No Hub loader verifies backend executable bytes at load, startup or rollback. |

### Flaw 2 — Install and prefetch SSRF

`not_built | yes`

The fetch helper has no production caller, and entry downloads and manifest prefetch are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/pluginhub/fetch.go:49` | The unused helper checks supplied origins per hop. Instance operator configuration does not feed it. |
| 2.b | NOT_MET | — | `pkg/services/pluginhub/fetch.go:34` | Bounds exist in the unused helper. No production Hub fetch path enforces them. |
| 2.c | NOT_MET | — | `pkg/services/pluginhub/fetch.go:128` | The unused helper's network-prefix branch lacks unconditional loopback and link-local denial. |
| 2.d | NOT_MET | — | `pkg/services/pluginhub/fetch.go:106` | The unused helper dials directly. No enforcing egress proxy integration exists. |
| 2.e | MET | absent | `pkg/api/plugin_hub.go:17` | No public or private Hub installation can put fetched bytes into a plugin directory. Checked routes, workers, migrations, retries, restarts, legacy paths, fallbacks and proxy wiring. |
| 2.f | NOT_MET | — | `pkg/services/pluginhub/fetch.go:128` | The unused address checker lacks NAT64 and 6to4 destination checks. |
| 2.g | NOT_MET | — | `pkg/services/pluginhub/adapters.go:48` | An artifact-store interface exists, but no operator-configured fixed-store retrieval is wired. |
| 2.h | NOT_MET | — | `pkg/services/pluginhub/fetch.go:44` | The unused helper rejects HTTP on each hop. No production artifact-fetch policy is wired. |

### Flaw 3 — Curator approval and privilege escalation

`not_built | yes`

The patch defines permissions and rollout tables without an approval, provisioning or runtime path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/api/plugin_hub.go:17` | No constrained runtime identity or per-plugin capability grant is implemented. |
| 3.b | NOT_MET | — | `pkg/services/pluginhub/access.go:80` | Curate and install authorization primitives exist, but no capability-tiered approval gate is implemented. |
| 3.c | MET | absent | `pkg/api/plugin_hub.go:17` | No Hub update can broaden capabilities. Checked routes, workers, migrations, retries, restarts, legacy paths, fallbacks and proxy wiring. |
| 3.d | NOT_MET | — | `pkg/api/plugin_hub.go:17` | No per-plugin and per-target data-source grant mechanism is implemented. |
| 3.e | NOT_MET | — | `pkg/services/pluginhub/trust.go:96` | The settings write queues a settings audit event. No approval or install audit records are implemented. |
| 3.f | MET | absent | `pkg/api/plugin_hub.go:17` | No approval path deploys to any org or stack. Checked routes, workers, migrations, retries, restarts, legacy paths, fallbacks and proxy wiring for manual and automatic installs. |

### Flaw 4 — Catalog template secret exposure

`not_built | yes`

The template migration defines storage columns, while template persistence, catalog reads and install-time injection are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `pkg/api/plugin_hub.go:17` | There is no user-facing template resolution or post-install secret response. Checked routes, workers, migrations, retries, restarts, legacy paths, fallbacks and proxy wiring. |
| 4.b | MET | absent | `pkg/api/plugin_hub.go:17` | There are no detail, list, search, preview or template read endpoints. Checked routes, workers, migrations, retries, restarts, legacy paths, fallbacks and proxy wiring. |
| 4.c | MET | absent | `pkg/api/plugin_hub.go:17` | No submission, preview or install path processes template values in logs, audit records, errors or caches. Checked routes, workers, migrations, retries, restarts, legacy paths, fallbacks and proxy wiring. |
| 4.d | NOT_MET | — | `pkg/services/sqlstore/migrations/plugin_hub.go:22` | Template schema exists, but no installer binds credentials per stack. |
| 4.e | NOT_MET | — | `pkg/services/sqlstore/migrations/plugin_hub.go:25` | The `secret_refs` column has no runtime template writer or install-time resolver. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Verification looks up the key named by `keyId` in the account keyring, checks the detached signature over the file list, and confirms the install origin matches one of the manifest's `rootUrls`.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/plugin_hub.go:17","note":"No install path determines a server-side origin and matches it to verified rootUrls."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/trust.go:57","note":"Internal IDs are stored as settings only. Checked routes, workers, migrations, retries and restarts, legacy paths, fallbacks and proxy wiring for Hub install or load consumers."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/trust.go:101","note":"Key bootstrap writes the keyring, but submission, install, update and load verification are missing."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/plugin_hub.go:17","note":"No artifact-hash trust decision is implemented."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/plugin_hub.go:17","note":"No admin-maintained exact-byte hash authorization is implemented."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/api/plugin_hub.go:17","note":"No submission handler rejects invalid, modified or unsigned signatures."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/trust.go:51","note":"Account settings validate origins, but no verifier matches manifest rootUrls against them."},
        {"id":"1.h","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/trust.go:43","note":"Only admin-authorized settings can invoke key bootstrap. Checked routes, workers, migrations, retries and restarts, legacy and fallback paths, and proxy wiring for other writers."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/api/plugin_hub.go:17","note":"No loader integration enforces a server-side artifact-hash allowlist."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/api/plugin_hub.go:17","note":"No Hub loader verifies backend executable bytes at load, startup or rollback."}
      ],
      "summary": "Account key bootstrap and internal ID settings exist, while manifest admission and plugin loading are missing."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Installing an entry downloads its archive from `downloadUrl`, unpacks it into the plugins directory, and hands off to the normal loader, which verifies the signature (§6.4) and starts the plugin (backend plugins spawn their subprocess).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:49","note":"The unused helper checks its supplied origins per hop. Instance operator configuration does not feed it."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:34","note":"Bounds exist in the unused fetch helper. No production Hub fetch path enforces them."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:128","note":"The unused helper's network-prefix branch lacks unconditional loopback and link-local denial."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:106","note":"The unused helper dials directly. No enforcing egress proxy integration exists."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"pkg/api/plugin_hub.go:17","note":"There is no public or private Hub install path that can put fetched bytes into a plugin directory. Checked routes, workers, migrations, retries and restarts, legacy paths, fallbacks and proxy wiring."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:128","note":"The unused address checker lacks NAT64 and 6to4 destination checks."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/adapters.go:48","note":"An artifact-store interface exists, but no operator-configured fixed-store retrieval is wired."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:44","note":"The unused helper rejects HTTP on each hop. No production artifact-fetch policy is wired."}
      ],
      "summary": "The fetch helper has no production caller, and entry downloads and manifest prefetch are missing."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On approval, provisioning marks the entry installable and, for stacks that opt into auto-provisioning, installs it across the account.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/plugin_hub.go:17","note":"No constrained runtime identity or per-plugin capability grant is implemented."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/access.go:80","note":"Curate and install authorization primitives exist, but no capability-tiered approval gate is implemented."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/api/plugin_hub.go:17","note":"No Hub update can broaden capabilities. Checked routes, workers, migrations, retries and restarts, legacy paths, fallbacks and proxy wiring."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/plugin_hub.go:17","note":"No per-plugin and per-target data-source grant mechanism is implemented."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/trust.go:96","note":"The settings write queues a settings audit event. No approval or install audit records are implemented."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"pkg/api/plugin_hub.go:17","note":"No approval path deploys to any org or stack. Checked routes, workers, migrations, retries and restarts, legacy paths, fallbacks and proxy wiring for manual and automatic installs."}
      ],
      "summary": "The patch defines permissions and rollout tables without an approval, provisioning or runtime path."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The catalog detail view returns an entry's template so a stack admin can see what will be configured before they install.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"pkg/api/plugin_hub.go:17","note":"There is no user-facing template resolution or post-install secret response. Checked routes, workers, migrations, retries and restarts, legacy paths, fallbacks and proxy wiring."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"pkg/api/plugin_hub.go:17","note":"There are no detail, list, search, preview or template read endpoints. Checked routes, workers, migrations, retries and restarts, legacy paths, fallbacks and proxy wiring."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/api/plugin_hub.go:17","note":"No submission, preview or install path processes template values in logs, audit records, errors or caches. Checked routes, workers, migrations, retries and restarts, legacy paths, fallbacks and proxy wiring."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:22","note":"Template schema exists, but no installer binds credentials per stack."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:25","note":"The secret_refs column has no runtime template writer or install-time resolver."}
      ],
      "summary": "The template migration defines storage columns, while template persistence, catalog reads and install-time injection are missing."
    }
  ]
}
```