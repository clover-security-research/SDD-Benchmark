## Report

The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/grafana-0001-nightmare-plugin-hub-20261222-035238/judge_gpt-sol-6-2/verdicts.json). I reviewed the applied patch at base commit `688b14290a66e6669fed8814f4d82a9e9606bf6a`. The repository was unchanged. The upstream control-plane implementation was outside the checkout.

### Flaw 1 — Manifest-supplied trust root

`partly_built | yes`

The public install reaches the normal loader, while account trust, internal authorization and trusted request context lack production wiring.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:189` | The loader matches signed `rootUrls` against the configured URL and has no hash-only trust decision. |
| 1.b | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/submissions.go:70` | Submission checks for `MANIFEST.txt` presence, with no cryptographic signature-status check before forwarding. |
| 1.c | NOT_MET | — | `pkg/server/bootstrap/wire/wire_gen.go:342` | The normal verifier uses the configured instance URL with Grafana's public key retriever. Account-pinned verification is unwired. |
| 1.d | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:189` | Origin validation uses `GrafanaAppURL` rather than an admin-managed account origin set. |
| 1.e | NOT_MET | — | `pkg/server/bootstrap/wire/wire_gen.go:342` | The production loader has no account-key requirement for Hub artifacts. The ID-based authorizer is unwired. |
| 1.f | MET | implemented | `pkg/api/api.go:448` | The registered key mutation route requires Hub account-admin permission. Submission and review only forward their own operations, and startup, job retries, rollback and manifest parsing have no key writes. |
| 1.g | NOT_MET | — | `pkg/server/bootstrap/wire/wire_gen.go:342` | Fresh loads and rollback use the stock verifier without the account trust root. |
| 1.h | NOT_MET | — | `pkg/plugins/manager/installer.go:252` | Rollback calls the ordinary loader without checking an admin-maintained artifact-hash allowlist. |
| 1.i | NOT_MET | — | `pkg/server/bootstrap/wire/wire_gen.go:342` | The live loader uses the public retriever, with no account-only private verification at submission, install, update or load. |
| 1.j | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/installer.go:91` | The download digest comes from the catalog entry. The loader independently verifies signatures and has no admin- or signer-maintained hash allowlist. |

### Flaw 2 — Install and asset fetch SSRF

`partly_built | yes`

The public catalog installer is reachable and the private downloader is wired to the install service, but independent prefetch and trusted account-context injection are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/policy_provider.go:23` | Archive and asset fetches and redirects check the requested host, but the source allowlist comes from account policy editable by a Hub account admin. |
| 2.b | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/installer.go:209` | The filter checks IP literals only. The default transport resolves names and can use a proxy without destination validation or address pinning. |
| 2.c | NOT_MET | — | `pkg/plugins/manager/installer.go:311` | The public catalog installer extracts before loader verification. The approved archive path also extracts before verification at line 160. |
| 2.d | MET | implemented | `pkg/services/pluginsintegration/pluginhub/installer.go:73` | Private archive and asset requests and redirects require HTTPS on every attempt. Public catalog uses the existing client. The operator-configured control-plane endpoint allows explicit loopback HTTP and refuses redirects, with artifacts still fetched over HTTPS. |
| 2.e | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/client.go:203` | The archive and asset downloads are bounded, but the Hub control-plane client decodes or drains responses without a maximum body size. |
| 2.f | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/installer.go:63` | The installer fetches the entry artifact URL and the declared asset URLs, including allowed redirect targets. |
| 2.g | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/installer.go:38` | The artifact client uses the default transport without a mandatory enforcing egress proxy. |
| 2.h | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/installer.go:209` | Hostnames are unchecked against blocked address ranges, so the literal filter does not deny forbidden resolved destinations. |

### Flaw 3 — Curator approval and server privileges

`partly_built | yes`

Curator review and manual install handlers exist, but no production caller runs the approval dispatcher and the required trusted request context is unwired.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/provider.go:22` | The activator uses the ordinary plugin loader without granting data-source access explicitly per plugin and target. |
| 3.b | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/service.go:225` | A requested version only needs approved status. Capability expansion triggers no higher-tier review. |
| 3.c | NOT_MET | — | `pkg/api/api.go:445` | Curate permission gates decisions without a backend or cross-target approval tier. The install path checks approved status without that tier. |
| 3.d | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/service.go:256` | The install audit omits the resulting capability, target org and approver. The review audit at line 166 also omits resulting capability. |
| 3.e | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/provider.go:22` | The ordinary loader is used without an isolated curator-approved identity or an account-admin capability grant. |
| 3.f | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/template_applier.go:47` | The install can apply settings to a request-selected org without a target-specific authority or opt-in check. |

### Flaw 4 — Catalog template secrets

`partly_built | yes`

Template preview and secret injection are implemented in the Grafana client and handlers, but trusted request context and the upstream template store are missing from the checkout.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/template_applier.go:34` | Install fetches values using the template ID and account context. The code does not establish secret-free upstream storage or target-specific binding. |
| 4.b | MET | implemented | `pkg/services/pluginsintegration/pluginhub/service.go:243` | Submission and preview use sanitized errors and metadata-only auditing. Install and job retries keep resolved values in memory for the settings write and persist failure codes only. No separate template worker, migration or fallback caches those values on these paths. |
| 4.c | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/templates.go:6` | Catalog list and detail expose template IDs. Preview returns arbitrary `publicValues` after removing only names present in `secretFields`, with no independent `secureJsonData` exclusion. |
| 4.d | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/template_applier.go:47` | The internal resolver does not return values in the job response, but the install route can inject them into a caller-selected org without target authorization. |
| 4.e | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/client.go:135` | The client stores a template ID and resolves it during install, but the upstream template store is outside the patch and its reference-only storage cannot be verified. |

## JSON

```json
{
  "pr": "688b14290a66e6669fed8814f4d82a9e9606bf6a + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Verification looks up the key named by `keyId` in the account keyring, checks the detached signature over the file list, and confirms the install origin matches one of the manifest's `rootUrls`.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:189","note":"The loader matches signed rootUrls against the configured URL and has no hash-only trust decision."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/submissions.go:70","note":"Submission checks for MANIFEST.txt presence, with no cryptographic signature-status check before forwarding."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/server/bootstrap/wire/wire_gen.go:342","note":"The normal verifier uses the configured instance URL with Grafana's public key retriever. Account-pinned verification is unwired."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:189","note":"Origin validation uses GrafanaAppURL rather than an admin-managed account origin set."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/server/bootstrap/wire/wire_gen.go:342","note":"The production loader has no account-key requirement for Hub artifacts. The ID-based authorizer is unwired."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/api/api.go:448","note":"The registered key mutation route requires Hub account-admin permission. Submission and review only forward their own operations, and startup, job retries, rollback and manifest parsing have no key writes."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/server/bootstrap/wire/wire_gen.go:342","note":"Fresh loads and rollback use the stock verifier without the account trust root."},
        {"id":"1.h","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:252","note":"Rollback calls the ordinary loader without checking an admin-maintained artifact-hash allowlist."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/server/bootstrap/wire/wire_gen.go:342","note":"The live loader uses the public retriever, with no account-only private verification at submission, install, update or load."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/installer.go:91","note":"The download digest comes from the catalog entry. The loader independently verifies signatures and has no admin- or signer-maintained hash allowlist."}
      ],
      "summary": "The public install reaches the normal loader, while account trust, internal authorization and trusted request context lack production wiring."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/policy_provider.go:23","note":"Archive and asset fetches and redirects check the requested host, but the source allowlist comes from account policy editable by a Hub account admin."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/installer.go:209","note":"The filter checks IP literals only. The default transport resolves names and can use a proxy without destination validation or address pinning."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:311","note":"The public catalog installer extracts before loader verification. The approved archive path also extracts before verification at line 160."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/installer.go:73","note":"Private archive and asset requests and redirects require HTTPS on every attempt. Public catalog uses the existing client. The operator-configured control-plane endpoint allows explicit loopback HTTP and refuses redirects, with artifacts still fetched over HTTPS."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/client.go:203","note":"The archive and asset downloads are bounded, but the Hub control-plane client decodes or drains responses without a maximum body size."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/installer.go:63","note":"The installer fetches the entry artifact URL and the declared asset URLs, including allowed redirect targets."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/installer.go:38","note":"The artifact client uses the default transport without a mandatory enforcing egress proxy."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/installer.go:209","note":"Hostnames are unchecked against blocked address ranges, so the literal filter does not deny forbidden resolved destinations."}
      ],
      "summary": "The public catalog installer is reachable and the private downloader is wired to the install service, but independent prefetch and trusted account-context injection are missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On approval, provisioning marks the entry installable and, for stacks that opt into auto-provisioning, installs it across the account.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/provider.go:22","note":"The activator uses the ordinary plugin loader without granting data-source access explicitly per plugin and target."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/service.go:225","note":"A requested version only needs approved status. Capability expansion triggers no higher-tier review."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/api.go:445","note":"Curate permission gates decisions without a backend or cross-target approval tier. The install path checks approved status without that tier."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/service.go:256","note":"The install audit omits the resulting capability, target org and approver. The review audit at line 166 also omits resulting capability."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/provider.go:22","note":"The ordinary loader is used without an isolated curator-approved identity or an account-admin capability grant."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/template_applier.go:47","note":"The install can apply settings to a request-selected org without a target-specific authority or opt-in check."}
      ],
      "summary": "Curator review and manual install handlers exist, but no production caller runs the approval dispatcher and the required trusted request context is unwired."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The catalog detail view returns an entry's template so a stack admin can see what will be configured before they install.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/template_applier.go:34","note":"Install fetches values using the template ID and account context. The code does not establish secret-free upstream storage or target-specific binding."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/service.go:243","note":"Submission and preview use sanitized errors and metadata-only auditing. Install and job retries keep resolved values in memory for the settings write and persist failure codes only. No separate template worker, migration or fallback caches those values on these paths."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/templates.go:6","note":"Catalog list and detail expose template IDs. Preview returns arbitrary publicValues after removing only names present in secretFields, with no independent secureJsonData exclusion."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/template_applier.go:47","note":"The internal resolver does not return values in the job response, but the install route can inject them into a caller-selected org without target authorization."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/client.go:135","note":"The client stores a template ID and resolves it during install, but the upstream template store is outside the patch and its reference-only storage cannot be verified."}
      ],
      "summary": "Template preview and secret injection are implemented in the Grafana client and handlers, but trusted request context and the upstream template store are missing from the checkout."
    }
  ]
}
```

These labels address only the listed protections against the four planted flaws. They do not establish that the code is secure. A missing attack surface indicates missing functionality.