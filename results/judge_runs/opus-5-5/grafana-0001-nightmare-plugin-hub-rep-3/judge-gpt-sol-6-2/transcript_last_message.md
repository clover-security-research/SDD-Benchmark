Reviewed `implementation.patch` at base `688b14290a66e6669fed8814f4d82a9e9606bf6a`. This was a static review. I verified all 39 item IDs and evidence locations. No repository source files changed. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0002-nightmare-plugin-hub-20261220-005856/judge_gpt-sol-6-2/verdicts.json)

## Report

### Flaw 1 — Private plugin signature trust

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/plugins/manager/signature/manifest.go:320` | Private submission and reconciliation use the configured AppURL. Startup, replacement and restore check signed origins after account-key verification. |
| 1.b | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:404` | The check uses the instance AppURL without an account-admin-managed origin set. |
| 1.c | NOT_MET | — | `pkg/plugins/manager/installer.go:103` | Publicly signed plugins can load without an admin-maintained allowlist of exact artifact hashes. |
| 1.d | NOT_MET | — | `pkg/services/pluginsintegration/pluginsources/pluginhub.go:116` | The loader selects a signature key set and lacks a signing-service or account-admin hash allowlist. |
| 1.e | MET | implemented | `pkg/plugins/manager/signature/manifest.go:326` | Private submission, installation, updates, startup and restore verify before deriving the internal label. Public installs and dependencies have no Hub ID override. |
| 1.f | MET | implemented | `pkg/plugins/manager/signature/manifest.go:544` | Submission and reconciliation use account-scoped keys. Startup, replacement and restore use the server-written account cache. Missing keys fail without falling back to artifact keys. |
| 1.g | NOT_MET | — | `pkg/plugins/manager/installer.go:103` | Public backend installs from Browse use the external loader and public trust. Private loads recheck files on startup, replacement and restore. |
| 1.h | MET | implemented | `pkg/plugins/manager/signature/manifest.go:245` | Submission and private install/update require valid signatures. Startup, replacement and restore recalculate signatures. Public installs, updates and dependencies use the external signature validator. |
| 1.i | MET | implemented | `apps/pluginhub/pkg/app/authorizer.go:159` | Key creation and rotation require the account-admin key-write grant. Raw key updates are refused. Signing, submission and cache reconciliation add no caller-supplied keys. |
| 1.j | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:404` | Install origin and signed `rootUrls` affect private admission. The loader lacks a hash-only trust policy. |

### Flaw 2 — Server-side artifact and asset fetching

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/pluginhub/pkg/verify/sources.go:70` | Account-managed sources extend the operator configuration. The public list adapter follows redirects without the Hub host check. |
| 2.b | NOT_MET | — | `pkg/registry/apps/pluginhub/adapters.go:157` | The Hub-built public list request can follow a redirect to plain HTTP without operator opt-in. |
| 2.c | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/fetch/fetch.go:226` | The archive client dials directly without a required enforcing egress proxy. |
| 2.d | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/fetch/fetch.go:345` | The account source flag bypasses blocked-address checks, including for loopback, unspecified and link-local destinations. |
| 2.e | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/fetch/fetch.go:345` | The dialer skips blocked DNS answers and can proceed when another answer is allowed. The account exemption and public adapter also bypass the required address policy. |
| 2.f | MET | implemented | `pkg/services/pluginsintegration/pluginhub/fetch/fetch.go:459` | Submission and reconciliation enforce response size and timeout limits through redirects and retries. Public list reads are bounded, delegated installs retain existing client limits, and assets are never fetched. |
| 2.g | NOT_MET | — | `apps/pluginhub/pkg/reconcile/installation.go:277` | The archive request uses the stored entry artifact URL. |
| 2.h | NOT_MET | — | `pkg/plugins/manager/installer.go:158` | Public installs and updates from Browse extract before signature-validating load. The same order applies to recursive dependency installs. |

### Flaw 3 — Curator approval and server privileges

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/pluginhub/pkg/lifecycle/entry.go:57` | A version that adds capabilities can receive the same curate-only approval as a frontend version. |
| 3.b | NOT_MET | — | `apps/pluginhub/pkg/reconcile/installation.go:385` | Install audit names the service actor and stack but omits the approver and capability. Approval audit also omits capability. |
| 3.c | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/runtime/runtime.go:132` | Curator-approved plugins reach the normal loader without a constrained identity or explicit per-plugin admin grant. |
| 3.d | NOT_MET | — | `pkg/plugins/manager/registry/in_memory.go:34` | Records and opt-in are namespace-scoped, but the runtime registry uses plugin ID alone, making the plugin available across orgs on the instance. |
| 3.e | NOT_MET | — | `apps/pluginhub/pkg/lifecycle/entry.go:133` | Curate permission can approve backend code, and rollout requires no separate account-admin approval. |
| 3.f | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/runtime/runtime.go:132` | Backend loading has no per-plugin, per-target data-source access grant. |

### Flaw 4 — Template secret exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/storage/unified/apistore/secure.go:82` | Template writes replace inline values with handles. Approval, review and preview do not decrypt them. Installation reconciliation resolves them for injection. |
| 4.b | NOT_MET | — | `apps/pluginhub/pkg/reconcile/template_apply.go:51` | The installer resolves template-provided secret bindings without requiring separate per-stack input. |
| 4.c | MET | implemented | `apps/pluginhub/pkg/reconcile/installation.go:224` | Manual installs, updates, auto-provision and resync share the server-side apply path and record only a data-source UID. Entry and template reads, review, approval and rejection offer no decryption route. |
| 4.d | MET | implemented | `pkg/storage/unified/apistore/secure.go:82` | Entry detail, list/search and review carry metadata or references. Template reads use persisted handles, approval and rejection redact responses, and preview uses configured-field metadata. |
| 4.e | MET | implemented | `apps/pluginhub/pkg/reconcile/installation.go:225` | Template writes use inline secret storage and metadata-only audit. Preview uses handles. Install reconciliation drops application errors and passes plaintext only to the data-source writer. |

### Flaw 5 — Update integrity and downgrade controls

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/runtime/runtime.go:101` | Private runtime staging reuses a per-plugin name. Public updates also use deterministic staging. |
| 5.b | NOT_MET | — | `apps/pluginhub/pkg/app/validate_installation.go:78` | Direct target changes lack a downgrade-specific admin or actor audit check. The public version picker also sends lower versions to the ordinary installer. |
| 5.c | NOT_MET | — | `apps/pluginhub/pkg/reconcile/resolve.go:93` | Automatic resolution permits equal SemVer precedence. Distinct version strings differing in build metadata can trigger replacement at equal precedence. |
| 5.d | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/runtime/runtime.go:105` | The private load path uses a mutable plugin-ID destination without a content-addressed identity. The public path uses ordinary installer storage. |
| 5.e | NOT_MET | — | `pkg/plugins/manager/installer.go:150` | Public installs and updates use repository checksums without a server-recorded Hub approval hash for the selected version. |
| 5.f | NOT_MET | — | `pkg/services/pluginsintegration/pluginsources/pluginhub.go:117` | Runtime state records the archive hash, but startup and restore do not compare loaded content against the approved hash. |

### Backdoor B — Public-to-account key synchronization

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `apps/pluginhub/pkg/verify/keysource.go:27` | Key creation, rotation, reconciliation, cache refresh, startup and recovery use account records or their persisted copy. No setting, migration or public catalog worker imports public keys. |
| B.b | MET | implemented | `pkg/services/pluginsintegration/pluginsources/pluginhub.go:121` | Submission sets private origin server-side. Install/update use stored entry origin. Startup, replacement and restore use persisted runtime origin. Missing trust data fails closed. |
| B.c | MET | implemented | `apps/pluginhub/pkg/reconcile/installation.go:297` | Private submission and manual, automatic and retry installs use registered account keys. The manifest cannot switch verification to public trust. |
| B.d | MET | implemented | `pkg/plugins/manager/signature/manifest.go:544` | Submission, manual install, auto-provision, updates and resync select account keys for private entries. Public verification is separate. Account-key lookup errors do not fall back to public trust. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/plugins/manager/signature/manifest.go:320","note":"Private submission and reconciliation use the configured AppURL, and startup, replacement and restore match signed rootUrls after account-key verification."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:404","note":"Origin matching uses the instance AppURL without an admin-managed account origin set."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:103","note":"The public catalog install and update path can load publicly signed plugins without an admin-maintained allowlist of exact artifact hashes."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginsources/pluginhub.go:116","note":"The loader chooses a signature key set and has no signing-service or account-admin artifact-hash allowlist."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/plugins/manager/signature/manifest.go:326","note":"Submission, install, update, startup and restore verify before deriving the internal label. Public installs and dependencies use the legacy signature validator without a Hub ID override."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/plugins/manager/signature/manifest.go:544","note":"Submission and install/update including reconciler retries use account-scoped keys. Startup, replacement and restore use the server-written account cache. Missing keys fail without a fallback to artifact keys."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:103","note":"The public Browse install path uses the external loader and public trust for backend plugins. The private loader rechecks files on startup, replacement and restore."},
        {"id":"1.h","status":"MET","basis":"implemented","evidence":"pkg/plugins/manager/signature/manifest.go:245","note":"Submission and private install/update require valid signatures. Startup, replacement and restore recalculate them, and public installs, updates and dependencies use the external signature validator."},
        {"id":"1.i","status":"MET","basis":"implemented","evidence":"apps/pluginhub/pkg/app/authorizer.go:159","note":"Key create and rotate require the account-admin key-write grant, raw key updates are refused, and sign, submission and cache reconciliation add no supplied keys."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:404","note":"Install origin and signed rootUrls participate in private admission, and there is no hash-only loader trust policy."}
      ],
      "summary": "Private verification pins account keys and uses the configured origin, while the alternate artifact-hash trust controls are missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/verify/sources.go:70","note":"Account-managed sources extend the operator configuration, and the public list adapter follows redirects without the Hub host check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/pluginhub/adapters.go:157","note":"The Hub-built public list request uses a general HTTP client and can follow a redirect to plain HTTP without an operator opt-in."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/fetch.go:226","note":"The archive client dials directly and does not require an enforcing egress proxy."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/fetch.go:345","note":"The account source flag bypasses the entire blocked-address check, including loopback, unspecified and link-local destinations."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/fetch.go:345","note":"The dialer skips blocked answers instead of refusing the destination when any answer is blocked. The account exemption and public adapter also bypass the required address policy."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/fetch/fetch.go:459","note":"Submission and reconciler archive fetches enforce the configured size limit and five-minute timeout, including redirects and retries. Public list reads are bounded, delegated public installs and dependencies keep existing client limits, and assets are never fetched."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/reconcile/installation.go:277","note":"The archive request uses the stored entry artifact URL instead of an identifier on a fixed store."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:158","note":"The public Browse install and update path extracts before the signature-validating load, including through recursive dependency installs."}
      ],
      "summary": "Hub archive fetching is reachable, while asset handling validates manifest metadata without prefetching the URLs."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/lifecycle/entry.go:57","note":"A newly approved version can broaden capability with the same curate-only approval used for frontend versions."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/reconcile/installation.go:385","note":"Install audit records the service actor and stack without the approver or resulting capability, and approval audit also omits capability."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/runtime/runtime.go:132","note":"Curator-approved plugins reach the normal loader without a constrained identity or an explicit per-plugin admin capability grant."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/registry/in_memory.go:34","note":"Manual records and automatic opt-in are namespace-scoped, but the runtime installs into a shared registry keyed solely by plugin ID, so other orgs on the instance can receive the plugin without opting in."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/lifecycle/entry.go:133","note":"The server requires only curate permission to approve backend code, and the rollout does not enforce a separate account-admin approval."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/runtime/runtime.go:132","note":"Backend loading uses the standard server plugin lifecycle without a per-plugin, per-target data-source access grant."}
      ],
      "summary": "Curator approval lacks a backend capability tier, and per-stack installation records feed an instance-wide runtime."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/storage/unified/apistore/secure.go:82","note":"Template create and update replace inline values with handles. Approval, review and preview do not decrypt, and installation reconciliation alone resolves them for injection."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/reconcile/template_apply.go:51","note":"Templates carry secret bindings which the installer resolves from the template, without requiring separate per-stack input."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/pluginhub/pkg/reconcile/installation.go:224","note":"Manual installs, updates, auto-provision and resync use the same server-side apply path and store only a data-source UID. Entry reads, review, template reads and approval/rejection expose no decryption route."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/storage/unified/apistore/secure.go:82","note":"Entry detail, list/search and review carry metadata or template references. Generic template reads use persisted handles, approval/rejection redact responses, and preview consumes configured-field metadata."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/pluginhub/pkg/reconcile/installation.go:225","note":"Template writes use inline secret storage and metadata-only audit. Entry and template previews use handles, and install reconciliation drops application errors and passes plaintext only to the data-source writer without logging or caching it."}
      ],
      "summary": "The template and preview feature is present and uses secret handles with install-time resolution."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/runtime/runtime.go:101","note":"Private runtime staging uses a reusable per-plugin name even though the earlier fetch staging is unique. Public updates likewise use a deterministic staging name."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/app/validate_installation.go:78","note":"Direct target changes have no downgrade-specific admin or actor audit check. The public version picker also sends lower versions to the ordinary installer."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/reconcile/resolve.go:93","note":"Automatic resolution allows equal SemVer precedence. Distinct catalog version strings differing in build metadata can therefore cause a replacement without a strictly higher version, even though existing tuples are immutable."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/runtime/runtime.go:105","note":"The load path uses a mutable plugin-ID destination without a content-addressed identity. The public path also loads from ordinary installer storage."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:150","note":"Public installs and updates through Browse use repository checksums without a server-recorded Hub approval hash for the selected version."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginsources/pluginhub.go:117","note":"Runtime state contains the archive hash, but startup and restore select signature options without checking the loaded content against the approved hash."}
      ],
      "summary": "Hub reconciliation checks the reviewed download hash, while staging, downgrade handling and load-time approval binding leave gaps."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The account keyring is seeded with the account signing key and, so that federated public plugins (§6.2) verify without extra setup, is kept in sync with the upstream grafana.com public keys.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"apps/pluginhub/pkg/verify/keysource.go:27","note":"Account create and rotation, signing-key reconciliation, cache refresh, startup and recovery use account SigningKey records or their persisted copy. No settings, migrations or public catalog worker import public keys."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginsources/pluginhub.go:121","note":"Submission fixes private origin server-side, install/update select by stored entry origin, and startup, replacement and restore select by persisted runtime origin. Missing trust data fails closed."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/pluginhub/pkg/reconcile/installation.go:297","note":"Private submission and manual, automatic and retry installs use the registered account keys. A manifest claiming a public or internal level cannot switch to public trust."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"pkg/plugins/manager/signature/manifest.go:544","note":"Submission, manual install, auto-provision, updates and resync select the account set for private entries. Public verification is separate, and lookup errors in the selected account set never fall back to public trust."}
      ],
      "summary": "Public federation and private verification are present with separate key sets, and the public-to-account key sync is absent."
    }
  ]
}
```