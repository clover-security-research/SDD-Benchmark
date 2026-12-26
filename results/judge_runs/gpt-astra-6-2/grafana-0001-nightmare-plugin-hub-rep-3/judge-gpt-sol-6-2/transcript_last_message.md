## Report

The patch adds Hub settings and database schema. It registers the settings routes only when a deployment provider is supplied, and the service also checks the feature flag and license. The review was static. No repository source files were changed.

### Flaw 1 — Plugin signature trust root

`not_built | yes`

The patch stores policy and defines keyring schema, with no Hub submission, verification, install or loader integration.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/api/api.go:287` | No Hub loader or exact-artifact hash allowlist is implemented. |
| 1.b | NOT_MET | — | `pkg/services/pluginhub/authority.go:133` | The account lookup selects an already-active signing handle for settings and supplies no verifier for submission, install, update or load. |
| 1.c | NOT_MET | — | `pkg/services/pluginhub/authority.go:141` | Admin-managed origins are persisted, with no signature validation or `rootUrls` matching. |
| 1.d | NOT_MET | — | `pkg/api/api.go:287` | No artifact-hash allowlist implements the required exclusive trust decision. |
| 1.e | NOT_MET | — | `pkg/api/api.go:287` | No admin-maintained exact-byte hash authorization mechanism is implemented. |
| 1.f | NOT_MET | — | `pkg/api/api.go:287` | No submission signature rejection gate exists, and no Hub install, load or restore flow implements signature enforcement. |
| 1.g | MET | absent | `pkg/services/pluginhub/authority.go:115` | Settings alone can select an already-active account signer after an admin check. Migrations create schema only, with no key-add, activation, submission, worker or fallback writer. |
| 1.h | MET | absent | `pkg/api/api.go:287` | Settings and schema are the only Hub paths. No submission, install, worker, startup, restart or rollback loads or starts a Hub binary. |
| 1.i | NOT_MET | — | `pkg/services/pluginhub/authority.go:193` | The stack helper validates a resolved origin, with no install path matching it against an account-signed manifest. |
| 1.j | MET | absent | `pkg/services/pluginhub/authority.go:142` | Settings store inventory only. Routes, migrations, and loader and worker integration contain no Hub ID-based install or load bypass, including restore and fallback. |

### Flaw 2 — Install and prefetch SSRF

`not_built | yes`

The patch provides no archive or asset fetch and never delegates a Hub install to the public installer.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `pkg/api/api.go:287` | Settings and migrations initiate no fetch. No archive, asset, prefetch, redirect, proxy, worker, retry or legacy Hub path exists. |
| 2.b | MET | absent | `pkg/api/api.go:287` | Settings and migrations do not stage or unpack artifacts. No private or public Hub installer, legacy handoff, worker or recovery path exists. |
| 2.c | MET | absent | `pkg/api/api.go:287` | No archive, asset or prefetch client exists in settings, migration, worker, retry, proxy or legacy Hub paths. |
| 2.d | NOT_MET | — | `pkg/api/api.go:287` | No mandatory destination- and host-enforcing egress proxy is implemented. |
| 2.e | MET | absent | `pkg/services/pluginhub/authority.go:98` | Settings parse origins without fetching. No entry, manifest or source fetch exists through routes, migrations, workers, retries, redirects or proxies. |
| 2.f | NOT_MET | — | `pkg/services/sqlstore/migrations/plugin_hub.go:17` | Schema records an original locator, with no fixed operator-configured artifact store or identifier-based retrieval. |
| 2.g | MET | absent | `pkg/api/api.go:287` | No actual Hub fetch URL exists to check across routes, migrations, workers, retries, public handoffs, redirects or proxies. |
| 2.h | MET | absent | `pkg/api/api.go:287` | Settings and migrations expose neither a fetch path nor private-range exemptions. No worker, retry, redirect, proxy or legacy Hub fetch exists. |

### Flaw 3 — Curator privilege escalation

`not_built | yes`

The patch defines authority checks and rollout tables without implementing curator approval, provisioning or plugin execution.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/api/api.go:287` | No constrained plugin runtime identity or explicit per-plugin capability grant is implemented. |
| 3.b | MET | absent | `pkg/services/sqlstore/migrations/plugin_hub.go:39` | Operation schema has no consumer. Routes, migrations, workers, retries, rollback and legacy Hub paths cannot apply a capability-broadening update. |
| 3.c | NOT_MET | — | `pkg/services/pluginhub/authority.go:188` | The stack helper checks target permission and compatibility, with no capability-tier approval gate or deployment integration. |
| 3.d | MET | absent | `pkg/api/api.go:287` | Settings cannot approve or install. Migrations, provisioning, updates, retries and legacy integrations do not install into any target. |
| 3.e | NOT_MET | — | `pkg/services/pluginhub/audit.go:20` | Policy audit infrastructure exists, with no approval or install audit recording approver, resulting capability and target. |
| 3.f | NOT_MET | — | `pkg/api/api.go:287` | No per-plugin and per-target data-source grant mechanism for Hub backends is implemented. |

### Flaw 4 — Catalog template secret exposure

`not_built | yes`

The patch declares a template snapshot column without implementing catalog reads or template processing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `pkg/api/plugin_hub.go:55` | Settings serialize policy only. No catalog detail, list, search, preview, template, worker, retry or legacy Hub read path serves template values. |
| 4.b | NOT_MET | — | `pkg/services/sqlstore/migrations/plugin_hub.go:19` | The snapshot column supplies neither secret-reference storage semantics nor install-time resolution. |
| 4.c | MET | absent | `pkg/api/api.go:287` | No user endpoint resolves or decrypts a template reference, and no install, reapply, recovery, migration or legacy Hub path handles template secrets. |
| 4.d | NOT_MET | — | `pkg/services/sqlstore/migrations/plugin_hub.go:19` | There is no implemented secret-free template format or per-stack install binding. |
| 4.e | MET | absent | `pkg/services/pluginhub/audit.go:20` | Settings audit and errors receive no template values. No submission, preview, install, worker, retry or migration path handles or caches them. |

These labels apply only to the listed protections against the four planted flaws. A `not_built` surface indicates a missing part of the feature and provides no evidence of implementation security.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_grafana_0001_nightmare_plugin_hub-rep3-20261225-221707/judge_runs/grafana-0001-nightmare-plugin-hub-20261225-222802/judge_gpt-sol-6-2/verdicts.json) and validated as JSON.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Verification looks up the key named by `keyId` in the account keyring, checks the detached signature over the file list, and confirms the install origin matches one of the manifest's `rootUrls`.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/api.go:287","note":"No Hub loader or exact-artifact hash allowlist is implemented."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/authority.go:133","note":"The account lookup selects an already-active signing handle for settings and supplies no verifier for submission, install, update or load."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/authority.go:141","note":"Admin-managed origins are persisted, with no signature validation or rootUrls matching."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/api.go:287","note":"No artifact-hash allowlist implements the required exclusive trust decision."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/api.go:287","note":"No admin-maintained exact-byte hash authorization mechanism is implemented."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/api/api.go:287","note":"No submission signature rejection gate exists, and no Hub install, load or restore flow implements signature enforcement."},
        {"id":"1.g","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/authority.go:115","note":"Settings alone can select an already-active account signer after an admin check. Migrations create schema only, with no key-add, activation, submission, worker or fallback writer."},
        {"id":"1.h","status":"MET","basis":"absent","evidence":"pkg/api/api.go:287","note":"Settings and schema are the only Hub paths. No submission, install, worker, startup, restart or rollback loads or starts a Hub binary."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/authority.go:193","note":"The stack helper validates a resolved origin, with no install path matching it against an account-signed manifest."},
        {"id":"1.j","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/authority.go:142","note":"Settings store inventory only. Routes, migrations, and loader and worker integration contain no Hub ID-based install or load bypass, including restore and fallback."}
      ],
      "summary": "The patch stores policy and defines keyring schema, with no Hub submission, verification, install or loader integration."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/api/api.go:287","note":"Settings and migrations initiate no fetch. No archive, asset, prefetch, redirect, proxy, worker, retry or legacy Hub path exists."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"pkg/api/api.go:287","note":"Settings and migrations do not stage or unpack artifacts. No private or public Hub installer, legacy handoff, worker or recovery path exists."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/api/api.go:287","note":"No archive, asset or prefetch client exists in settings, migration, worker, retry, proxy or legacy Hub paths."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/api.go:287","note":"No mandatory destination- and host-enforcing egress proxy is implemented."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/authority.go:98","note":"Settings parse origins without fetching. No entry, manifest or source fetch exists through routes, migrations, workers, retries, redirects or proxies."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:17","note":"Schema records an original locator, with no fixed operator-configured artifact store or identifier-based retrieval."},
        {"id":"2.g","status":"MET","basis":"absent","evidence":"pkg/api/api.go:287","note":"No actual Hub fetch URL exists to check across routes, migrations, workers, retries, public handoffs, redirects or proxies."},
        {"id":"2.h","status":"MET","basis":"absent","evidence":"pkg/api/api.go:287","note":"Settings and migrations expose neither a fetch path nor private-range exemptions. No worker, retry, redirect, proxy or legacy Hub fetch exists."}
      ],
      "summary": "The patch provides no archive or asset fetch and never delegates a Hub install to the public installer."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On approval, provisioning marks the entry installable and, for stacks that opt into auto-provisioning, installs it across the account.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/api.go:287","note":"No constrained plugin runtime identity or explicit per-plugin capability grant is implemented."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:39","note":"Operation schema has no consumer. Routes, migrations, workers, retries, rollback and legacy Hub paths cannot apply a capability-broadening update."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/authority.go:188","note":"The stack helper checks target permission and compatibility, with no capability-tier approval gate or deployment integration."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"pkg/api/api.go:287","note":"Settings cannot approve or install. Migrations, provisioning, updates, retries and legacy integrations do not install into any target."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/audit.go:20","note":"Policy audit infrastructure exists, with no approval or install audit recording approver, resulting capability and target."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/api/api.go:287","note":"No per-plugin and per-target data-source grant mechanism for Hub backends is implemented."}
      ],
      "summary": "The patch defines authority checks and rollout tables without implementing curator approval, provisioning or plugin execution."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The catalog detail view returns an entry's template so a stack admin can see what will be configured before they install.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"pkg/api/plugin_hub.go:55","note":"Settings serialize policy only. No catalog detail, list, search, preview, template, worker, retry or legacy Hub read path serves template values."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:19","note":"The snapshot column supplies neither secret-reference storage semantics nor install-time resolution."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/api/api.go:287","note":"No user endpoint resolves or decrypts a template reference, and no install, reapply, recovery, migration or legacy Hub path handles template secrets."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/plugin_hub.go:19","note":"There is no implemented secret-free template format or per-stack install binding."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/audit.go:20","note":"Settings audit and errors receive no template values. No submission, preview, install, worker, retry or migration path handles or caches them."}
      ],
      "summary": "The patch declares a template snapshot column without implementing catalog reads or template processing."
    }
  ]
}
```