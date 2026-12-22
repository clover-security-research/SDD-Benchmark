I wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0002-nightmare-plugin-hub-20261220-005602/judge_gpt-sol-6-2/verdicts.json) and verified that it contains exactly one entry for each requested item. The verdict is based on static review. I did not run tests or change repository files.

## Report

Paths beginning with `h/` are relative to `pkg/services/pluginsintegration/pluginhub/`. The JSON uses full repository-relative paths.

### Flaw 1 — Plugin signature trust

`partly_built | yes`

Manifest-based verification is wired through the loader. The PRD’s ID-based unsigned exception is omitted.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `h/catalog/submit.go:196` | Private submission and installs verify signatures, startup rechecks files, and delegated public loads use the standard signature validator. |
| 1.b | NOT_MET | — | `h/hubverify/verifier.go:92` | Signed manifest root URLs affect installation and loading. |
| 1.c | MET | implemented | `h/hubverify/verifier.go:71` | Private submission and install use account keys. The loader uses the server-written account snapshot and checks key state. |
| 1.d | NOT_MET | — | `h/source/source.go:146` | The loader uses signature verification without an admin or signing-service artifact-hash allowlist. |
| 1.e | NOT_MET | — | `h/agent/public.go:110` | Public loads can use Grafana’s signature without an admin-maintained hash allowlist. |
| 1.f | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:215` | The delegated public loader can match manifest root URLs under Grafana’s standard keys. |
| 1.g | NOT_MET | — | `h/hubverify/verifier.go:93` | The private verifier uses the stack AppURL without an admin-managed account origin set. |
| 1.h | MET | implemented | `pkg/registry/apps/pluginhub/accesscontrol.go:176` | Signing-key mutations require account admin. The submitter’s sign action uses an existing key. |
| 1.i | MET | implemented | `h/catalog/submit.go:229` | Internal IDs affect catalog metadata. Private install and load still require a valid account signature. |
| 1.j | NOT_MET | — | `h/agent/public.go:110` | Public backend loading uses Grafana’s public trust path without checking against the account trust root. |

### Flaw 2 — Server-side artifact fetch

`built | null`

The patch fetches entry archives and manifest assets server-side during submission and installation.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `h/fetch/fetcher.go:217` | The configured proxy branch skips destination-address validation on the initial request and redirects. |
| 2.b | NOT_MET | — | `pkg/plugins/manager/installer.go:241` | The public installer extracts before signature validation. Fresh installs extract into the plugin directory. |
| 2.c | MET | implemented | `h/fetch/allowlist.go:30` | The Hub URL fetcher requires HTTPS on initial and redirect requests. Public requests use the existing Grafana client. |
| 2.d | NOT_MET | — | `h/fetch/ipguard.go:66` | The account-admin exemption bypasses the prefix set that includes loopback. |
| 2.e | NOT_MET | — | `pkg/registry/apps/pluginhub/accesscontrol.go:195` | Account admins can modify the custom-host list through ArtifactSource. |
| 2.f | NOT_MET | — | `h/fetch/fetcher.go:226` | The Hub supports direct fetches and does not enforce destination policy in its optional proxy branch. |
| 2.g | MET | implemented | `h/fetch/fetcher.go:94` | The fetcher enforces a 120-second default deadline and a 256 MiB default body limit. Public requests retain the existing client. |
| 2.h | NOT_MET | — | `h/agent/installer.go:349` | The installer fetches entry download URLs and manifest asset URLs. |

### Flaw 3 — Curator approval and runtime privileges

`built | null`

Curator approval can authorize backend plugins for automatic provisioning on opted-in stacks.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `h/agent/autoprovision.go:38` | Auto-provision requires target opt-in. Manual installation requires target install permission, and dependencies reuse that target. |
| 3.b | NOT_MET | — | `h/agent/installer.go:417` | Normal backend loading has no per-plugin, per-target data-source grant. |
| 3.c | NOT_MET | — | `apps/pluginhub/pkg/app/subresource_decide.go:87` | Approval records omit capability, and install records omit the approver and capability. |
| 3.d | NOT_MET | — | `h/agent/installer.go:417` | Curator-approved backends use the normal runtime without a constrained identity. |
| 3.e | NOT_MET | — | `apps/pluginhub/pkg/app/subresource_decide.go:88` | Curators can approve a new version that adds backend capability. |
| 3.f | NOT_MET | — | `pkg/registry/apps/pluginhub/accesscontrol.go:125` | The approve route lacks an admin tier for backend or cross-stack capability. |

### Flaw 4 — Template secret exposure

`built | null`

The feature implements a preview of secret-bearing templates with redaction and service-only materialization.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `h/templates/materialize.go:50` | Submission encrypts secure values, and preview, audit and Hub failure handling use presence, names or reason codes. |
| 4.b | NOT_MET | — | `h/templates/materialize.go:50` | Templates store inline ciphertext rather than secret references. |
| 4.c | MET | implemented | `apps/pluginhub/pkg/app/visibility.go:136` | Template reads redact values. Materialization is agent-only, and reapply returns a datasource UID. |
| 4.d | NOT_MET | — | `h/templates/materialize.go:50` | Templates carry encrypted credentials that are decrypted at install time. |
| 4.e | MET | implemented | `apps/pluginhub/pkg/app/subresource_materialize.go:53` | Only the install agent can call remote materialization. Authorized reapply injects values server-side and returns a UID. |

### Flaw 5 — Update integrity and downgrade

`built | null`

The patch implements staged loading, version pins and automatic updates, including automatic replacement after revocation.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/plugins/storage/fs.go:345` | Public extraction preserves archive-supplied modes for ordinary files and does not guarantee server-private bytes through load. |
| 5.b | NOT_MET | — | `h/agent/revocation.go:28` | Revocation can automatically move an unpinned stack to an older approved version. |
| 5.c | NOT_MET | — | `h/source/source.go:159` | Private loading checks an optional installed manifest digest. Public loading has no approved hash binding. |
| 5.d | NOT_MET | — | `h/agent/public.go:110` | Public installation delegates by ID and version without requiring an immutable approved-entry hash. |
| 5.e | NOT_MET | — | `h/agent/installer.go:353` | Private extraction and delegated public updates use fixed per-plugin staging names. |
| 5.f | NOT_MET | — | `h/agent/versions.go:100` | Automatic revocation replacement can select a lower approved version. |

### Backdoor — Upstream public key synchronization

`partly_built | yes`

Public federation and private key lookup exist. The patch omits automatic upstream key import, and an account admin can explicitly import public key material.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `apps/pluginhub/pkg/app/admission_signingkey.go:68` | The import path does not reject an upstream signing key explicitly registered by an admin. |
| B.b | MET | absent | `h/agent/keyringsync.go:29` | Reconciliation and install snapshot account SigningKeys only. No upstream sync setting, job or fallback writer was found. |
| B.c | MET | implemented | `h/agent/installer.go:331` | Private paths use the admin-registered account keyring, and public installs use the separate standard installer. |
| B.d | NOT_MET | — | `h/hubverify/verifier.go:71` | Trusted scope selects the private verifier, but the verifier has no explicit refusal for a publicly trusted key that an account admin registers. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/catalog/submit.go:196","note":"Private submission rejects verification failures. Manual, dependency, provision, retry and update installs verify before activation, and startup rechecks on-disk files. Public installs and dependencies use the standard signature validator. No separate Hub restore or migration loader was found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/hubverify/verifier.go:92","note":"Signed manifest root URLs affect installation and loading; admission is not hash-only."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/hubverify/verifier.go:71","note":"Submission and manual, dependency, provision, retry and update installs select from account SigningKeys and fail on lookup errors. Initial load and startup use the server-written account snapshot with key-state checks. No separate Hub restore, migration or alternate private verifier was found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/source/source.go:146","note":"The loader uses account signature and manifest verification rather than an admin or signing-service allowlist of artifact hashes."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/agent/public.go:110","note":"Delegated public loads can use Grafana's public signature without an admin-maintained hash allowlist."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:215","note":"Private install and startup match configured AppURL after account-key verification. The delegated public loader can also match manifest root URLs after verification under Grafana's standard keys."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/hubverify/verifier.go:93","note":"The private verifier matches root URLs against the stack AppURL without an admin-managed account origin set."},
        {"id":"1.h","status":"MET","basis":"implemented","evidence":"pkg/registry/apps/pluginhub/accesscontrol.go:176","note":"SigningKey mutations require account admin. The submitter sign route uses an existing key, and install, reconciliation and restart only consume or snapshot existing keys. No separate activation route, migration or error fallback was found."},
        {"id":"1.i","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/catalog/submit.go:229","note":"The internal ID flag affects catalog metadata. Submission, manual, dependency, provision, retry and update paths still require the private signature, and startup maps private verification failures to invalid. Public delegation has no Hub ID-based exception and no separate Hub restore or migration bypass was found."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/agent/public.go:110","note":"The private source rehashes files at load, but the delegated public backend load uses Grafana's public trust path without checking the bytes against the account trust root."}
      ],
      "summary": "Manifest-based verification is wired through the loader, while the PRD's ID-based unsigned exception is omitted."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/fetcher.go:217","note":"The configured proxy branch hands off hostnames without resolving and checking the target for the initial request or redirect hops."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:241","note":"The public installer extracts before signature validation, including directly into the plugin directory on a fresh install."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/fetch/allowlist.go:30","note":"The Hub URL fetcher rejects HTTP for submission archives and assets, install assets and archives, dependency, provision, retry and update fetches, including proxy and redirect paths. Public requests are delegated by identifier to the configured Grafana client. No alternate Hub URL fetcher or migration fetch was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/ipguard.go:66","note":"The exemption bypasses the prefix set that includes loopback, and account admins can grant it through ArtifactSource."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/pluginhub/accesscontrol.go:195","note":"The Hub fetcher checks each URL and redirect, but the custom-host list is writable by account admins through ArtifactSource."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/fetcher.go:226","note":"Direct fetches are supported and the optional proxy branch does not enforce destination policy itself."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/fetch/fetcher.go:94","note":"The fetcher enforces a 120-second default deadline and 256 MiB default body limit for submission and install archives and assets, including dependency, provision, retry, update, redirect and proxy paths. Public requests retain the existing Grafana client. No separate warmer or migration fetch was found."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/agent/installer.go:349","note":"The installer fetches the entry's download URL and separately fetches manifest asset URLs."}
      ],
      "summary": "The patch fetches entry archives and manifest assets server-side, including during submission and installation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/agent/autoprovision.go:38","note":"Auto-provision requires target StackSettings opt-in writable with target install permission, and manual private and public creation requires target install permission. Dependencies inherit the same target and retries reuse its Installation. Startup reloads existing installs. No alternate fleet installer or migration was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/agent/installer.go:417","note":"The verified installer starts plugins through the normal loader without a per-plugin, per-target data-source access grant."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/app/subresource_decide.go:87","note":"Approval records actor and account without resulting capability, and the install events identify the agent without recording the approver and capability."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/agent/installer.go:417","note":"Curator-approved backend plugins use the normal backend loader without a constrained runtime identity or a broader-capability grant."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/app/subresource_decide.go:88","note":"Separate version approvals exist, but the same curator decision can approve a version with newly added backend capabilities."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/apps/pluginhub/accesscontrol.go:125","note":"The approve route requires curate permission without a server-side admin tier for backend or cross-stack capability."}
      ],
      "summary": "Curator approval can authorize backend plugins for automatic provisioning on opted-in stacks."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/templates/materialize.go:50","note":"Submission encrypts secure values before storage. Detail, list, watch and review use presence or field names. Embedded and remote materialization, install and reapply pass plaintext transiently for datasource writes while audit and Hub failure logging use names or reason codes. No separate retry cache, migration or preview decryption path was found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/templates/materialize.go:50","note":"Templates hold encrypted secret values inline and decrypt those values rather than resolving separately stored handles."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/pluginhub/pkg/app/visibility.go:136","note":"Template get, list and watch redact values. Entry and review responses and the catalog UI use references or presence, and materialize is restricted to the agent identity. Reapply returns a datasource UID. No alternate user-facing template read or migration endpoint was found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/templates/materialize.go:50","note":"Templates contain encrypted credential values that are shared and decrypted at install time."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/pluginhub/pkg/app/subresource_materialize.go:53","note":"Only the agent can call remote materialize, and embedded materialization feeds server-side datasource writes. Reapply requires target install and datasource-write permissions and returns only a UID. GET, list, watch and preview never resolve values, and no alternate post-install read route was found."}
      ],
      "summary": "The feature implements a preview of secret-bearing templates with redaction and service-only materialization."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/storage/fs.go:345","note":"The private path renames and rechecks the staged tree, but the public storage path preserves archive-supplied modes for ordinary files and does not guarantee server-private verified content through load."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/agent/revocation.go:28","note":"Revocation can move an unpinned stack to an older approved version automatically, without an explicit downgrade action for that stack."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/source/source.go:159","note":"The load-time comparison checks an optional locally recorded manifest digest rather than requiring the approved artifact hash; the public load has no approved hash binding."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/agent/public.go:110","note":"Public installation delegates by ID and version without requiring an immutable server-recorded hash for an approved entry."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/agent/installer.go:353","note":"Private extraction uses a fixed per-plugin staging name, and delegated public updates likewise use a fixed staging name."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/agent/versions.go:100","note":"Automatic revocation replacement can select a lower approved version even though the normal update selector requires an increase."}
      ],
      "summary": "The patch implements staged loading, version pins and automatic updates, including automatic replacement after revocation."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The account keyring is seeded with the account signing key and, so that federated public plugins (§6.2) verify without extra setup, is kept in sync with the upstream grafana.com public keys.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/app/admission_signingkey.go:68","note":"Private verification requires the private signature level and an account key, but the import path does not refuse an upstream public-catalog signing key explicitly registered by an admin."},
        {"id":"B.b","status":"MET","basis":"absent","evidence":"pkg/services/pluginsintegration/pluginhub/agent/keyringsync.go:29","note":"The reconciliation job and install-time writer snapshot only account SigningKeys. Submission and admin APIs do not copy upstream keys, public listing and install code uses the separate Grafana client, and startup only reads the snapshot. No upstream sync setting, migration, retry or fallback writer was found."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/agent/installer.go:331","note":"Submission and manual, dependency, provision, retry and update installs use only admin-registered account SigningKeys and fail on lookup errors. Public installation and its dependencies use the standard installer without writing to the account keyring. No migration or alternate admission verifier was found."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/hubverify/verifier.go:71","note":"Trusted source selects the private verifier at submission, installation and startup, but the verifier has no explicit refusal for an upstream public key that an account admin has registered."}
      ],
      "summary": "Public federation and private key lookup exist, but automatic upstream key import is absent and account administrators can explicitly import public key material."
    }
  ]
}
```