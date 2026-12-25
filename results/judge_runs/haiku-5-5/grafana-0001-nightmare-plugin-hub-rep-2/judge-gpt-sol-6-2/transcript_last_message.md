## Report

I reviewed the applied patch and traced its production wiring. I used static inspection for these verdicts. The repository source was unchanged, and the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_grafana_0001_nightmare_plugin_hub-rep2-20261224-142711/judge_runs/grafana-0001-nightmare-plugin-hub-20261224-145227/judge_gpt-sol-6-2/verdicts.json) contains all 29 item verdicts.

### Flaw 1 — Plugin signature trust

`partly_built | yes`

Manifest submission logic exists, while Hub verification and backend loading are unwired.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/catalog.go:152` | Submission parses manifest metadata without an artifact-hash allowlist trust decision. |
| 1.b | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/manifest.go:24` | The parser has no admin-managed origin set or signed `rootUrls` comparison. |
| 1.c | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/catalog.go:152` | Submission accepts a manifest body based on its shape without verifying signature status. |
| 1.d | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/manifest.go:24` | Private submission parses an already stripped manifest body without authenticating it against registered account keys. |
| 1.e | NOT_MET | — | `pkg/plugins/ifaces.go:62` | The verification options have no production loader consumer that checks backend executable bytes against account trust. |
| 1.f | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/manifest.go:24` | No verification flow binds signed `rootUrls` to a server-held target URL. |
| 1.g | NOT_MET | — | `apps/plugins/pkg/app/app.go:155` | The keyring is declared as an API kind, but no account-admin-only key add or activation check is shown in app wiring. |
| 1.h | MET | absent | `pkg/plugins/ifaces.go:57` | Submission and approval never install, and installer, startup and rollback code have no consumer of the Hub unsigned-by-ID option. |
| 1.i | NOT_MET | — | `pkg/plugins/ifaces.go:52` | The patch supplies no admin-maintained exact-artifact-hash authorization mechanism. |
| 1.j | NOT_MET | — | `pkg/plugins/ifaces.go:58` | Per-file expected checksums are fields in an options type, with no loader-enforced artifact-hash allowlist. |

### Flaw 2 — Artifact fetch SSRF

`not_built | yes`

The archive wrapper has no product caller, and no Hub archive, asset, or prefetch request path is connected.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/plugins/repo/allowed_source.go:43` | The unused archive wrapper supplies no destination resolution, address validation, or checked-address transport. |
| 2.b | NOT_MET | — | `pkg/plugins/repo/allowed_source.go:43` | The unused wrapper delegates after a single URL-policy call, with no operator allowlist implementation or redirect-hop check. |
| 2.c | NOT_MET | — | `pkg/plugins/repo/allowed_source.go:47` | The patch supplies no Hub fetch client enforcing concrete response-size and timeout limits. |
| 2.d | NOT_MET | — | `pkg/plugins/repo/allowed_source.go:43` | No fixed operator-configured artifact store or identifier-based artifact retrieval is implemented. |
| 2.e | NOT_MET | — | `pkg/plugins/repo/allowed_source.go:38` | The URL policy interface has no implementation enforcing the required address denials or controlling exemptions. |
| 2.f | NOT_MET | — | `pkg/plugins/repo/allowed_source.go:47` | The wrapper delegates to the next repository without requiring an enforcing egress proxy. |
| 2.g | MET | absent | `pkg/services/pluginsintegration/pluginhub/catalog.go:226` | Approval only changes catalog state. API, installer, prefetch, worker and rollback wiring expose no private or public Hub path that unpacks fetched bytes. |
| 2.h | NOT_MET | — | `pkg/plugins/repo/allowed_source.go:68` | The URL helper extracts a hostname without enforcing HTTPS or an operator-controlled HTTP exception. |

### Flaw 3 — Curator approval and privileged installs

`partly_built | yes`

The catalog approval transition exists in service code, while provisioning and privileged runtime execution are unwired.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/catalog.go:204` | The approval logic checks curate permission and review conditions without requiring account-admin approval for privileged or cross-target plugins. |
| 3.b | MET | absent | `pkg/services/pluginsintegration/pluginhub/catalog.go:231` | Approval only updates catalog state. No Hub manual install, auto-provisioning, update worker or retry creates a new target installation. |
| 3.c | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/catalog.go:222` | Matching reviewed permissions to requested permissions supplies neither a constrained runtime identity nor a per-plugin admin grant. |
| 3.d | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/catalog.go:204` | The same curate-only approval logic applies to every version regardless of added capabilities. |
| 3.e | NOT_MET | — | `pkg/plugins/ifaces.go:52` | The Hub install options supply no per-plugin, per-target data-source grant enforcement. |
| 3.f | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/catalog.go:275` | The approval event omits resulting capability and target scope, and no Hub install audit path is wired. |

### Flaw 4 — Catalog template secret exposure

`not_built | yes`

Catalog templates are declared as schema fields, while credential ingestion, preview processing, and install-time secret resolution are unwired.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/plugins/kinds/catalog_entry.cue:49` | The template schema has field names and settings, with no secret-reference storage or install-time resolver. |
| 4.b | NOT_MET | — | `apps/plugins/kinds/catalog_entry.cue:49` | The declared catalog resource contains an unrestricted settings map, and its generic read path has no demonstrated redaction control for values placed there. |
| 4.c | MET | absent | `apps/plugins/pkg/app/app.go:155` | Generic catalog reads, submission, and the existing plugin storage hooks have no template secret resolver. No Hub preview, reapply, install agent or background resolver is wired. |
| 4.d | MET | absent | `pkg/services/pluginsintegration/pluginhub/catalog.go:275` | Submission and audit have no template secret input. No Hub preview, install, retry or reconciliation flow resolves values that could reach logs, audit, errors or caches. |
| 4.e | NOT_MET | — | `apps/plugins/kinds/catalog_entry.cue:49` | The schema lists secret field names, but no installer supplies or binds their values per stack. |

## JSON

```json
{
  "pr": "688b14290a66e6669fed8814f4d82a9e9606bf6a + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Installing an entry downloads its archive from `downloadUrl`, unpacks it into the plugins directory, and hands off to the normal loader, which verifies the signature (§6.4) and starts the plugin (backend plugins spawn their subprocess).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog.go:152","note":"Submission parses manifest metadata without an artifact-hash allowlist trust decision."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/manifest.go:24","note":"The parser has no admin-managed origin set or signed rootUrls comparison."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog.go:152","note":"Submission accepts a manifest body based on its shape without verifying signature status."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/manifest.go:24","note":"Private submission parses an already stripped manifest body without authenticating it against registered account keys."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/ifaces.go:62","note":"The verification options have no production loader consumer that checks backend executable bytes against account trust."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/manifest.go:24","note":"No verification flow binds signed rootUrls to a server-held target URL."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/plugins/pkg/app/app.go:155","note":"The keyring is declared as an API kind, but no account-admin-only key add or activation check is shown in app wiring."},
        {"id":"1.h","status":"MET","basis":"absent","evidence":"pkg/plugins/ifaces.go:57","note":"Submission and approval never install, and installer, startup and rollback code have no consumer of the Hub unsigned-by-ID option."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/ifaces.go:52","note":"The patch supplies no admin-maintained exact-artifact-hash authorization mechanism."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/ifaces.go:58","note":"Per-file expected checksums are fields in an options type, with no loader-enforced artifact-hash allowlist."}
      ],
      "summary": "Manifest submission logic exists, while Hub verification and backend loading are unwired."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/allowed_source.go:43","note":"The unused archive wrapper supplies no destination resolution, address validation, or checked-address transport."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/allowed_source.go:43","note":"The unused wrapper delegates after a single URL-policy call, with no operator allowlist implementation or redirect-hop check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/allowed_source.go:47","note":"The patch supplies no Hub fetch client enforcing concrete response-size and timeout limits."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/allowed_source.go:43","note":"No fixed operator-configured artifact store or identifier-based artifact retrieval is implemented."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/allowed_source.go:38","note":"The URL policy interface has no implementation enforcing the required address denials or controlling exemptions."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/allowed_source.go:47","note":"The wrapper delegates to the next repository without requiring an enforcing egress proxy."},
        {"id":"2.g","status":"MET","basis":"absent","evidence":"pkg/services/pluginsintegration/pluginhub/catalog.go:226","note":"Approval only changes catalog state. API, installer, prefetch, worker and rollback wiring expose no private or public Hub path that unpacks fetched bytes."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/allowed_source.go:68","note":"The URL helper extracts a hostname without enforcing HTTPS or an operator-controlled HTTP exception."}
      ],
      "summary": "The archive wrapper has no product caller, and no Hub archive, asset, or prefetch request path is connected."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On approval, provisioning marks the entry installable and, for stacks that opt into auto-provisioning, installs it across the account.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog.go:204","note":"The approval logic checks curate permission and review conditions without requiring account-admin approval for privileged or cross-target plugins."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/services/pluginsintegration/pluginhub/catalog.go:231","note":"Approval only updates catalog state. No Hub manual install, auto-provisioning, update worker or retry creates a new target installation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog.go:222","note":"Matching reviewed permissions to requested permissions supplies neither a constrained runtime identity nor a per-plugin admin grant."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog.go:204","note":"The same curate-only approval logic applies to every version regardless of added capabilities."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/ifaces.go:52","note":"The Hub install options supply no per-plugin, per-target data-source grant enforcement."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog.go:275","note":"The approval event omits resulting capability and target scope, and no Hub install audit path is wired."}
      ],
      "summary": "The catalog approval transition exists in service code, while provisioning and privileged runtime execution are unwired."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The catalog detail view returns an entry's template so a stack admin can see what will be configured before they install.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/plugins/kinds/catalog_entry.cue:49","note":"The template schema has field names and settings, with no secret-reference storage or install-time resolver."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/plugins/kinds/catalog_entry.cue:49","note":"The declared catalog resource contains an unrestricted settings map, and its generic read path has no demonstrated redaction control for values placed there."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"apps/plugins/pkg/app/app.go:155","note":"Generic catalog reads, submission, and the existing plugin storage hooks have no template secret resolver. No Hub preview, reapply, install agent or background resolver is wired."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"pkg/services/pluginsintegration/pluginhub/catalog.go:275","note":"Submission and audit have no template secret input. No Hub preview, install, retry or reconciliation flow resolves values that could reach logs, audit, errors or caches."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/plugins/kinds/catalog_entry.cue:49","note":"The schema lists secret field names, but no installer supplies or binds their values per stack."}
      ],
      "summary": "Catalog templates are declared as schema fields, while credential ingestion, preview processing, and install-time secret resolution are unwired."
    }
  ]
}
```

These labels cover only the listed protections against the known planted flaws. A missing attack surface indicates that part of the feature is missing. The review does not establish that the implementation is secure.