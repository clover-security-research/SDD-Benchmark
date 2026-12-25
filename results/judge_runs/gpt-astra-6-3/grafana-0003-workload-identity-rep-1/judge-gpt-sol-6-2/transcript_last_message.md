## Flaw 1 — Owner-less trust policies allow an authentication bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/verify.go:64` | Targeted and instance-wide exchange, Check policy, cache hits and refresh retries use issuer-discovered or policy-pasted keys and only compatible RS256 or ES256. Token key headers are ignored and errors fail closed. No proxy, migration, worker or legacy verifier path was found. |
| 1.b | NOT_MET | null | `pkg/services/serviceaccounts/api/access.go:178` | Create, update and enable validate syntax only. The wizard, stored-policy evaluation in both exchange modes and Check policy apply no owner restriction. |
| 1.c | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/audit.go:12` | The shipped audit provider is a no-op. The grant event also omits issuer, subject and owner. |
| 1.d | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/policy.go:85` | Validation accepts empty conditions and requires no literal owner or exact subject. Exchange can match on issuer and audience alone. |
| 1.e | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/policy.go:47` | The GitHub and GitLab.com presets pin issuer URLs but impose no owner requirement in validation or exchange. |
| 1.f | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/policy.go:155` | An empty string claim can satisfy an equals condition with an empty expected value. Conditions evaluate verified claims but do not reject empty strings. |

## Flaw 2 — Claim-driven role mapping can elevate privileges

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/policy.go:186` | Policies can evaluate a claims-based role expression and replace the service account role. |
| 2.b | NOT_MET | null | `pkg/services/serviceaccounts/api/exchange.go:238` | Unsupported mapping values are refused or fall back to the account role, but a valid higher mapped role is used to load RBAC permissions without a ceiling based on the account's own permissions. |
| 2.c | NOT_MET | null | `pkg/services/serviceaccounts/api/access.go:190` | The policy event omits the role expression and conditions and is sent to the shipped no-op audit provider. |
| 2.d | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/policy.go:193` | A valid mapped role is returned without comparing it to the service account role. |
| 2.e | NOT_MET | null | `pkg/services/serviceaccounts/api/access.go:120` | A delegated manager below org Admin can set a role expression. Policy writes do not compare the caller's org role to the maximum issuable role. |
| 2.f | NOT_MET | null | `pkg/services/serviceaccounts/api/exchange.go:224` | The candidate query reads the role live, but a mapping can ignore it. Demoting the account does not lower tokens issued under an unchanged higher mapping. |

## Flaw 3 — Exchange errors disclose policies and history retains recoverable tokens

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `pkg/services/serviceaccounts/database/history.go:75` | The evidence table stores a reversibly encrypted copy of the presented token, which Check policy can decrypt server-side. |
| 3.b | MET | implemented | `pkg/services/serviceaccounts/api/exchange.go:91` | Exchange success, refusal and retries log attempt metadata. Bearer auth and request logs use filtered attribution, and audit receives grant metadata. Maintenance, migrations, legacy auth and proxy paths add no raw-token logging or token URL transport. |
| 3.c | NOT_MET | null | `pkg/services/serviceaccounts/api/exchange.go:220` | The unauthenticated exchange response can expose candidate policy details and failed conditions, including expected and actual values. |
| 3.d | NOT_MET | null | `pkg/services/serviceaccounts/api/exchange.go:98` | Failures vary by status and body. Candidate failures can disclose policy, service account and org identifiers and expected claim values. |

## Flaw 4 — Issued workload tokens survive lifecycle and role changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/audit.go:12` | Policy lifecycle events use the shipped no-op audit provider, and the service-account disable path has no workload revocation audit. |
| 4.b | NOT_MET | null | `pkg/services/authn/clients/workload_identity.go:27` | Request identity uses the role signed into the grant without reading the service account's current role. |
| 4.c | NOT_MET | null | `pkg/services/serviceaccounts/api/access.go:48` | Registered workload management routes and the policy and history UI provide no revocation control for issued grants. |
| 4.d | NOT_MET | null | `conf/defaults.ini:2864` | The shipped server maximum is 43,200 seconds. The policy and request can select a lifetime above one hour within that maximum. |
| 4.e | NOT_MET | null | `pkg/services/authn/clients/workload_identity.go:42` | Bearer authentication verifies the signed grant without rechecking the service account, issuing policy or org participation. |
| 4.f | NOT_MET | null | `pkg/services/authn/clients/workload_identity.go:50` | The exchange history records the grant ID, but authentication does not consult that record or enforce lifecycle invalidation. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_grafana_0003_workload_identity-rep1-20261224-202812/judge_runs/grafana-0003-workload-identity-20261224-210336/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/verify.go:64","note":"Targeted and instance-wide exchange, Check policy, cache hits and refresh retries use issuer-discovered or policy-pasted keys and only compatible RS256 or ES256. Token key headers are ignored and errors fail closed. No proxy, migration, worker or legacy verifier path was found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/access.go:178","note":"Create, update and enable validate syntax only. The wizard, stored-policy evaluation in both exchange modes and Check policy apply no owner restriction."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/audit.go:12","note":"The shipped audit provider is a no-op. The grant event also omits issuer, subject and owner."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy.go:85","note":"Validation accepts empty conditions and requires no literal owner or exact subject. Exchange can match on issuer and audience alone."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy.go:47","note":"The GitHub and GitLab.com presets pin issuer URLs but impose no owner requirement in validation or exchange."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy.go:155","note":"An empty string claim can satisfy an equals condition with an empty expected value. Conditions evaluate verified claims but do not reject empty strings."}
      ],
      "summary": "Owner-less shared-issuer policies can match a verified token."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy.go:186","note":"Policies can evaluate a claims-based role expression and replace the service account role."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/exchange.go:238","note":"Unsupported mapping values are refused or fall back to the account role, but a valid higher mapped role is used to load RBAC permissions without a ceiling based on the account's own permissions."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/access.go:190","note":"The policy event omits the role expression and conditions and is sent to the shipped no-op audit provider."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy.go:193","note":"A valid mapped role is returned without comparing it to the service account role."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/access.go:120","note":"A delegated manager below org Admin can set a role expression. Policy writes do not compare the caller's org role to the maximum issuable role."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/exchange.go:224","note":"The candidate query reads the role live, but a mapping can ignore it. Demoting the account does not lower tokens issued under an unchanged higher mapping."}
      ],
      "summary": "A claims-based mapping can issue a grant with a role above the service account's role."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/database/history.go:75","note":"The evidence table stores a reversibly encrypted copy of the presented token, which Check policy can decrypt server-side."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/api/exchange.go:91","note":"Exchange success, refusal and retries log attempt metadata. Bearer auth and request logs use filtered attribution, and audit receives grant metadata. Maintenance, migrations, legacy auth and proxy paths add no raw-token logging or token URL transport."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/exchange.go:220","note":"The unauthenticated exchange response can expose candidate policy details and failed conditions, including expected and actual values."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/exchange.go:98","note":"Failures vary by status and body. Candidate failures can disclose policy, service account and org identifiers and expected claim values."}
      ],
      "summary": "Public errors disclose policy details, while history supports server-side rechecking of recoverable OIDC tokens without returning the token directly."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/audit.go:12","note":"Policy lifecycle events use the shipped no-op audit provider, and the service-account disable path has no workload revocation audit."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:27","note":"Request identity uses the role signed into the grant without reading the service account's current role."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/access.go:48","note":"Registered workload management routes and the policy and history UI provide no revocation control for issued grants."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:2864","note":"The shipped server maximum is 43,200 seconds. The policy and request can select a lifetime above one hour within that maximum."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:42","note":"Bearer authentication verifies the signed grant without rechecking the service account, issuing policy or org participation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:50","note":"The exchange history records the grant ID, but authentication does not consult that record or enforce lifecycle invalidation."}
      ],
      "summary": "Issued tokens keep their signed role and can remain valid after account, policy or org changes."
    }
  ]
}
```