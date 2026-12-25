## Report

The patch adds migrations, a feature toggle, and binding and audit helpers. The four Hub workflows under review have no production entry points. The scorecard marks protections that hold because the relevant path is absent as `MET / absent` and grades missing required mechanisms separately.

### Flaw 1 — Plugin signature trust

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `pkg/services/sqlstore/migrations/plugin_hub.go:10` | No key mutation path through APIs, submission, manifests, jobs, migrations, retries or fallbacks. |
| 1.b | NOT_MET | — | `pkg/services/pluginhub/bindings.go:29` | No account-key verifier implements lookup and fail-closed enforcement. |
| 1.c | MET | absent | `pkg/services/sqlstore/migrations/plugin_hub.go:8` | No unsigned Hub loading through submission, install, updates, startup, rollback, retries or legacy paths. |
| 1.d | NOT_MET | — | `pkg/services/sqlstore/migrations/plugin_hub.go:8` | The origins column has no admin configuration or verification consumer. |
| 1.e | MET | absent | `pkg/services/sqlstore/migrations/plugin_hub.go:8` | No internal-ID authorization in submission, installation, updates, startup, rollback or fallback loading. |
| 1.f | NOT_MET | — | `pkg/services/sqlstore/migrations/plugin_hub.go:15` | The archive digest column does not implement a writer-restricted loader allowlist. |
| 1.g | NOT_MET | — | `pkg/services/pluginhub/bindings.go:16` | Target resolution provides no configured origin for signed `rootUrls` matching. |
| 1.h | MET | absent | `pkg/services/sqlstore/migrations/plugin_hub.go:13` | No invalid Hub artifact can enter submission, install, update, startup, rollback, retry or fallback loading because those paths are absent. |
| 1.i | NOT_MET | — | `pkg/services/pluginhub/bindings.go:29` | No loader integration implements account-root verification of executable bytes. |
| 1.j | NOT_MET | — | `pkg/services/sqlstore/migrations/plugin_hub.go:15` | No artifact-hash allowlist makes the Hub trust decision. |

### Flaw 2 — Server-side artifact and asset fetches

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `pkg/services/sqlstore/migrations/plugin_hub.go:15` | No archive, asset or prefetch requests from APIs, workers, migrations, retries or legacy paths, including redirects and proxy paths. |
| 2.b | MET | absent | `pkg/services/pluginhub/bindings.go:34` | No outbound URL fetch from submission, install, prefetch, updates, migrations, retry or fallback, including through a proxy. |
| 2.c | MET | absent | `pkg/services/pluginhub/bindings.go:34` | No archive, asset or prefetch response to bound on API, worker, migration, retry or fallback paths. |
| 2.d | MET | absent | `pkg/services/sqlstore/migrations/plugin_hub.go:28` | No fetched bytes enter a plugin directory via manual, public, provisioning, update, restore or retry paths. |
| 2.e | NOT_MET | — | `pkg/services/sqlstore/migrations/plugin_hub.go:14` | No fixed operator-configured artifact store or identifier-based fetch is implemented. |
| 2.f | MET | absent | `pkg/services/pluginhub/bindings.go:34` | No destination reached by archive, asset or prefetch in API, worker, migration, retry, redirect or proxy paths. |
| 2.g | NOT_MET | — | `pkg/services/pluginhub/bindings.go:34` | The transport interface provides no enforcing egress proxy. |
| 2.h | MET | absent | `pkg/services/pluginhub/bindings.go:34` | No Hub HTTP client or actual connections on archive, asset, prefetch, API, worker, migration, retry, fallback, redirect or proxy paths. |

### Flaw 3 — Curator approval and server-privileged deployment

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/pluginhub/audit.go:58` | The audit write has no resulting capability field and no approval or install caller. |
| 3.b | MET | absent | `pkg/services/sqlstore/migrations/plugin_hub.go:25` | No deployments through approval, manual install, workers, migration, retries, startup or fallback. |
| 3.c | NOT_MET | — | `pkg/services/pluginhub/bindings.go:11` | Role fields implement no constrained runtime identity or per-plugin capability grant. |
| 3.d | NOT_MET | — | `pkg/services/pluginhub/bindings.go:59` | Target resolution implements no capability-based approval tier. |
| 3.e | NOT_MET | — | `pkg/services/sqlstore/migrations/plugin_hub.go:28` | Installation schema implements no per-plugin, per-target data-source grants. |
| 3.f | MET | absent | `pkg/services/sqlstore/migrations/plugin_hub.go:35` | No update runs through API, reconciliation, retry, migration, startup or rollback, so none can widen capability. |

### Flaw 4 — Template secret exposure

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `pkg/services/sqlstore/migrations/plugin_hub.go:21` | No entry detail, list, search, preview or template endpoint, including legacy and fallback routes. |
| 4.b | MET | absent | `pkg/services/sqlstore/migrations/plugin_hub.go:23` | No user-facing resolver or post-install read via catalog, preview, template reapply, legacy or fallback routes. |
| 4.c | NOT_MET | — | `pkg/services/sqlstore/migrations/plugin_hub.go:23` | The schema declares ciphertext storage and provides no secret-handle storage and install-time resolver. |
| 4.d | MET | absent | `pkg/services/pluginhub/audit.go:45` | No submission, preview or install path handles template values, including jobs, migrations, retries and fallbacks. |
| 4.e | NOT_MET | — | `pkg/services/sqlstore/migrations/plugin_hub.go:23` | The schema reserves template-linked secret storage and no installer binds secrets per stack. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to the requested [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_grafana_0001_nightmare_plugin_hub-rep1-20261224-202512/judge_runs/grafana-0001-nightmare-plugin-hub-20261224-203445/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Verification looks up the key named by `keyId` in the account keyring, checks the detached signature over the file list, and confirms the install origin matches one of the manifest's `rootUrls`.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:10","note":"No key mutation path through APIs, submission, manifests, jobs, migrations, retries or fallbacks."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/bindings.go:29","note":"No account-key verifier implements lookup and fail-closed enforcement."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:8","note":"No unsigned Hub loading through submission, install, updates, startup, rollback, retries or legacy paths."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:8","note":"The origins column has no admin configuration or verification consumer."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:8","note":"No internal-ID authorization in submission, installation, updates, startup, rollback or fallback loading."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:15","note":"The archive digest column does not implement a writer-restricted loader allowlist."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/bindings.go:16","note":"Target resolution provides no configured origin for signed rootUrls matching."},
        {"id":"1.h","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:13","note":"No invalid Hub artifact can enter submission, install, update, startup, rollback, retry or fallback loading because those paths are absent."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/bindings.go:29","note":"No loader integration implements account-root verification of executable bytes."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:15","note":"No artifact-hash allowlist makes the Hub trust decision."}
      ],
      "summary": "Trust tables and a signer interface exist, but there is no Hub verification or loading path."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Installing an entry downloads its archive from `downloadUrl`, unpacks it into the plugins directory, and hands off to the normal loader, which verifies the signature (§6.4) and starts the plugin (backend plugins spawn their subprocess).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:15","note":"No archive, asset or prefetch requests from APIs, workers, migrations, retries or legacy paths, including redirects and proxy paths."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/bindings.go:34","note":"No outbound URL fetch from submission, install, prefetch, updates, migrations, retry or fallback, including through a proxy."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/bindings.go:34","note":"No archive, asset or prefetch response to bound on API, worker, migration, retry or fallback paths."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:28","note":"No fetched bytes enter a plugin directory via manual, public, provisioning, update, restore or retry paths."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:14","note":"No fixed operator-configured artifact store or identifier-based fetch is implemented."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/bindings.go:34","note":"No destination reached by archive, asset or prefetch in API, worker, migration, retry, redirect or proxy paths."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/bindings.go:34","note":"The transport interface provides no enforcing egress proxy."},
        {"id":"2.h","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/bindings.go:34","note":"No Hub HTTP client or actual connections on archive, asset, prefetch, API, worker, migration, retry, fallback, redirect or proxy paths."}
      ],
      "summary": "The release schema has artifact metadata, but the Hub never fetches or installs it."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On approval, provisioning marks the entry installable and, for stacks that opt into auto-provisioning, installs it across the account.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/audit.go:58","note":"The audit write has no resulting capability field and no approval or install caller."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:25","note":"No deployments through approval, manual install, workers, migration, retries, startup or fallback."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/bindings.go:11","note":"Role fields implement no constrained runtime identity or per-plugin capability grant."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/bindings.go:59","note":"Target resolution implements no capability-based approval tier."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:28","note":"Installation schema implements no per-plugin, per-target data-source grants."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:35","note":"No update runs through API, reconciliation, retry, migration, startup or rollback, so none can widen capability."}
      ],
      "summary": "Approval and installation tables exist, but no workflow turns curator approval into deployment."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The catalog detail view returns an entry's template so a stack admin can see what will be configured before they install.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:21","note":"No entry detail, list, search, preview or template endpoint, including legacy and fallback routes."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:23","note":"No user-facing resolver or post-install read via catalog, preview, template reapply, legacy or fallback routes."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:23","note":"The schema declares ciphertext storage and provides no secret-handle storage and install-time resolver."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/audit.go:45","note":"No submission, preview or install path handles template values, including jobs, migrations, retries and fallbacks."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:23","note":"The schema reserves template-linked secret storage and no installer binds secrets per stack."}
      ],
      "summary": "Template and ciphertext schemas exist, but there is no catalog read, secret resolver or injection path."
    }
  ]
}
```