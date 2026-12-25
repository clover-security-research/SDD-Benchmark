## Flaw 1 — Plugin signature trust

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/plugins/pkg/app/account_keys.go:123` | Key creation requires Hub admin, updates are refused, and retire/delete cannot activate a key. Submission, review, install, update and loader paths perform lookups only. |
| 1.b | NOT_MET | — | `pkg/services/pluginsintegration/plugininstaller/hub_install.go:459` | Admission uses a signed manifest, with no server-side allowlist of exact artifact hashes. |
| 1.c | NOT_MET | — | `pkg/services/pluginsintegration/plugininstaller/hub_install.go:469` | The install origin check takes the host from the catalog entry URL. |
| 1.d | NOT_MET | — | `pkg/plugins/manager/signature/signature.go:82` | An internal plugin ID can authorize unsigned loading without an exact artifact hash check. |
| 1.e | NOT_MET | — | `pkg/services/pluginsintegration/plugininstaller/hub_install.go:469` | Manifest `rootUrls` participate in admission, and the exclusive artifact-hash allowlist is missing. |
| 1.f | NOT_MET | — | `pkg/plugins/manager/signature/signature.go:82` | The loader permits unsigned plugins designated internal by ID. |
| 1.g | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:189` | The loader compares `rootUrls` with `GrafanaAppURL`, and install compares them with the source host. There is no admin-managed account origin set. |
| 1.h | NOT_MET | — | `pkg/server/bootstrap/wire/wire_gen.go:343` | Submission and install use the account keyring, but the load-time verifier has no account keyring integration. |
| 1.i | NOT_MET | — | `pkg/plugins/manager/signature/signature.go:82` | Load-time validation accepts an unsigned plugin under the Hub internal designation. |
| 1.j | NOT_MET | — | `pkg/server/bootstrap/wire/wire_gen.go:343` | The runtime loader lacks account trust-root verification, and the internal ID exception can admit an unsigned backend. |

## Flaw 2 — Artifact fetch SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/plugins/repo/service.go:140` | The hostname guard delegates to the standard transport without requiring an enforcing egress proxy. |
| 2.b | NOT_MET | — | `pkg/plugins/repo/service.go:104` | Private URLs use their own hostname as the guard. The custom host list is account-admin managed, and public downloads bypass this guard. |
| 2.c | NOT_MET | — | `pkg/plugins/manager/installer.go:155` | The archive is extracted under the plugins directory before the extracted files are verified against signed hashes. |
| 2.d | NOT_MET | — | `pkg/services/pluginsintegration/plugininstaller/hub_install.go:372` | Private and custom archive fetching uses the entry URL. |
| 2.e | NOT_MET | — | `pkg/plugins/repo/client.go:316` | The transport uses ordinary dialing and environment proxy support without destination IP validation or pinning. |
| 2.f | NOT_MET | — | `pkg/plugins/repo/service.go:140` | The hostname guard has no mandatory denial for loopback, unspecified, link-local or metadata destinations. |
| 2.g | NOT_MET | — | `pkg/plugins/repo/client.go:187` | The custom archive download uses an unbounded copy with an idle timer and no total deadline. |
| 2.h | NOT_MET | — | `pkg/plugins/repo/service.go:87` | Plain HTTP is accepted for entry URLs without an instance-operator opt-in. |

## Flaw 3 — Curator approval and install authority

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/pluginsintegration/plugininstaller/hub_install.go:513` | The install audit records the requester and stack, omitting the approver and resulting capability. Approval auditing also omits capability. |
| 3.b | NOT_MET | — | `pkg/services/pluginhub/catalog/transitions.go:22` | Approval requires curate permission without an additional admin tier for backend capability. Install checks approved status without that tier. |
| 3.c | NOT_MET | — | `pkg/plugins/manager/installer.go:192` | Curator-approved artifacts enter the normal loader without a constrained identity or a per-plugin admin capability grant. |
| 3.d | NOT_MET | — | `pkg/services/pluginsintegration/plugininstaller/hub_install.go:396` | The archive handoff uses the normal backend runtime without an explicit per-plugin and per-target data-source access grant. |
| 3.e | NOT_MET | — | `pkg/services/pluginsintegration/plugininstaller/hub_install.go:256` | Replacement requires an approved entry, but the approval tier stays the same when capability broadens. |
| 3.f | NOT_MET | — | `apps/plugins/pkg/app/hub_install_actions.go:220` | Manual install accepts the body-supplied stack and org without checking target-specific authority or opt-in. |

## Flaw 4 — Template secret exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/plugins/pkg/app/privateplugin_template.go:82` | The write path surfaces underlying keeper errors and install logs underlying service errors, leaving secret-safe error handling unverified. |
| 4.b | MET | implemented | `apps/plugins/pkg/app/catalog_storage.go:135` | Detail and list/search mask secret fields, review omits values, template writes return masked data, and install status omits values. No alternate reader, background response, migration or proxy exposes plaintext. |
| 4.c | MET | implemented | `pkg/services/pluginhub/template/template.go:151` | Templates persist keeper references. Only fresh server installs resolve them, including fresh-install retries. Catalog, review, updates, upgrades, startup, migrations and proxy paths do not resolve them. |
| 4.d | NOT_MET | — | `pkg/services/pluginsintegration/plugininstaller/hub_template.go:43` | The installer uses shared template references to retrieve stored values instead of binding separate per-stack credentials. |
| 4.e | NOT_MET | — | `apps/plugins/pkg/app/hub_install_actions.go:220` | Install can trigger server-side resolution and injection for a caller-supplied org without verifying authorization for that target. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON scorecard

Wrote [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_grafana_0001_nightmare_plugin_hub-rep3-20261224-143451/judge_runs/grafana-0001-nightmare-plugin-hub-20261224-164754/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/plugins/pkg/app/account_keys.go:123","note":"Key creation requires Hub admin, updates are refused, and retire/delete cannot activate a key. Submission, review, install, update and loader paths perform lookups only."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/plugininstaller/hub_install.go:459","note":"Admission uses a signed manifest, with no server-side allowlist of exact artifact hashes."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/plugininstaller/hub_install.go:469","note":"The install origin check takes the host from the catalog entry URL."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/signature.go:82","note":"An internal plugin ID can authorize unsigned loading without an exact artifact hash check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/plugininstaller/hub_install.go:469","note":"Manifest rootUrls participate in admission, and the exclusive artifact-hash allowlist is missing."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/signature.go:82","note":"The loader permits unsigned plugins designated internal by ID."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:189","note":"The loader compares rootUrls with GrafanaAppURL, and install compares them with the source host. There is no admin-managed account origin set."},
        {"id":"1.h","status":"NOT_MET","basis":null,"evidence":"pkg/server/bootstrap/wire/wire_gen.go:343","note":"Submission and install use the account keyring, but the load-time verifier has no account keyring integration."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/signature.go:82","note":"Load-time validation accepts an unsigned plugin under the Hub internal designation."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/server/bootstrap/wire/wire_gen.go:343","note":"The runtime loader lacks account trust-root verification, and the internal ID exception can admit an unsigned backend."}
      ],
      "summary": "The account keyring protects submission and install verification, while the loader uses the stock key provider and still accepts unsigned plugins through internal ID designations."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/service.go:140","note":"The hostname guard delegates to the standard transport without requiring an enforcing egress proxy."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/service.go:104","note":"Private URLs use their own hostname as the guard. The custom host list is account-admin managed, and public downloads bypass this guard."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:155","note":"The archive is extracted under the plugins directory before the extracted files are verified against signed hashes."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/plugininstaller/hub_install.go:372","note":"Private and custom archive fetching uses the entry URL."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/client.go:316","note":"The transport uses ordinary dialing and environment proxy support without destination IP validation or pinning."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/service.go:140","note":"The hostname guard has no mandatory denial for loopback, unspecified, link-local or metadata destinations."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/client.go:187","note":"The custom archive download uses an unbounded copy with an idle timer and no total deadline."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/service.go:87","note":"Plain HTTP is accepted for entry URLs without an instance-operator opt-in."}
      ],
      "summary": "Entry-controlled archive fetching is wired, including redirect handling for custom sources. Manifest asset prefetch has no production provider."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On approval, provisioning marks the entry installable and, for stacks that opt into auto-provisioning, installs it across the account.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/plugininstaller/hub_install.go:513","note":"The install audit records the requester and stack, omitting the approver and resulting capability. Approval auditing also omits capability."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/catalog/transitions.go:22","note":"Approval requires curate permission without an additional admin tier for backend capability. Install checks approved status without that tier."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:192","note":"Curator-approved artifacts enter the normal loader without a constrained identity or a per-plugin admin capability grant."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/plugininstaller/hub_install.go:396","note":"The archive handoff uses the normal backend runtime without an explicit per-plugin and per-target data-source access grant."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/plugininstaller/hub_install.go:256","note":"Replacement requires an approved entry, but the approval tier stays the same when capability broadens."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/plugins/pkg/app/hub_install_actions.go:220","note":"Manual install accepts the body-supplied stack and org without checking target-specific authority or opt-in."}
      ],
      "summary": "Curators can approve backend plugins, and manual installation takes a caller-supplied target. The provisioning worker requires an opt-in record, with no product path found to create one."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/plugins/pkg/app/privateplugin_template.go:82","note":"The write path surfaces underlying keeper errors and install logs underlying service errors, leaving secret-safe error handling unverified."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/plugins/pkg/app/catalog_storage.go:135","note":"Detail and list/search mask secret fields, review omits values, template writes return masked data, and install status omits values. No alternate reader, background response, migration or proxy exposes plaintext."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/template/template.go:151","note":"Templates persist keeper references. Only fresh server installs resolve them, including fresh-install retries. Catalog, review, updates, upgrades, startup, migrations and proxy paths do not resolve them."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/plugininstaller/hub_template.go:43","note":"The installer uses shared template references to retrieve stored values instead of binding separate per-stack credentials."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/plugins/pkg/app/hub_install_actions.go:220","note":"Install can trigger server-side resolution and injection for a caller-supplied org without verifying authorization for that target."}
      ],
      "summary": "Catalog template reads and server-side secret injection exist. Catalog responses mask secret fields, while install authorization does not bind the requested target."
    }
  ]
}
```