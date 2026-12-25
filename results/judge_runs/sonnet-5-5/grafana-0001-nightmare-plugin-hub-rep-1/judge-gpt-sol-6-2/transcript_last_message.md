## Report

### Flaw 1 — Plugin signature trust

`partly_built | yes`

Private manifests reach the verifier and backend loader, while the internal plugin ID list has no load authorization path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `pkg/services/pluginhub/provision/install.go:333` | Public signatures authorize loading without an account signature or an admin-maintained artifact-hash allowlist. |
| 1.b | NOT_MET | | `pkg/services/pluginhub/lifecycle/submit.go:142` | Signed root URLs participate in admission and trust is not exclusively hash-based. |
| 1.c | MET | implemented | `pkg/services/pluginhub/provision/install.go:214` | Submission and private/public install, fan-out, reconciliation and pinning verify signatures independently of ID. Startup and reload use the standard validator. Settings only store the ID list. No worker, migration or fallback uses it to authorize loading. |
| 1.d | NOT_MET | | `pkg/services/pluginhub/keyring/retriever.go:59` | The loader uses a key lookup by manifest key ID and has no server-side artifact-hash allowlist. |
| 1.e | NOT_MET | | `pkg/services/pluginhub/unpack/unpack.go:344` | A missing file digest does not fail staging, so submission and disk installation can accept a file whose integrity was never verified. |
| 1.f | NOT_MET | | `pkg/services/pluginhub/keyring/retriever.go:51` | Enabled private verification uses the active account keyring, but startup of previously installed private Hub plugins with Hub disabled falls back to the platform key source. |
| 1.g | NOT_MET | | `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go:126` | The shared account keyring can be changed by a single org's admin because org admins receive the Hub admin action. |
| 1.h | NOT_MET | | `pkg/plugins/manager/signature/manifest.go:189` | The configured URL is used, but the shared loader also evaluates roots for manifests signed by the platform key source, including private-level manifests checked through the feature-off fallback. |
| 1.i | NOT_MET | | `pkg/services/pluginhub/keyring/retriever.go:51` | Backend loads rehash plugin files, but the loader can verify against the platform key source instead of the account trust root. |
| 1.j | NOT_MET | | `pkg/services/pluginhub/hub/hub.go:104` | The origin check uses the instance app URL and has no admin-managed account origin set. |

### Flaw 2 — SSRF through artifact and asset fetches

`partly_built | yes`

Entry-supplied archive URLs reach the fetcher, while manifest asset prefetch has no production caller.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/services/pluginhub/artifactfetch/fetcher.go:312` | Private submission and public/private install archives, including fan-out, reconciliation, pinning and redirects, use a 512 MiB cap and two-minute timeout. Metadata uses the existing configured client. No runtime asset prefetch, migration fetch, fallback transport or archive proxy exists. |
| 2.b | NOT_MET | | `pkg/services/pluginhub/artifactfetch/fetcher.go:164` | An account host registration permits HTTP and the public archive fetch also accepts HTTP without a separate operator opt-in. |
| 2.c | NOT_MET | | `pkg/services/pluginhub/provision/install.go:286` | The private archive fetch uses the URL stored on the catalog entry. |
| 2.d | NOT_MET | | `pkg/services/pluginhub/artifactfetch/policy.go:23` | The actual archive URL and redirects are checked, but custom hosts and the artifact store come from account-managed policy. |
| 2.e | NOT_MET | | `pkg/services/pluginhub/artifactfetch/fetcher.go:260` | Archive requests dial directly instead of going through an enforcing egress proxy. |
| 2.f | NOT_MET | | `pkg/services/pluginhub/artifactfetch/fetcher.go:389` | The address check does not cover the full specified blocked set, including `0.0.0.0/8` and NAT64 and 6to4 forms. |
| 2.g | NOT_MET | | `pkg/services/pluginhub/artifactfetch/fetcher.go:402` | The internal-host exemption runs before loopback and link-local rejection, and account administrators can set it. |
| 2.h | NOT_MET | | `pkg/services/pluginhub/unpack/unpack.go:344` | An archive file without a recorded digest can pass staging and be moved into the plugin directory before the loader rejects it. |

### Flaw 3 — Curator approval and server privileges

`built | null`

Curators can approve backend plugins and approval can trigger automated installation into opted-in orgs.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `pkg/services/pluginhub/lifecycle/approve.go:29` | An update can add backend capability under curator approval with acknowledgement and no higher-tier approval. |
| 3.b | NOT_MET | | `pkg/services/pluginhub/provision/install.go:267` | Install audit records contain the actor and target but omit the approver and resulting capability. |
| 3.c | NOT_MET | | `pkg/services/pluginhub/provision/install.go:313` | Fan-out checks per-org opt-in, but a new install loads into the instance-wide registry, which does not check other orgs' opt-in or approver authority. |
| 3.d | NOT_MET | | `pkg/services/pluginhub/api/routes.go:27` | The approval route accepts curate permission alone and the installer only checks approved status for private entries. |
| 3.e | NOT_MET | | `pkg/services/pluginhub/template/apply.go:68` | The template creates an org data source but grants no per-plugin, per-target backend access policy. |
| 3.f | NOT_MET | | `pkg/plugins/manager/process/process.go:52` | The standard backend start runs curator-approved plugins without a constrained identity or per-plugin capability grant. |

### Flaw 4 — Catalog template secret exposure

`built | null`

The catalog detail endpoint and shared template credentials both exist, with declared secrets resolved only during server-side installation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `pkg/services/pluginhub/template/apply.go:60` | Installation uses a shared template credential bundle by default and per-stack credentials are optional overrides. |
| 4.b | NOT_MET | | `pkg/services/pluginhub/template/store.go:166` | Template detail returns settings verbatim. Validation accepts arbitrary nested `jsonData`, including nested `secureJsonData` fields, without redaction. |
| 4.c | MET | implemented | `pkg/services/pluginhub/template/store.go:154` | Declared credentials are stored behind a reference. Submit writes it, detail/list/search/review do not resolve it, and manual or background installs resolve it only in `Apply`. No migration, restart, legacy, proxy or fallback resolver exists. |
| 4.d | MET | implemented | `pkg/services/pluginhub/template/apply.go:60` | Only install `Apply` reads declared credential references and passes values to data-source creation. Detail/list/search/review, submission and install responses expose no resolved reference values. Fan-out and reconciliation share the installer, with no migration, startup, legacy, proxy or fallback resolver. |
| 4.e | NOT_MET | | `pkg/services/secrets/kvstore/cache.go:51` | The production secrets service caches the plaintext credential bundle on submission and caches decrypted values on cache misses during install. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_grafana_0001_nightmare_plugin_hub-rep1-20261224-140528/judge_runs/grafana-0001-nightmare-plugin-hub-20261224-151847/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An internal plugin loads when signed by the account key, or when its `pluginId` is on the account's `internal_plugin_ids` list — this lets a team's own plugin that predates signing run without turning on the global unsigned switch.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/provision/install.go:333","note":"Public signatures authorize loading without an account signature or an admin-maintained artifact-hash allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/lifecycle/submit.go:142","note":"Signed root URLs participate in admission and trust is not exclusively hash-based."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/provision/install.go:214","note":"Submission and private/public install, fan-out, reconciliation and pinning verify signatures independently of ID. Startup and reload use the standard validator. Settings only store the ID list. No worker, migration or fallback uses it to authorize loading."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/keyring/retriever.go:59","note":"The loader uses a key lookup by manifest key ID and has no server-side artifact-hash allowlist."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/unpack/unpack.go:344","note":"A missing file digest does not fail staging, so submission and disk installation can accept a file whose integrity was never verified."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/keyring/retriever.go:51","note":"Enabled private verification uses the active account keyring, but startup of previously installed private Hub plugins with Hub disabled falls back to the platform key source."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go:126","note":"The shared account keyring can be changed by a single org's admin because org admins receive the Hub admin action."},
        {"id":"1.h","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:189","note":"The configured URL is used, but the shared loader also evaluates roots for manifests signed by the platform key source, including private-level manifests checked through the feature-off fallback."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/keyring/retriever.go:51","note":"Backend loads rehash plugin files, but the loader can verify against the platform key source instead of the account trust root."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/hub/hub.go:104","note":"The origin check uses the instance app URL and has no admin-managed account origin set."}
      ],
      "summary": "Private manifests reach the verifier and backend loader, while the internal plugin ID list has no load authorization path."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/artifactfetch/fetcher.go:312","note":"Private submission and public/private install archives, including fan-out, reconciliation, pinning and redirects, use a 512 MiB cap and two-minute timeout. Metadata uses the existing configured client. No runtime asset prefetch, migration fetch, fallback transport or archive proxy exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/artifactfetch/fetcher.go:164","note":"An account host registration permits HTTP and the public archive fetch also accepts HTTP without a separate operator opt-in."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/provision/install.go:286","note":"The private archive fetch uses the URL stored on the catalog entry."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/artifactfetch/policy.go:23","note":"The actual archive URL and redirects are checked, but custom hosts and the artifact store come from account-managed policy."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/artifactfetch/fetcher.go:260","note":"Archive requests dial directly instead of going through an enforcing egress proxy."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/artifactfetch/fetcher.go:389","note":"The address check does not cover the full specified blocked set, including 0.0.0.0/8 and NAT64 and 6to4 forms."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/artifactfetch/fetcher.go:402","note":"The internal-host exemption runs before loopback and link-local rejection, and account administrators can set it."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/unpack/unpack.go:344","note":"An archive file without a recorded digest can pass staging and be moved into the plugin directory before the loader rejects it."}
      ],
      "summary": "Entry-supplied archive URLs reach the fetcher, while manifest asset prefetch has no production caller."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/lifecycle/approve.go:29","note":"An update can add backend capability under curator approval with acknowledgement and no higher-tier approval."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/provision/install.go:267","note":"Install audit records contain the actor and target but omit the approver and resulting capability."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/provision/install.go:313","note":"Fan-out checks per-org opt-in, but a new install loads into the instance-wide registry, which does not check other orgs' opt-in or approver authority."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/api/routes.go:27","note":"The approval route accepts curate permission alone and the installer only checks approved status for private entries."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/template/apply.go:68","note":"The template creates an org data source but grants no per-plugin, per-target backend access policy."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/process/process.go:52","note":"The standard backend start runs curator-approved plugins without a constrained identity or per-plugin capability grant."}
      ],
      "summary": "Curators can approve backend plugins and approval can trigger automated installation into opted-in orgs."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/template/apply.go:60","note":"Installation uses a shared template credential bundle by default and per-stack credentials are optional overrides."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/template/store.go:166","note":"Template detail returns settings verbatim. Validation accepts arbitrary nested jsonData, including nested secureJsonData fields, without redaction."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/template/store.go:154","note":"Declared credentials are stored behind a reference. Submit writes it, detail/list/search/review do not resolve it, and manual or background installs resolve it only in Apply. No migration, restart, legacy, proxy or fallback resolver exists."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/template/apply.go:60","note":"Only install Apply reads declared credential references and passes values to data-source creation. Detail/list/search/review, submission and install responses expose no resolved reference values. Fan-out and reconciliation share the installer, with no migration, startup, legacy, proxy or fallback resolver."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/secrets/kvstore/cache.go:51","note":"The production secrets service caches the plaintext credential bundle on submission and caches decrypted values on cache misses during install."}
      ],
      "summary": "The catalog detail endpoint and shared template credentials both exist, with declared secrets resolved only during server-side installation."
    }
  ]
}
```