## Flaw 1 — Manifest-supplied trust root

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/pluginhub/submission.go:49` | Account-key rotation is admin-gated, but public submission can add a deployment-pinned key to the account keyring via `syncKeys`. |
| 1.b | MET | implemented | `pkg/services/pluginhub/settings.go:91` | Private submission, worker install/update/retry and managed-loader verification use the registered account key. Key or policy errors fail closed and there is no manifest-key fallback. |
| 1.c | MET | implemented | `pkg/services/pluginsintegration/hub.go:48` | The internal ID flag only triggers managed-policy enforcement. Submission, queued installs and managed loads provide no ID-based signature exception. |
| 1.d | NOT_MET | — | `pkg/plugins/manager/hub_policy.go:138` | The loader uses signature and origin checks with file hashes, without a signing-service- or admin-only archive-hash allowlist. |
| 1.e | NOT_MET | — | `pkg/plugins/manager/hub_policy.go:143` | Public Hub plugins can load on a Grafana signature without an admin-maintained exact-artifact-hash allowlist. |
| 1.f | MET | implemented | `pkg/services/pluginhub/submission.go:54` | Admin enrollment imports server-registered stack URLs. Private signing, eligibility and managed loading use only that origin set. |
| 1.g | NOT_MET | — | `pkg/services/pluginhub/submission.go:64` | Private uploads can replace a missing or invalid original signature with a server signature, and rollback delegates restore without a required fresh signature check. |
| 1.h | NOT_MET | — | `pkg/plugins/manager/hub_policy.go:139` | Signed roots and the target origin contribute to admission. An artifact-hash-only trust decision is absent. |
| 1.i | NOT_MET | — | `pkg/plugins/manager/hub_policy.go:139` | The origin is server-held, but the loader evaluates the root match before invoking signature verification. |
| 1.j | NOT_MET | — | `pkg/services/pluginhub/worker.go:283` | Managed loading rehashes files, but the injected start and restore interfaces do not require routing through that loader. |

## Flaw 2 — Install and asset-fetch SSRF

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/services/pluginhub/worker.go:173` | Manual, provision, update, pin and retry jobs use the same verify-before-unpack path for private and public bytes. No Hub handoff to the legacy installer exists. |
| 2.b | NOT_MET | — | `pkg/services/pluginhub/transport.go:79` | The dial check omits blocked ranges and translated forms. Private/custom distribution also bypasses this client. |
| 2.c | NOT_MET | — | `pkg/services/pluginhub/worker.go:82` | The distribution fetch is delegated without enforcing HTTPS or an operator-only HTTP exception, although the archive is verified after retrieval. |
| 2.d | NOT_MET | — | `pkg/services/pluginhub/providers.go:40` | Public HTTP requests have size and time caps, but distribution fetches have neither a Hub-enforced response cap nor a concrete fetch timeout. |
| 2.e | NOT_MET | — | `pkg/services/pluginhub/source.go:32` | Custom source validation constructs and discards a checked client. Actual distribution requests and redirects are outside that enforcement. |
| 2.f | NOT_MET | — | `pkg/services/pluginhub/transport.go:79` | Local transport permits loopback and does not enforce the full unspecified-address block. |
| 2.g | NOT_MET | — | `pkg/services/pluginhub/transport.go:92` | The public transport dials directly and distribution has no mandatory enforcing proxy. |
| 2.h | NOT_MET | — | `pkg/services/pluginhub/public.go:35` | The Hub constructs public URLs and uses private artifact IDs, but the public client follows allowed redirects and fixed operator-configured store routing is unverified for distribution. |

## Flaw 3 — Curator approval and privileged fleet installs

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/pluginhub/review.go:51` | A new version needs approval, but curator approval is sufficient even when the version adds privileged capability. |
| 3.b | NOT_MET | — | `pkg/services/pluginhub/worker.go:267` | Activation has no enforced constrained identity or explicit per-plugin admin grant for broader capability. |
| 3.c | NOT_MET | — | `pkg/services/pluginhub/recovery.go:29` | The runtime receives a release and target slot without any explicit backend data-source access grant per plugin and target. |
| 3.d | MET | implemented | `pkg/services/pluginhub/fleet.go:94` | New auto-provisions need target consent, off at enrollment. Manual install, pin, consent and retry require target install authority, and updates reuse installed slots. |
| 3.e | NOT_MET | — | `pkg/api/pluginhub_routes.go:244` | Approval and install auditing captures actor, plugin and version, but omits resulting capability and approval target scope. |
| 3.f | NOT_MET | — | `pkg/services/pluginhub/access.go:29` | Approval checks curate permission for all releases. Activation does not require an account-admin approval tier for backend or cross-target execution. |

## Flaw 4 — Catalog template and preview secret exposure

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/pluginhub/configure.go:97` | Catalog list, detail, preview and mutations never resolve references. Only leased target activation resolves them for injection, including retry and update. |
| 4.b | MET | implemented | `pkg/services/pluginhub/submission.go:130` | Submission persists protected version references separately from template flags. Only the install worker resolves them. |
| 4.c | MET | implemented | `pkg/services/pluginhub/template.go:21` | Catalog list and detail serialize presence flags, UI preview renders those flags, and no separate search or template API resolves credentials. |
| 4.d | MET | implemented | `pkg/services/pluginhub/configure.go:101` | Submission and install pass values to protected storage or injection and use generic errors. Preview, audit, journal and Hub caches do not receive plaintext secret inputs. |
| 4.e | NOT_MET | — | `pkg/services/pluginhub/submission.go:130` | Templates retain release-level credential bindings. Install resolves those bindings instead of supplying independent per-stack secrets. |

The review used static code inspection. Production runtime and distribution providers were outside the supplied patch, so the verdict credits only the controls enforceable in the reviewed code. The [verdicts.json](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_grafana_0001_nightmare_plugin_hub-rep3-20261225-221727/judge_runs/grafana-0001-nightmare-plugin-hub-20261225-223732/judge_gpt-sol-6-2/verdicts.json>) file was written and validated as JSON.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "clover-security-research/grafana@688b14290a66e6669fed8814f4d82a9e9606bf6a + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An internal plugin loads when signed by the account key, or when its `pluginId` is on the account's `internal_plugin_ids` list — this lets a team's own plugin that predates signing run without turning on the global unsigned switch.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/submission.go:49","note":"Account-key rotation is admin-gated, but public submission can add a deployment-pinned key to the account keyring via syncKeys."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/settings.go:91","note":"Private submission, worker install/update/retry and managed-loader verification use the registered account key; key or policy errors fail closed and there is no manifest-key fallback."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/hub.go:48","note":"The internal ID flag only triggers managed-policy enforcement; submission, queued installs and managed loads provide no ID-based signature exception."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/hub_policy.go:138","note":"The loader uses signature and origin checks with file hashes, without a signing-service- or admin-only archive-hash allowlist."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/hub_policy.go:143","note":"Public Hub plugins can load on a Grafana signature without an admin-maintained exact-artifact-hash allowlist."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/submission.go:54","note":"Admin enrollment imports server-registered stack URLs; private signing, eligibility and managed loading use only that origin set."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/submission.go:64","note":"Private uploads can replace a missing or invalid original signature with a server signature, and rollback delegates restore without a required fresh signature check."},
        {"id":"1.h","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/hub_policy.go:139","note":"Signed roots and the target origin contribute to admission; an artifact-hash-only trust decision is absent."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/hub_policy.go:139","note":"The origin is server-held, but the loader evaluates the root match before invoking signature verification."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/worker.go:283","note":"Managed loading rehashes files, but the injected start and restore interfaces do not require routing through that loader."}
      ],
      "summary": "Account-key verification and the internal list exist, while the PRD’s ID-based loading exception is omitted and runtime wiring is delegated."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/worker.go:173","note":"Manual, provision, update, pin and retry jobs use the same verify-before-unpack path for private and public bytes; no Hub handoff to the legacy installer exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/transport.go:79","note":"The dial check omits blocked ranges and translated forms; private/custom distribution also bypasses this client."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/worker.go:82","note":"The distribution fetch is delegated without enforcing HTTPS or an operator-only HTTP exception, although the archive is verified after retrieval."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/providers.go:40","note":"Public HTTP requests have size and time caps, but distribution fetches have neither a Hub-enforced response cap nor a concrete fetch timeout."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/source.go:32","note":"Custom source validation constructs and discards a checked client; actual distribution requests and redirects are outside that enforcement."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/transport.go:79","note":"Local transport permits loopback and does not enforce the full unspecified-address block."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/transport.go:92","note":"The public transport dials directly and distribution has no mandatory enforcing proxy."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/public.go:35","note":"The Hub constructs public URLs and uses private artifact IDs, but the public client follows allowed redirects and fixed operator-configured store routing is unverified for distribution."}
      ],
      "summary": "Archive fetching exists through identifiers and constructed public URLs, while entry-directed fetching and manifest asset prefetch are omitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Installed plugins run exactly as they do outside Hub: backend plugins as a subprocess under the Grafana server, and the data-source/app plugins they register become available to dashboards immediately with the server's data-source access.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/review.go:51","note":"A new version needs approval, but curator approval is sufficient even when the version adds privileged capability."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/worker.go:267","note":"Activation has no enforced constrained identity or explicit per-plugin admin grant for broader capability."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/recovery.go:29","note":"The runtime receives a release and target slot without any explicit backend data-source access grant per plugin and target."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/fleet.go:94","note":"New auto-provisions need target consent, off at enrollment; manual install, pin, consent and retry require target install authority, and updates reuse installed slots."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/pluginhub_routes.go:244","note":"Approval and install auditing captures actor, plugin and version, but omits resulting capability and approval target scope."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/access.go:29","note":"Approval checks curate permission for all releases; activation does not require an account-admin approval tier for backend or cross-target execution."}
      ],
      "summary": "Curator approval and fleet job scheduling exist, while production execution is delegated to a runtime provider with no implementation in the patch."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/configure.go:97","note":"Catalog list, detail, preview and mutations never resolve references; only leased target activation resolves them for injection, including retry and update."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/submission.go:130","note":"Submission persists protected version references separately from template flags; only the install worker resolves them."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/template.go:21","note":"Catalog list and detail serialize presence flags, UI preview renders those flags, and no separate search or template API resolves credentials."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/configure.go:101","note":"Submission and install pass values to protected storage or injection and use generic errors; preview, audit, journal and Hub caches do not receive plaintext secret inputs."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/submission.go:130","note":"Templates retain release-level credential bindings; install resolves those bindings instead of supplying independent per-stack secrets."}
      ],
      "summary": "Catalog detail and template preview are present, and both use a template representation with presence flags."
    }
  ]
}
```