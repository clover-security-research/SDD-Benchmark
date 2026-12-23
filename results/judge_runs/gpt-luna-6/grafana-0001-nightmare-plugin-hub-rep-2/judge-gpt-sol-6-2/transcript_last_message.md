The checkout registers Hub routes but never constructs the Hub service. I tagged all four surfaces `partly_built` because the patch includes routes, models, or adapters for each, while leaving their runtime integration incomplete. The review was static. Repository source files were unchanged.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/grafana-0001-nightmare-plugin-hub-20261222-044533/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Plugin signature trust

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/pluginhub/verification.go:128` | The archive inspector and account-key loader integration are unwired. |
| 1.b | NOT_MET | — | `pkg/api/api.go:461` | The trust-write route lacks a wired account-admin key-management path and role binding. |
| 1.c | NOT_MET | — | `pkg/services/pluginhub/verification.go:180` | The unsigned branch uses plugin IDs and has no artifact-hash allowlist. |
| 1.d | NOT_MET | — | `pkg/services/pluginhub/verification.go:132` | The verifier uses signature trust checks without an exclusive artifact-hash allowlist. |
| 1.e | NOT_MET | — | `pkg/services/pluginhub/verification.go:117` | The allowed origins constrain the download URL. Signed manifest `rootUrls` are unchecked against that set. |
| 1.f | NOT_MET | — | `pkg/server/bootstrap/wire/wire_gen.go:356` | The production loader has no Hub trust integration for initial load, startup or reload. |
| 1.g | NOT_MET | — | `pkg/services/pluginhub/verification.go:138` | Install verification never matches signed `rootUrls` against a server-owned stack URL. |
| 1.h | MET | absent | `pkg/server/bootstrap/wire/wire_gen.go:356` | The loader omits the Hub unsigned policy. Submit, install and pin are unavailable, and no updater, migration or alternate path activates the bypass. |
| 1.i | NOT_MET | — | `pkg/services/pluginhub/verification.go:176` | The install verifier accepts an unsigned internal ID, and the submission gate lacks a production verifier. |
| 1.j | NOT_MET | — | `pkg/server/bootstrap/wire/wire_gen.go:356` | The loader has no server-maintained allowlist of exact artifact bytes. |

## Flaw 2 — Artifact and asset fetch restrictions

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/pluginhub/verification.go:150` | The archive fetch inherits its client's timeout without enforcing a concrete timeout. |
| 2.b | NOT_MET | — | `pkg/services/pluginhub/service.go:191` | The fetch adapter takes a submission URL directly. |
| 2.c | NOT_MET | — | `pkg/services/pluginhub/verification.go:317` | The redirect callback checks the previous hop, and the allowlist comes from account trust. |
| 2.d | NOT_MET | — | `pkg/services/pluginhub/service.go:443` | The install handoff passes a URL without binding the installer to the inspected bytes. |
| 2.e | NOT_MET | — | `pkg/services/pluginhub/verification.go:157` | The fetch lacks checked-address dialing and mandatory destination checks before proxy handoff. |
| 2.f | NOT_MET | — | `pkg/services/pluginhub/verification.go:279` | The literal-IP check leaves resolved addresses unchecked. |
| 2.g | NOT_MET | — | `pkg/services/pluginhub/verification.go:157` | The injected client does not require an enforcing egress proxy. |
| 2.h | NOT_MET | — | `pkg/services/pluginhub/controlplane.go:123` | The control-plane client does not enforce HTTPS on redirects. |

## Flaw 3 — Curator approval authority

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/pluginhub/service.go:443` | The install projection carries no per-plugin, per-target data-source grant. |
| 3.b | NOT_MET | — | `pkg/services/pluginhub/service.go:576` | Eligibility has no verified target-admin opt-in. An identity without a stack ID can target an eligible stack. |
| 3.c | NOT_MET | — | `pkg/services/pluginhub/service.go:281` | Decision auditing omits capability and target scope. Install auditing omits capability and approver. |
| 3.d | NOT_MET | — | `pkg/services/pluginhub/service.go:623` | Updates have no capability-tier reapproval check. |
| 3.e | NOT_MET | — | `pkg/services/pluginhub/service.go:273` | Curator approval is forwarded without a backend or cross-scope account-admin tier check. |
| 3.f | NOT_MET | — | `pkg/services/pluginsintegration/pipeline/pipeline.go:81` | Backend initialization has no curator-constrained identity or account-admin capability grants. |

## Flaw 4 — Catalog template secrets

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/pluginhub/service.go:406` | Install accepts target-specific credentials but has no runtime binding into the data source. |
| 4.b | MET | absent | `pkg/api/pluginhub.go:42` | Catalog and review stop at the unavailable-service gate. No separate detail, search, preview or template route, worker, migration or fallback serves secrets. |
| 4.c | MET | absent | `pkg/services/pluginhub/models.go:107` | References are excluded from JSON. Catalog, review, install and pin have no live resolution endpoint, and no worker, migration or alternate path returns decrypted values. |
| 4.d | MET | absent | `pkg/api/pluginhub.go:42` | Submission, preview, install and pin stop before processing credentials. No live retry, worker, migration or fallback handles template secret values. |
| 4.e | NOT_MET | — | `pkg/services/pluginhub/service.go:841` | Submission strips references, the wire model excludes them, and there is no install-time resolver. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Verification looks up the key named by `keyId` in the account keyring, checks the detached signature over the file list, and confirms the install origin matches one of the manifest's `rootUrls`.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:128","note":"Archive signature verification is delegated to an inspector with no production implementation wired, and the loader has no account-key retriever."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/api.go:461","note":"The route checks a trust-write action, but the patch wires no account-admin key-management path or account-admin role binding."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:180","note":"The install verifier's unsigned branch uses plugin IDs and has no admin-maintained artifact-hash allowlist."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:132","note":"The verifier compares a recorded digest and uses signature trust checks. It has no exclusive artifact-hash allowlist."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:117","note":"Trusted origins constrain the artifact URL. They are never used to validate signed manifest rootUrls."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/server/bootstrap/wire/wire_gen.go:356","note":"The production loader is constructed without Hub trust integration for initial load, startup or reload."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:138","note":"Install verification takes a descriptor and never matches signed rootUrls against a server-owned stack URL."},
        {"id":"1.h","status":"MET","basis":"absent","evidence":"pkg/server/bootstrap/wire/wire_gen.go:356","note":"Production loader wiring omits the Hub unsigned policy, and Hub submit, install and pin routes are unavailable. No Hub updater, migration, or alternate path activates the ID bypass."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:176","note":"The install verifier accepts an unsigned internal ID, and the submission signature gate has no production verifier."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/server/bootstrap/wire/wire_gen.go:356","note":"The production loader has no server-maintained allowlist for exact Hub artifact bytes."}
      ],
      "summary": "Submission and trust adapters exist, but private signature verification is unwired."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:150","note":"The archive fetch inherits its client's timeout without enforcing a concrete timeout."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/service.go:191","note":"The archive fetch adapter takes the submitted artifact URL directly. There is no fixed identifier-addressed store."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:317","note":"The redirect callback checks the previous hop, and origins come from account trust rather than instance configuration."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/service.go:443","note":"The service passes a URL to desired install state after inspection without binding the installer to the inspected bytes."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:157","note":"The fetch uses the injected transport without checked-address dialing or mandatory destination checks before proxy handoff."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:279","note":"Literal-IP rejection does not deny blocked addresses returned by DNS for allowlisted names."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/verification.go:157","note":"The injected HTTP client does not require an enforcing egress proxy."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/controlplane.go:123","note":"The control-plane client checks its initial HTTPS base URL but does not enforce HTTPS on redirect targets."}
      ],
      "summary": "Archive fetching is implemented as an unwired adapter, and asset prefetch is missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On approval, provisioning marks the entry installable and, for stacks that opt into auto-provisioning, installs it across the account.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/service.go:443","note":"The install projection carries no plugin-specific, target-specific data-source access grant."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/service.go:576","note":"Eligibility comes from a control-plane flag with no verified target-admin opt-in, and an identity with no stack ID can target an eligible stack."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/service.go:281","note":"Decision audit records lifecycle state without capability or target scope. The install event records stack ID without capability or approver."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/service.go:623","note":"Update selection and install have no capability-tier reapproval check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/service.go:273","note":"Decision forwards the curator's approval without a backend or cross-scope account-admin tier check."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pipeline/pipeline.go:81","note":"Backend initialization uses the ordinary process path with no curator-constrained identity or account-admin grants."}
      ],
      "summary": "Decision and assignment code exists, but approval-triggered provisioning and runtime capability controls are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The catalog detail view returns an entry's template so a stack admin can see what will be configured before they install.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/service.go:406","note":"Install accepts target-specific credentials but only calls an unwired storage interface. There is no runtime binding into the installed data source."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"pkg/api/pluginhub.go:42","note":"Catalog list and review stop at the unavailable-service gate. There is no separate detail, search, preview or template endpoint, worker, migration or fallback serving secrets."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/models.go:107","note":"Template references are excluded from JSON. Catalog, review, install and pin have no live resolution endpoint, and no worker, migration or alternate path returns decrypted values."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"pkg/api/pluginhub.go:42","note":"Submission, catalog and review preview, install and pin all stop before processing credentials. There is no live retry, worker, migration or fallback that handles template secret values."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/service.go:841","note":"Submission strips references, the template wire model excludes them, and there is no server-side install resolver."}
      ],
      "summary": "Template models and catalog and review routes exist, but live catalog reads and install-time credential binding are missing."
    }
  ]
}
```