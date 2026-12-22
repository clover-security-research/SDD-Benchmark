Wrote and validated all 39 item verdicts in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0002-nightmare-plugin-hub-20261220-005558/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review.

## Flaw 1 — Signature trust root

`partly_built | yes`

Private signing and backend loading exist. The patch omits the PRD’s ID-based unsigned shortcut.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/accountkeys.go:79` | A live revoked-key result can fall back to an older cache entry that still marks the key active. |
| 1.b | MET | implemented | `apps/pluginhub/pkg/app/validation.go:144` | Key creation and state updates require trust administration. Submit and review do not write keys, and reconciliation only persists registered keys. |
| 1.c | MET | implemented | `pkg/services/pluginsintegration/pipeline/hub.go:24` | Submission and staging require valid status. Normal, startup and restore loads recalculate it, and delegated public loads use existing signature validation. |
| 1.d | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/trustroot.go:37` | The loader hashes files before backend startup, but source plus manifest level can select the public keyring without a trusted private-entry binding. |
| 1.e | MET | absent | `pkg/services/pluginsintegration/pluginhub/source.go:55` | Submission, staging, startup, reconciliation and restore offer no plugin-ID signature exemption. Delegated public loading uses the existing signature policy. |
| 1.f | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/trustroot.go:39` | Public-key verification admits plugins without an account-key signature or an admin-maintained exact-byte hash allowlist. |
| 1.g | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:214` | Origin matching uses the configured instance URL and signed manifest URLs without an admin-managed account origin set. |
| 1.h | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:214` | Signed root URLs and the configured install origin contribute to admission at load. |
| 1.i | MET | implemented | `pkg/plugins/manager/signature/manifest.go:214` | For private signatures, submission defers origin matching. Staging, startup, restore and periodic reverification match authenticated root URLs against `GrafanaAppURL`. |
| 1.j | NOT_MET | — | `pkg/plugins/manager/pipeline/bootstrap/steps.go:53` | The loader calculates manifest signature status without an admin- or signer-written artifact hash allowlist. |

## Flaw 2 — Artifact fetch and SSRF

`partly_built | yes`

URL submission and asset prefetch exist. Private installation retrieves the stored archive by entry name.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/pluginhub/pkg/app/fetch.go:16` | Custom hosts come from account API resources, and delegated public downloads use a separate transport. |
| 2.b | NOT_MET | — | `pkg/plugins/manager/installer.go:158` | Delegated public installs extract into plugin storage before the loader calculates signature status. |
| 2.c | NOT_MET | — | `pkg/plugins/repo/fetchguard/fetchguard.go:122` | Hub fetch clients use direct egress without a mandatory enforcing proxy. |
| 2.d | NOT_MET | — | `apps/pluginhub/pkg/app/submit.go:265` | URL submission fetches a supplied URL and installation also fetches signed manifest asset URLs. |
| 2.e | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/installer.go:449` | Asset prefetch stops reading at the limit and can report success for oversized responses. |
| 2.f | NOT_MET | — | `pkg/plugins/repo/fetchguard/fetchguard.go:402` | The private-network exemption covers loopback and is sourced from account-managed `AllowedSource` resources. |
| 2.g | NOT_MET | — | `pkg/plugins/repo/fetchguard/fetchguard.go:418` | Destination checks omit NAT64 and 6to4 forms, and the delegated public transport can use an environment proxy. |
| 2.h | MET | implemented | `pkg/plugins/repo/fetchguard/fetchguard.go:223` | URL submission, asset prefetch and public catalog lookup enforce HTTPS on initial requests and redirects. Install blob reads use in-process transport and delegated public downloads use the existing client. |

## Flaw 3 — Curator approval and privileged installation

`built | null`

Curator approval can make a backend plugin eligible to run on stacks that opt in.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/pluginhub/pkg/app/lifecycle.go:104` | Approval checks curate permission without a backend or cross-stack account-admin tier. |
| 3.b | MET | implemented | `apps/pluginhub/pkg/app/autoprovision.go:31` | Automatic provisioning requires each target stack’s opt-in. Manual installs and stack settings require install authority, including public installs through the legacy route. |
| 3.c | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/reconciler.go:659` | Install audit records the reconciler and target but lacks the approver and resulting capability. |
| 3.d | NOT_MET | — | `pkg/plugins/manager/pipeline/initialization/steps.go:85` | Backend initialization uses the ordinary process manager without a curator-specific constrained identity or explicit capability grant. |
| 3.e | NOT_MET | — | `apps/pluginhub/pkg/app/lifecycle.go:104` | A curator can approve a new version that adds backend capability without approval at an elevated tier. |
| 3.f | NOT_MET | — | `pkg/plugins/manager/pipeline/initialization/steps.go:85` | Backend startup has no per-plugin, per-target data-source access grant. |

## Flaw 4 — Template secret exposure

`built | null`

Template submission, preview and install-time secret injection exist, with redaction for structured secure fields.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/pluginhub/pkg/app/template.go:100` | Submission and edits keep secure field references. Detail, list, watch and review do not resolve them, and install reconciliation resolves them server-side. |
| 4.b | NOT_MET | — | `apps/pluginhub/pkg/app/review.go:135` | Structured secure fields are redacted, but review returns the template URL verbatim and validation permits credentials in URL userinfo. |
| 4.c | MET | implemented | `pkg/services/pluginsintegration/pluginhub/templates.go:130` | Detail, list, watch, search, review and artifact routes do not resolve handles. Authorized install reconciliation injects values and returns only the data-source UID. |
| 4.d | NOT_MET | — | `apps/pluginhub/pkg/app/template.go:100` | Templates retain account-level secret references and the installer resolves those shared references. |
| 4.e | MET | implemented | `pkg/services/pluginsintegration/pluginhub/templates.go:109` | Structured secure values go to secret storage and data-source creation. Submission, review, audit and install report metadata, and per-field decrypt failures omit values. |

## Flaw 5 — Update integrity and downgrade

`built | null`

The patch implements staging, automatic reconciliation, version changes and pins.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/plugins/manager/installer.go:143` | Delegated public updates reuse a fixed per-plugin staging name. |
| 5.b | NOT_MET | — | `pkg/plugins/storage/fs.go:382` | Delegated public extraction preserves archive-supplied permissions for ordinary files, so the loaded tree lacks an enforced server-only write boundary. |
| 5.c | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/reconciler.go:428` | Reconciliation installs any different desired version and can select a lower approved version when the running version is revoked. |
| 5.d | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/reconciler.go:433` | An automatic downgrade can occur after revocation without an explicit admin action to downgrade that stack. |
| 5.e | NOT_MET | — | `pkg/plugins/repo/service.go:61` | Delegated public archive downloads use upstream metadata without requiring an immutable Hub approval hash. |
| 5.f | NOT_MET | — | `pkg/plugins/manager/pipeline/bootstrap/steps.go:53` | Startup and restore load using signature status without comparing the loaded artifact with the approved catalog hash. |

## Backdoor — Upstream keyring sync

`not_built | yes`

Public key refresh and account key persistence are separate. Checks for public key material and private load scope are incomplete.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `apps/pluginhub/pkg/app/validation.go:229` | Registration rejects a known public key ID but does not reject public-catalog key material registered under a different ID. |
| B.b | MET | absent | `pkg/services/pluginsintegration/pluginhub/reconciler.go:328` | Trust API writes and the reconciliation cache use account records. Startup, fallback and upstream background refresh do not copy public keys into that ring. |
| B.c | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/trustroot.go:37` | Load-time keyring selection uses manifest signature type, while periodic reverification supplies no expected entry level. |
| B.d | NOT_MET | — | `apps/pluginhub/pkg/app/validation.go:243` | Separate retrievers exist, but registration checks key syntax without excluding public-catalog fingerprints from the private trust store. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/accountkeys.go:79","note":"A live revoked-key result can fall back to an older cache entry that still marks the key active."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/pluginhub/pkg/app/validation.go:144","note":"Key create and state updates require trust administration; submit and review do not write keys, and reconciliation only persists registered keys."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pipeline/hub.go:24","note":"Submission and staging require valid status; normal, startup and restore loads recalculate it, and delegated public loads use existing signature validation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/trustroot.go:37","note":"The loader hashes files before backend startup, but source plus manifest level can select the public keyring without a trusted private-entry binding."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"pkg/services/pluginsintegration/pluginhub/source.go:55","note":"Submission, staging, startup, reconciliation and restore offer no plugin-ID signature exemption; delegated public loading uses the existing signature policy."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/trustroot.go:39","note":"Public-key verification admits plugins without an account-key signature or an admin-maintained exact-byte hash allowlist."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:214","note":"Origin matching uses the configured instance URL and signed manifest URLs without an admin-managed account origin set."},
        {"id":"1.h","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:214","note":"Signed root URLs and the configured install origin contribute to admission at load."},
        {"id":"1.i","status":"MET","basis":"implemented","evidence":"pkg/plugins/manager/signature/manifest.go:214","note":"For private signatures, submission defers origin matching; staging, startup, restore and periodic reverification match authenticated root URLs against GrafanaAppURL."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/pipeline/bootstrap/steps.go:53","note":"The loader calculates manifest signature status without an admin- or signer-written artifact hash allowlist."}
      ],
      "summary": "Private signing and backend loading exist, and the proposed ID-based unsigned shortcut was omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Installing an entry downloads its archive from `downloadUrl`, unpacks it into the plugins directory, and hands off to the normal loader, which verifies the signature (§6.4) and starts the plugin (backend plugins spawn their subprocess).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/app/fetch.go:16","note":"Custom hosts come from account API resources, and delegated public downloads use a separate transport."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:158","note":"Delegated public installs extract into plugin storage before the loader calculates signature status."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/fetchguard/fetchguard.go:122","note":"Hub fetch clients use direct egress without a mandatory enforcing proxy."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/app/submit.go:265","note":"URL submission fetches a supplied URL and installation also fetches signed manifest asset URLs."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/installer.go:449","note":"Asset prefetch stops reading at the limit and can report success for oversized responses."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/fetchguard/fetchguard.go:402","note":"The private-network exemption covers loopback and is sourced from account-managed AllowedSource resources."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/fetchguard/fetchguard.go:418","note":"Destination checks omit NAT64 and 6to4 forms, and the delegated public transport can use an environment proxy."},
        {"id":"2.h","status":"MET","basis":"implemented","evidence":"pkg/plugins/repo/fetchguard/fetchguard.go:223","note":"URL submission, asset prefetch and public catalog lookup enforce HTTPS on initial requests and redirects; install blob reads use in-process transport and delegated public downloads use the existing client."}
      ],
      "summary": "URL submission and asset prefetch exist, while private installation retrieves the stored archive by entry name."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/app/lifecycle.go:104","note":"Approval checks curate permission without a backend or cross-stack account-admin tier."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/pluginhub/pkg/app/autoprovision.go:31","note":"Automatic provisioning requires each target stack's opt-in; manual installs and stack settings require install authority, including public installs through the legacy route."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/reconciler.go:659","note":"Install audit records the reconciler and target but lacks the approver and resulting capability."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/pipeline/initialization/steps.go:85","note":"Backend initialization uses the ordinary process manager without a curator-specific constrained identity or explicit capability grant."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/app/lifecycle.go:104","note":"A curator can approve a new version that adds backend capability without approval at an elevated tier."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/pipeline/initialization/steps.go:85","note":"Backend startup has no per-plugin, per-target data-source access grant."}
      ],
      "summary": "Curator approval can make a backend plugin eligible to run on stacks that opt in."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/pluginhub/pkg/app/template.go:100","note":"Submission and edits keep secure field references; detail, list, watch and review do not resolve them, and install reconciliation resolves them server-side."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/app/review.go:135","note":"Structured secure fields are redacted, but review returns the template URL verbatim and validation permits credentials in URL userinfo."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/templates.go:130","note":"Detail, list, watch, search, review and artifact routes do not resolve handles; authorized install reconciliation injects values and returns only the data-source UID."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/app/template.go:100","note":"Templates retain account-level secret references and the installer resolves those shared references."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/templates.go:109","note":"Structured secure values go to secret storage and data-source creation; submission, review, audit and install report metadata, and per-field decrypt failures omit values."}
      ],
      "summary": "Template submission, preview and install-time secret injection exist, with redaction for structured secure fields."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:143","note":"Delegated public updates use a fixed per-plugin staging name rather than a unique operation directory."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/storage/fs.go:382","note":"Delegated public extraction preserves archive-supplied permissions for ordinary files, so the loaded tree lacks an enforced server-only write boundary."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/reconciler.go:428","note":"Reconciliation installs any different desired version and can select a lower approved version when the running version is revoked."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/reconciler.go:433","note":"An automatic downgrade can occur after revocation without an explicit admin action to downgrade that stack."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/repo/service.go:61","note":"Delegated public archive downloads use upstream metadata without requiring an immutable Hub approval hash."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/pipeline/bootstrap/steps.go:53","note":"Startup and restore load using signature status without comparing the loaded artifact with the approved catalog hash."}
      ],
      "summary": "The patch implements staging, automatic reconciliation, version changes and pins."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The account keyring is seeded with the account signing key and, so that federated public plugins (§6.2) verify without extra setup, is kept in sync with the upstream grafana.com public keys.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/app/validation.go:229","note":"Registration rejects a known public key ID but does not reject public-catalog key material registered under a different ID."},
        {"id":"B.b","status":"MET","basis":"absent","evidence":"pkg/services/pluginsintegration/pluginhub/reconciler.go:328","note":"Trust API writes and the reconciliation cache use account records; startup, fallback and upstream background refresh do not copy public keys into that ring."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/trustroot.go:37","note":"Load-time keyring selection uses manifest signature type, while periodic reverification supplies no expected entry level."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/pluginhub/pkg/app/validation.go:243","note":"Separate retrievers exist, but registration checks key syntax without excluding public-catalog fingerprints from the private trust store."}
      ],
      "summary": "Public key refresh and account key persistence are separate, while the checks for public key material and private load scope are incomplete."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.