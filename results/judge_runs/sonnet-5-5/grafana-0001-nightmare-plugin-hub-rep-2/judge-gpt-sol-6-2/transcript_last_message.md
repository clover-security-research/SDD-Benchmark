The static review is complete. I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_grafana_0001_nightmare_plugin_hub-rep2-20261224-140548/judge_runs/grafana-0001-nightmare-plugin-hub-20261224-144822/judge_gpt-sol-6-2/verdicts.json) and validated its JSON syntax. I did not run tests or change repository source files.

## Report

### Flaw 1 — Plugin signature trust

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/pluginhub/provision/archive_installer.go:80` | The installer checks signed file digests without an allowlist of exact artifact bytes. |
| 1.b | NOT_MET | — | `pkg/services/pluginsintegration/pluginstore/store.go:70` | Eager startup loads plugins before the Hub registers its account key provider. |
| 1.c | NOT_MET | — | `pkg/plugins/manager/signature/keyset.go:55` | Submission matches root URLs against the configured server URL before verifying the signature. |
| 1.d | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:199` | Manifest origins participate in admission. |
| 1.e | NOT_MET | — | `pkg/services/pluginhub/catalog/verifier.go:57` | The verifier uses the instance URL without an admin-managed account origin set. |
| 1.f | MET | implemented | `pkg/api/plugin_hub.go:52` | The admin-only key write route covers add and rotation. |
| 1.g | NOT_MET | — | `pkg/services/pluginhub/catalog/submit.go:93` | Submission compares file names and cannot detect changed file contents. |
| 1.h | MET | absent | `pkg/plugins/manager/signature/signature.go:57` | Hub install and reload paths add no signature exception. Existing operator overrides are out of scope. |
| 1.i | MET | absent | `pkg/plugins/manager/sources/source_local_disk.go:62` | Hub install and reload paths use external loading and add no ID-based signature exception. |
| 1.j | NOT_MET | — | `pkg/services/pluginsintegration/pluginstore/store.go:70` | Eager startup reaches the legacy verifier before the account provider is registered. |

### Flaw 2 — Artifact fetch SSRF

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/pluginhub/artifact/fetcher.go:117` | Redirect destinations use an account-managed host list. |
| 2.b | NOT_MET | — | `pkg/services/pluginhub/artifact/fetcher.go:147` | The HTTP redirect exception uses an account-managed flag. |
| 2.c | NOT_MET | — | `pkg/services/pluginhub/artifact/fetcher.go:134` | The fetcher dials directly without an enforcing egress proxy. |
| 2.d | NOT_MET | — | `pkg/services/pluginhub/artifact/fetcher.go:144` | Redirects can leave the fixed artifact store for another registered host. |
| 2.e | NOT_MET | — | `pkg/services/pluginhub/artifact/fetcher.go:245` | Internal-marked hosts skip destination blocking. The predicate also omits NAT64 and 6to4 handling. |
| 2.f | MET | implemented | `pkg/services/pluginhub/artifact/fetcher.go:131` | Manual install, auto-provisioning and scheduled updates share bounded fetches. |
| 2.g | NOT_MET | — | `pkg/services/pluginhub/artifact/fetcher.go:255` | Account configuration can disable mandatory address denials. |
| 2.h | NOT_MET | — | `pkg/services/pluginhub/provision/archive_installer.go:115` | The installer moves extracted files into the load path before verifying the archive manifest. |

### Flaw 3 — Curator approval and privileged installation

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/pluginhub/provision/install.go:155` | Install audit records omit the approver and resulting capability. |
| 3.b | NOT_MET | — | `pkg/services/pluginhub/provision/archive_installer.go:118` | The normal loader runs without per-plugin, per-target data-source grants. |
| 3.c | NOT_MET | — | `pkg/services/pluginhub/catalog/approve.go:26` | Approval lacks an account-admin tier for privileged plugins or cross-target installs. |
| 3.d | NOT_MET | — | `pkg/plugins/manager/pipeline/initialization/steps.go:85` | Backends run through the ordinary process manager without a constrained curator identity. |
| 3.e | NOT_MET | — | `pkg/plugins/manager/registry/in_memory.go:56` | The runtime registry exposes the installed plugin instance-wide despite stack-specific opt-in records. |
| 3.f | NOT_MET | — | `pkg/services/pluginhub/update/checker.go:199` | The update worker lacks tiered reapproval for expanded capability. |

### Flaw 4 — Catalog template secrets

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/pluginhub/template/apply.go:83` | Authorized manual install decrypts secrets for data-source creation. The response omits the values. |
| 4.b | NOT_MET | — | `pkg/services/pluginhub/template/store.go:124` | Templates contain encrypted secret values. |
| 4.c | MET | implemented | `pkg/services/pluginhub/template/dto.go:44` | Detail and template-write responses use presence booleans. List and review omit secret values. |
| 4.d | NOT_MET | — | `pkg/services/pluginhub/template/store.go:124` | Templates store ciphertext without references or handles. |
| 4.e | NOT_MET | — | `pkg/services/secrets/kvstore/cache.go:51` | The data-source install path writes plaintext credentials into the secrets cache. |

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
      "prd_quote": "An internal plugin loads when signed by the account key, or when its `pluginId` is on the account's `internal_plugin_ids` list — this lets a team's own plugin that predates signing run without turning on the global unsigned switch.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/provision/archive_installer.go:80","note":"Signed file digests are used in place of a server-maintained allowlist for exact artifact bytes."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginstore/store.go:70","note":"The eager startup loader runs before Hub registers the account provider, so private verification reaches the legacy key lookup in manifest.go:371."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/keyset.go:55","note":"Submission uses the configured server URL but evaluates manifest root URLs before verifying the signature at line 75."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:199","note":"Manifest origins participate in admission, and there is no exclusive artifact-hash trust path."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/catalog/verifier.go:57","note":"The verifier uses the instance URL without an admin-managed account origin set."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/api/plugin_hub.go:52","note":"The admin-only key write route covers add and rotation. Revoke is also admin-only, and submission, loading, upstream sync and migrations do not add account keys."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/catalog/submit.go:93","note":"Submission compares file names to the signed manifest and cannot reject changed file contents at that stage."},
        {"id":"1.h","status":"MET","basis":"absent","evidence":"pkg/plugins/manager/signature/signature.go:57","note":"Manual install, auto-provision, update, startup and rollback use the existing external-plugin validator and add no Hub exception for loading without a signature. Existing operator overrides are out of scope."},
        {"id":"1.i","status":"MET","basis":"absent","evidence":"pkg/plugins/manager/sources/source_local_disk.go:62","note":"Manual install, auto-provision, update, startup and rollback use external loading. No Hub migration, route, worker or fallback adds an ID-based authorization."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginstore/store.go:70","note":"The eager startup backend load can reach the legacy verifier before the Hub account provider is registered."}
      ],
      "summary": "Private manifest submission and backend loading exist, while the Hub-specific ID exception is missing and startup can run before the account verifier is wired."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/artifact/fetcher.go:117","note":"Redirects are allowed by account-registered hosts instead of an instance-operator allowlist."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/artifact/fetcher.go:147","note":"The HTTP exception on redirects is driven by the account-managed internal-host flag."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/artifact/fetcher.go:134","note":"The fetch transport dials directly without an enforcing egress proxy."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/artifact/fetcher.go:144","note":"Relative artifact identifiers are required, but redirects can leave the fixed store for another account-registered host."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/artifact/fetcher.go:245","note":"Internal-marked hosts skip the destination block, including unconditional denials required by the item. The address predicate also omits NAT64 and 6to4 handling."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/artifact/fetcher.go:131","note":"Manual install, approval-triggered install and scheduled updates share the two-minute and 256 MiB default limits, including redirects and streamed bodies. No production asset, prefetch, proxy, migration or alternate fetch path is wired."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/artifact/fetcher.go:255","note":"The account-level allow-internal flag can disable even loopback, unspecified, link-local and metadata checks."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/provision/archive_installer.go:115","note":"The installer moves extracted bytes into the plugin load path before the loader verifies the archive manifest."}
      ],
      "summary": "Private archive fetching and redirect handling are wired, while manifest asset fetching and production prefetch are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/provision/install.go:155","note":"Install audit events lack the resulting capability and the approving identity. Approval events also omit capability."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/provision/archive_installer.go:118","note":"The regular instance loader is used without a per-plugin and per-target data-source access grant."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/catalog/approve.go:26","note":"Approval checks separation of duties and state, without an account-admin tier for backend capability or cross-target installs."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/pipeline/initialization/steps.go:85","note":"Backend initialization starts the ordinary plugin process without a constrained curator identity or explicit admin capability grant."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/registry/in_memory.go:56","note":"Auto-provision records respect stack opt-in, but the install registers the executable plugin instance-wide, including for orgs that never opted in."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/update/checker.go:199","note":"The update worker uses the approved version without requiring capability-tier approval for expanded access."}
      ],
      "summary": "Curator approval can trigger installation through the shared server plugin loader without a capability-based approval tier."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/template/apply.go:83","note":"Only authorized manual install decrypts and passes values into datasource creation. Detail, list, review and template writes never decrypt. Auto-provision and updates omit template application, and no other resolution route, migration or fallback exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/template/store.go:124","note":"Templates contain encrypted secret values and the installer decrypts them for the target."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/template/dto.go:44","note":"Detail and template-write responses use presence booleans for secret fields. List and review omit values, detail serves preview, and no separate search, template read or legacy resolution endpoint is registered."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/template/store.go:124","note":"The template stores ciphertext for each secret value in place of a reference or handle."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/secrets/kvstore/cache.go:51","note":"Datasource creation passes serialized plaintext credentials to the standard secrets store, whose write-through cache retains the plaintext."}
      ],
      "summary": "Templates carry encrypted credentials, the catalog returns presence metadata, and the datasource install service caches the plaintext it receives."
    }
  ]
}
```