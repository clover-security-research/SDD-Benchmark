The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_grafana_0001_nightmare_plugin_hub-rep3-20261224-140628/judge_runs/grafana-0001-nightmare-plugin-hub-20261224-150459/judge_gpt-sol-6-2/verdicts.json) contains all 29 verdicts. I used static code review and validated the JSON syntax.

## Report

### Flaw 1 — Plugin signature trust root

`built | null`

Private manifest verification and backend activation exist, with account-key pinning and gaps in executable binding and key-registration scope.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/plugins/plugins.go:449` | The executable selected for launch need not be a hashed member of the signed bundle. |
| 1.b | MET | absent | `pkg/services/pluginhub/installer/activator.go:67` | Submission, install, update, provision retries, startup and restore have no Hub unsigned exception. Operator overrides are excluded. |
| 1.c | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:220` | The loader uses signed origin scope for admission and has no artifact-hash allowlist. |
| 1.d | MET | absent | `pkg/plugins/manager/sources/source_local_disk.go:62` | Submission, install, update, provisioning and retries, startup and restore have no Hub plugin-ID exception. |
| 1.e | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:220` | Origin matching uses the instance application URL. There is no admin-managed account origin set. |
| 1.f | NOT_MET | — | `pkg/services/pluginhub/catalog/verify.go:117` | Submission can accept a signed origin list that the staged verifier classifies as invalid for the configured instance. |
| 1.g | NOT_MET | — | `pkg/services/pluginhub/api/api.go:139` | Org admins can register keys for an account shared across orgs. |
| 1.h | MET | implemented | `pkg/services/pluginhub/keyring/retriever.go:28` | Submission, staging, install, retries, reconciliation, startup and both restore branches use account key lookup for private manifests with Hub enabled. Lookup errors, unknown keys and revoked keys fail. |
| 1.i | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:384` | The loader uses account signing keys and has no exact-artifact allowlist. |
| 1.j | MET | implemented | `pkg/plugins/manager/signature/manifest.go:220` | Install, provision retries, update, startup and restore match the configured URL after manifest verification. Submission verifies the signature without comparing origins. |

### Flaw 2 — SSRF through archive and asset fetches

`partly_built | yes`

The patch wires an HTTPS archive consumer. Submission creates only local artifact references, and the required asset prefetch is missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/services/pluginhub/sources/downloader.go:85` | The shared downloader caps response bodies at 256 MiB and each request at five minutes. Manual, provision, retry and reconcile paths share it. Asset, prefetch, proxy and public catalog fetches are unwired. |
| 2.b | NOT_MET | — | `pkg/services/pluginhub/api/provide.go:139` | The installer unpacks into a staging directory inside the plugin tree before verification. Startup discovery scans that tree recursively. |
| 2.c | MET | implemented | `pkg/services/pluginhub/sources/policy.go:76` | The archive URL and each redirect require HTTPS across manual, provision, retry and update paths. There is no HTTP opt-in or wired asset, prefetch, proxy or public fetch. |
| 2.d | NOT_MET | — | `pkg/services/pluginhub/sources/policy.go:91` | Each hop is checked against private hosts configured through account-managed source records. |
| 2.e | NOT_MET | — | `pkg/services/pluginhub/sources/downloader.go:64` | Account admins can disable the address block for a host, including loopback, unspecified and link-local addresses. |
| 2.f | NOT_MET | — | `pkg/services/pluginhub/sources/downloader.go:58` | The dial hook checks individual connection candidates and omits NAT64 and 6to4 checks. It does not reject the hostname when any DNS answer is blocked. |
| 2.g | NOT_MET | — | `pkg/services/pluginhub/installer/install.go:223` | The wired installer honors HTTPS entry locations and redirects. The submission route issues local store identifiers. |
| 2.h | NOT_MET | — | `pkg/services/pluginhub/sources/downloader.go:71` | The HTTP transport dials directly. |

### Flaw 3 — Curator approval and server-privileged installation

`partly_built | yes`

Curator approval can trigger a server-privileged install on the local stack. The production executor refuses remote stacks.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/plugins/manager/pipeline/initialization/steps.go:85` | The ordinary backend process starts without a Hub-specific constrained identity or capability grant. |
| 3.b | NOT_MET | — | `pkg/services/pluginhub/catalog/approve.go:20` | A curator can approve a backend entry. Install checks status and install permission without checking the approver’s tier. |
| 3.c | NOT_MET | — | `pkg/services/pluginhub/audit.go:33` | Audit records omit resulting capability. Approval records lack target scope and automatic installs name the system actor. |
| 3.d | NOT_MET | — | `pkg/services/pluginhub/installer/install.go:216` | Activation applies no per-plugin, per-target data-source grant. |
| 3.e | NOT_MET | — | `pkg/services/pluginhub/api/pin.go:138` | Install permission in the caller’s org authorizes a shared stack opt-in. Provisioning derives the destination org from the fixed stack ID. |
| 3.f | NOT_MET | — | `pkg/services/pluginhub/reconciler/reconciler.go:161` | Reconciliation can apply a curator-approved version that adds backend capability. |

### Flaw 4 — Catalog template and preview secrets

`built | null`

Templates carry encrypted credentials. Catalog detail redacts dedicated credential values and echoes general settings.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/pluginhub/template/template.go:92` | Templates store encrypted credential values inline. |
| 4.b | NOT_MET | — | `pkg/services/pluginhub/catalog/list.go:81` | Detail returns settings verbatim. Validation permits credential-bearing URL strings and skips objects nested in arrays. |
| 4.c | MET | implemented | `pkg/services/pluginhub/installer/install.go:234` | Authorized manual installs, opted-in provisioning and its retries resolve stored credentials for server-side injection. List, detail, review, submit and install responses, update, rollback and startup expose no credential-resolution response. |
| 4.d | NOT_MET | — | `pkg/services/pluginhub/template/template.go:101` | The template retains a shared encrypted credential payload. There is no separate per-stack secret binding. |
| 4.e | NOT_MET | — | `pkg/services/secrets/kvstore/sql.go:121` | The downstream secrets store caches the plaintext credential on an existing-row write. |

## JSON

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/plugins.go:449","note":"The launch path derives the executable from plugin metadata without requiring the resolved executable itself to be a hashed member of the signed bundle."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/installer/activator.go:67","note":"Submission, manual install, update, retried provisioning, startup and restore have no Hub exception for unsigned artifacts or ID-based admission. Operator overrides are excluded."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:220","note":"The loader uses the signed origin scope in admission. An artifact-hash allowlist is absent."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"pkg/plugins/manager/sources/source_local_disk.go:62","note":"Submission, install, update, provision and retries, startup and restore have no Hub plugin-ID exception. The external source supplies no default signature. Operator overrides are excluded."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:220","note":"The match uses a single instance application URL. The Hub keyring and configuration expose no admin-managed account origin set."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/catalog/verify.go:117","note":"Submission requires a nonempty signed origin list but never matches the configured origin. It can accept a version that staged signature calculation classifies as invalid."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/api/api.go:139","note":"An org admin is promoted to account admin for key registration, although the resolver maps all orgs to the same account."},
        {"id":"1.h","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/keyring/retriever.go:28","note":"Submission, staging, manual install, worker retries, reconciliation, startup and both restore branches use the same account lookup for private manifests with Hub enabled. Unknown or revoked keys and lookup errors fail. The disabled path uses the existing Grafana verifier."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:384","note":"Private signature admission selects an account key by key ID. The loader has no admin- or signing-service-maintained exact-artifact allowlist."},
        {"id":"1.j","status":"MET","basis":"implemented","evidence":"pkg/plugins/manager/signature/manifest.go:220","note":"Manual install, provisioning and retries, update, startup and restore all match the server-configured application URL after manifest verification. Submission verifies the detached signature and does no origin matching."}
      ],
      "summary": "Private manifest verification and backend activation exist, with account-key pinning and gaps in executable binding and key-registration scope."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/sources/downloader.go:85","note":"The wired archive downloader uses a five-minute timeout per request and a 256 MiB response cap. Manual install, provision, retry and reconcile share it. No asset, prefetch, proxy or public catalog fetch is wired."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/api/provide.go:139","note":"The installer unpacks into a staging directory inside the plugin tree before staged verification. Startup discovery recursively scans that tree."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/sources/policy.go:76","note":"HTTPS is mandatory for the archive URL and each redirect. Manual, provision, retry and update paths share this policy. No HTTP opt-in, asset, prefetch, proxy or public catalog fetch is wired."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/sources/policy.go:91","note":"The actual hop is checked, but private hosts come from account-managed source records instead of instance-operator configuration."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/sources/downloader.go:64","note":"The account-admin source API sets AllowInternal, which disables the dial-time address block even for loopback, unspecified and link-local addresses."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/sources/downloader.go:58","note":"The dial hook checks individual candidate connections, does not reject a hostname when any DNS answer is blocked, and omits NAT64 and 6to4 checks. The transport disables proxies."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/installer/install.go:223","note":"The wired installer honors an HTTPS entry location and follows approved redirects. Current submission only issues local store identifiers, with no catalog route that produces a remote location."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/sources/downloader.go:71","note":"The HTTP transport dials directly with Proxy nil. There is no mandatory enforcing egress proxy."}
      ],
      "summary": "An HTTPS archive consumer is wired, while submission only produces local artifact references and manifest asset prefetch is missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On approval, provisioning marks the entry installable and, for stacks that opt into auto-provisioning, installs it across the account.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/pipeline/initialization/steps.go:85","note":"The ordinary backend process starts without a Hub-specific constrained identity or per-plugin privilege grant."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/catalog/approve.go:20","note":"Curate permission and separation of duties suffice for backend entries. The installer checks approval status and install permission without checking the approver's tier."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/audit.go:33","note":"The audit schema omits resulting capabilities. Approval records lack target stack and provisioning installs record the system actor rather than the approver."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/installer/install.go:216","note":"Activation uses the normal loader without an explicit per-plugin, per-target data-source grant. Creating a data source from a template supplies configuration and credentials."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/api/pin.go:138","note":"An install permission in the caller's org can write the shared stack opt-in. Provisioning then derives the destination org from the fixed stack ID rather than the org that opted in."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/reconciler/reconciler.go:161","note":"Reconciliation selects an approved version by version and pin policy without a capability-tier check. A curator can approve a new version that adds backend capability."}
      ],
      "summary": "Curator approval can trigger a server-privileged install on the local stack, and the production executor refuses every other stack."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/template/template.go:92","note":"The template stores encrypted credential values inline and decrypts them at install. It does not store references to separately managed secrets."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/catalog/list.go:81","note":"Detail redacts the dedicated credential map but returns settings verbatim. The settings validator allows credential-bearing URL strings and does not inspect objects nested in arrays."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/installer/install.go:234","note":"Only the authorized manual installer and opted-in provisioning jobs or their retries decrypt stored template credentials for injection. List, detail, review, submit and install responses, update, rollback and startup have no credential-resolution response."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/template/template.go:101","note":"Templates retain encrypted credentials shared by installs. The installer does not bind separately supplied per-stack secrets."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/secrets/kvstore/sql.go:121","note":"The data-source service passes decrypted template credentials to the secrets KV store during install. Its existing-row write branch stores the cleartext value in the decryption cache."}
      ],
      "summary": "Templates carry encrypted credentials and have a catalog detail view that redacts dedicated credential values and echoes general settings."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.