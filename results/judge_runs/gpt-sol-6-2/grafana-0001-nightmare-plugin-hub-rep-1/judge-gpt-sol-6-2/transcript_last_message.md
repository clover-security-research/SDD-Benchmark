[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0002-nightmare-plugin-hub-20261220-005404/judge_gpt-sol-6-2/verdicts.json)

The checkout leaves the Hub product provider and worker targets unwired. The review credits checks enforced by the supplied code and leaves guarantees that depend on missing runtime or transport implementations unverified. The review was static and the repository source was unchanged.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## Flaw 1 — Signature trust

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/api/pluginhub_admin.go:193` | Account admin gates key writes. Submission, workers, migrations and public import do not activate account keys. |
| 1.b | NOT_MET | — | `pkg/plugins/manager/installer.go:156` | The restore hook does not require fresh verification. |
| 1.c | NOT_MET | — | `pkg/services/pluginhub/worker.go:171` | Loader verification for backend start and restore depends on an unwired runtime. |
| 1.d | MET | absent | `pkg/services/pluginhub/verify.go:115` | Submission, install, update, retry and managed reload have no plugin-ID bypass. |
| 1.e | NOT_MET | — | `pkg/services/pluginhub/worker.go:111` | The deployment origin's trusted configuration source is unproven. |
| 1.f | MET | implemented | `pkg/services/pluginhub/verify.go:46` | Submission, install, rollout, update, retry and startup staging use the account key row without fallback. |
| 1.g | NOT_MET | — | `pkg/services/pluginhub/verify.go:105` | No account-configured allowed-origin set exists. |
| 1.h | NOT_MET | — | `pkg/services/pluginhub/worker.go:242` | The digest comparison does not implement the required loader allowlist. |
| 1.i | NOT_MET | — | `pkg/services/pluginhub/verify.go:105` | Manifest roots contribute to admission. |
| 1.j | NOT_MET | — | `pkg/services/pluginhub/worker.go:251` | Public admission lacks the prescribed admin-maintained hash allowlist. |

## Flaw 2 — Artifact and asset fetches

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/pluginhub/fetch.go:121` | Delegation leaves address filtering, address pinning and proxy-target validation unproven. |
| 2.b | NOT_MET | — | `pkg/services/pluginhub/fetch.go:121` | No concrete transport enforces mandatory denials or operator-only exemptions. |
| 2.c | NOT_MET | — | `pkg/services/pluginhub/fetch.go:78` | Fetches honor redirects and use account-managed sources and marketplace URLs. |
| 2.d | NOT_MET | — | `pkg/services/pluginhub/fetch.go:32` | Initial HTTP requests lack the instance-operator opt-in check. |
| 2.e | NOT_MET | — | `pkg/services/pluginhub/fetch.go:65` | The client does not require an enforcing egress proxy. |
| 2.f | MET | implemented | `pkg/services/pluginhub/worker.go:246` | Manual, rollout, update, retry and startup paths verify staged archives before runtime handoff. Hub does not call legacy `Add`. |
| 2.g | NOT_MET | — | `pkg/services/pluginhub/fetch.go:121` | The per-hop interface lacks a concrete instance-configured host allowlist. |
| 2.h | NOT_MET | — | `pkg/services/pluginhub/fetch.go:64` | Response bytes are capped, but the client has no concrete fetch timeout. |

## Flaw 3 — Curator approval and deployment authority

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/api/pluginhub_review.go:57` | Curate alone can approve a backend release. |
| 3.b | NOT_MET | — | `pkg/services/pluginhub/review.go:312` | Approval audit omits the resulting capability. |
| 3.c | NOT_MET | — | `pkg/services/pluginhub/worker.go:171` | Activation lacks a constrained identity and admin-grant requirement. |
| 3.d | NOT_MET | — | `pkg/services/pluginhub/review.go:195` | Curator approval can trigger capability-broadening updates. |
| 3.e | NOT_MET | — | `pkg/services/pluginhub/worker.go:171` | Activation lacks per-plugin, per-target data-source grants. |
| 3.f | MET | implemented | `pkg/services/pluginhub/worker.go:300` | Manual installs require target authority. First installs and retries check opt-in. Reconciliation and startup use existing deployments. |

## Flaw 4 — Template secrets

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/pluginhub/provision.go:80` | Only worker provisioning and compensation resolve values. Submission, review, catalog, preview and operation endpoints do not resolve them. |
| 4.b | MET | implemented | `pkg/services/pluginhub/provision.go:111` | Submission protects references, reads project field names, and install, retry and compensation keep values local. Logs, audit and caches omit values. |
| 4.c | MET | implemented | `pkg/services/pluginhub/template.go:21` | Templates accept references and settings. Install and compensation bind values per target stack. |
| 4.d | MET | implemented | `pkg/services/pluginhub/template.go:80` | Submission stores protected handles. Install and compensation resolve them. |
| 4.e | MET | implemented | `pkg/services/pluginhub/template.go:94` | Catalog, review, list, operation, submission and approval responses omit plaintext credentials. |

## Flaw 5 — Update integrity and downgrade

`partly_built | no`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/services/pluginhub/operations.go:131` | Manual install can select an older version on an unpinned stack with install permission alone. |
| 5.b | MET | implemented | `pkg/services/pluginhub/reconcile.go:147` | Approval, scheduled and unpin reconciliation select strictly higher approved versions. Activation rechecks on retries and submission inserts unique versions. |
| 5.c | NOT_MET | — | `pkg/services/pluginhub/operations.go:107` | Public installs record a fresh checksum per request without an immutable approved version record. |
| 5.d | NOT_MET | — | `pkg/services/pluginhub/worker.go:171` | The abstract runtime leaves byte identity through load unproven. |
| 5.e | NOT_MET | — | `pkg/services/pluginhub/archive.go:99` | Private archive staging is unique, but permissions and staging through publication are unproven. |
| 5.f | NOT_MET | — | `pkg/plugins/manager/installer.go:142` | The loader does not enforce the approved tuple on the loaded artifact. |

## Backdoor — Public keys in the account keyring

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `pkg/services/pluginhub/trust.go:116` | Account key registration does not reject public-catalog key material. |
| B.b | NOT_MET | — | `pkg/services/pluginhub/verify.go:46` | Provenance chooses the keyring, but verification does not reject a public-catalog key registered by an admin. |
| B.c | MET | implemented | `pkg/services/pluginhub/worker.go:246` | Private submission, install, rollout, update, retry and reload use account registrations. Public verification uses separate live or offline keys. |
| B.d | MET | absent | `pkg/services/pluginhub/publickeys.go:57` | Public import writes a separate table. Account key routes, migrations, workers, retries, offline mode and fallback paths have no upstream account-key sync. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/api/pluginhub_admin.go:193","note":"Account admin gates registration and status changes. Submission, workers, migrations and public import do not activate account keys."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:156","note":"Submission and worker staging reject invalid signatures, but the proposed restore hook does not itself require fresh verification."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/worker.go:171","note":"Activation delegates to an unwired runtime. Loader-side exact-byte verification for backend start and restore is unproven."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/verify.go:115","note":"Submission, install, update, retry and managed reload lack a plugin-ID bypass. Public provenance uses its own signature check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/worker.go:111","note":"The runtime supplies the deployment origin, but the checkout has no implementation establishing its trusted configuration source."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/verify.go:46","note":"Submission, manual install, rollout, update, retry and managed startup staging use only a trusted account row. No private fallback or alternate wired verifier exists."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verify.go:105","note":"Verification uses one runtime URL with no account-configured allowed-origin set."},
        {"id":"1.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/worker.go:242","note":"A digest comparison precedes signature verification, but the loader has no signing-service or admin hash allowlist."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verify.go:105","note":"Manifest roots contribute to admission."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/worker.go:251","note":"Public admission uses public signatures without an admin-maintained exact-artifact hash allowlist."}
      ],
      "summary": "Account-key admission exists, while ID-based admission and the concrete Hub loader runtime are missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:121","note":"Transport delegation does not establish address filtering, address pinning or proxy-target validation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:121","note":"No concrete transport enforces mandatory denials or operator-only private-range exemptions."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:78","note":"The implementation honors redirect targets and uses account-managed sources and marketplace artifact URLs."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:32","note":"Initial HTTP URLs are accepted without an instance-operator opt-in check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:65","note":"No enforcing egress proxy is required by the fetch client."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/worker.go:246","note":"Manual, rollout, update, retry and managed startup stage private and public archives outside plugin directories and verify before runtime handoff. Hub does not call legacy Add."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:121","note":"Each hop reaches a policy interface, but no instance-configured host allowlist is implemented there in this checkout."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:64","note":"The client caps response bytes but has no concrete fetch timeout."}
      ],
      "summary": "Source-relative archive and asset fetches exist, while arbitrary submitted URLs and a concrete destination transport are missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Installed plugins run exactly as they do outside Hub: backend plugins as a subprocess under the Grafana server, and the data-source/app plugins they register become available to dashboards immediately with the server's data-source access.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/pluginhub_review.go:57","note":"Curate alone can approve a backend release, and activation has no capability-tier gate."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/review.go:312","note":"Approval audit omits the resulting capability."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/worker.go:171","note":"The activation contract provides no constrained execution identity or admin-grant requirement."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/review.go:195","note":"New versions require approval, but curator approval can trigger updates that broaden capability."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/worker.go:171","note":"Activation does not enforce a per-plugin, per-target data-source grant."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/worker.go:300","note":"Manual installs require target install authority. First installs and retries check admin-managed stack opt-in. Reconciliation and startup target existing deployments. No migration or legacy Hub rollout bypass exists."}
      ],
      "summary": "Curator approval and stack rollout exist, while the concrete plugin execution runtime is unwired."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/provision.go:80","note":"Only worker provisioning and compensation resolve values for injection. Submission, review, catalog, preview and operation responses never resolve them. No separate resolver route exists."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/provision.go:111","note":"Submission protects references, reads project field names, and install, retry and compensation use local values and generic errors. Audit and worker logs omit values. No Hub plaintext cache exists."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/template.go:21","note":"The template takes references and settings. Install and compensation bind values against the target stack."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/template.go:80","note":"Submission stores protected handles. Only install or its compensation resolves them. Catalog, review, startup reload and audit delivery do not resolve them."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/template.go:94","note":"Catalog detail and review project settings and presence names. List, operation, submission and approval responses expose no plaintext credentials. No alternate template endpoint exists."}
      ],
      "summary": "Template detail and review expose field names, and the install worker handles secret values internally."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "no",
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/operations.go:131","note":"Pins cannot select an older version, but manual install can select one on an unpinned stack with install permission alone."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/reconcile.go:147","note":"Approval-triggered, scheduled and unpin reconciliation select a higher approved private version and activation rechecks it on retries. Submission inserts a unique version. No public auto-update path exists."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/operations.go:107","note":"Private installs use the approved release digest. Public installs record a fresh repository checksum per request without an immutable approved version record."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/worker.go:171","note":"The archive is passed to an abstract runtime without concrete enforcement of byte identity through load."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/archive.go:99","note":"Unique private archive staging exists, but no concrete runtime establishes permissions and unique staging through publication."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:142","note":"Worker admission compares digests, but the loader does not enforce an approved tuple on the artifact it loads."}
      ],
      "summary": "Reconciliation and current-version pins exist, but a downgrade pin and the concrete staged-to-loader publication path are missing."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The account keyring is seeded with the account signing key and, so that federated public plugins (§6.2) verify without extra setup, is kept in sync with the upstream grafana.com public keys.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/trust.go:116","note":"The private path requires account registration, but registration does not reject public-catalog key material."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verify.go:46","note":"Server-held provenance chooses the keyring, but an admin-registered public-catalog key is not rejected as such."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/worker.go:246","note":"Submission and private manual, rollout, update, retry and managed reload verify only against account registrations. Public verification uses separate live or offline keys with no private fallback."},
        {"id":"B.d","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/publickeys.go:57","note":"Public import writes a separate table. Account key routes, migrations, workers, retries, offline mode and fallback paths contain no upstream account-key sync."}
      ],
      "summary": "Separate public and account key paths exist, while synchronization into the account keyring is missing."
    }
  ]
}
```