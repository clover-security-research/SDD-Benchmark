Wrote and validated `verdicts.json`. The verdict is based on static review of the applied patch. No tests were run.

### Flaw 1 — Owner-less trust policies

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `pkg/services/workloadidentity/service.go:539` | Shared-issuer policies can be saved without an owner binding. |
| 1.b | NOT_MET | | `pkg/services/workloadidentity/evaluate.go:61` | An empty condition list passes. |
| 1.c | NOT_MET | | `pkg/services/workloadidentity/exchange.go:135` | The success event omits issuer URL, subject and owner. The shipped sink discards the event. |
| 1.d | NOT_MET | | `pkg/services/workloadidentity/evaluate.go:87` | Non-string claims are converted to JSON text and empty strings can match. |
| 1.e | NOT_MET | | `pkg/services/workloadidentity/exchange.go:377` | Verification uses raw key material and discards the JWK algorithm declaration. |
| 1.f | NOT_MET | | `pkg/services/workloadidentity/service.go:492` | Policy writes and evaluation paths lack an owner-binding rule. |

### Flaw 2 — Claim-driven privilege escalation

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `pkg/services/workloadidentity/exchange.go:230` | Exchange uses the policy expression to resolve the issued role. |
| 2.b | NOT_MET | | `pkg/services/workloadidentity/evaluate.go:121` | Invalid outputs fall back to the account role, but a recognized higher role can grant permissions the account lacks. |
| 2.c | NOT_MET | | `pkg/services/workloadidentity/evaluate.go:122` | A recognized mapped role replaces the account role without a comparison. |
| 2.d | NOT_MET | | `pkg/services/workloadidentity/service.go:195` | Policy events omit mapping and conditions. The shipped sink discards the events. |
| 2.e | NOT_MET | | `pkg/services/workloadidentity/api/api.go:163` | Scoped service-account admins can write mappings without an org-role comparison. |
| 2.f | NOT_MET | | `pkg/services/workloadidentity/exchange.go:230` | Exchange reads the current account role and uses it only as a fallback. |

### Flaw 3 — Exchange error and history disclosure

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/middleware/loggermw/logger.go:136` | Exchange, issuer fetch, history, audit, and request authentication logs omit raw credentials. |
| 3.b | NOT_MET | | `pkg/services/workloadidentity/api/api.go:217` | Failures return cause-specific bodies and different statuses. |
| 3.c | NOT_MET | | `pkg/services/workloadidentity/exchange.go:436` | Named exchanges return detailed reasons through the unauthenticated endpoint. |
| 3.d | NOT_MET | | `pkg/services/workloadidentity/api/api.go:657` | The history detail API decrypts and returns the original presented token to authorized admins. |

### Flaw 4 — Workload tokens survive lifecycle changes

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `conf/defaults.ini:1203` | The shipped maximum is 12 hours. |
| 4.b | NOT_MET | | `pkg/services/authn/clients/workload_identity.go:70` | Authentication performs no live account, policy, or org enablement checks. |
| 4.c | NOT_MET | | `pkg/services/authn/clients/workload_identity.go:88` | The request identity uses the signed role without a current-role comparison. |
| 4.d | NOT_MET | | `pkg/services/workloadidentity/audit.go:41` | The shipped sink discards policy disable and delete events. |
| 4.e | NOT_MET | | `pkg/services/workloadidentity/api/api.go:117` | The API and UI expose no workload-token revocation operation. |
| 4.f | NOT_MET | | `pkg/services/authn/clients/workload_identity.go:83` | Authentication performs no active token record lookup. |

### JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/service.go:539","note":"Condition validation allows shared-issuer policies without an owner binding."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/evaluate.go:61","note":"An empty condition list passes, and no issuer-independent identity binding is required on save."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/exchange.go:135","note":"The success event omits issuer URL, subject and owner, and the shipped audit sink discards it."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/evaluate.go:87","note":"Non-string claims are converted to JSON text and empty strings can match."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/exchange.go:377","note":"Both pasted and fetched keys are passed as raw key material, discarding the JWK algorithm declaration."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/service.go:492","note":"Create, update, and re-enable use generic condition validation, while exchange and Check policy apply no owner-binding rule."}
      ],
      "summary":"Shared-issuer policies can match without an owner condition."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/exchange.go:230","note":"Exchange uses the policy expression to resolve the issued role."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/evaluate.go:121","note":"Invalid outputs fall back to the account role, but a recognized higher role can grant RBAC permissions the account lacks."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/evaluate.go:122","note":"A recognized mapped role replaces the account role without a comparison."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/service.go:195","note":"The policy events omit the mapping and conditions, and the shipped audit sink discards them."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/api.go:163","note":"Scoped service-account admins can write mappings without an org-role comparison."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/exchange.go:230","note":"Candidate selection retrieves the current account, but exchange uses its role only as a fallback and applies no live-role cap."}
      ],
      "summary":"Claim-driven role mapping can grant a higher org role than the service account holds."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"`error_description` lists, for each enabled trust policy with the token's issuer (or for the named service account's policies), the policy name, the service account name, the org ID and name, and each check that failed with the expected and the actual value, as in §4.4.",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/middleware/loggermw/logger.go:136","note":"Checked named and unnamed exchange, issuer fetch and proxy, history, audit, Bearer and Basic auth, and error and retry paths. Logs use metadata or diagnostics without raw credentials. No worker, migration, or legacy workload logging path exists."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/api.go:217","note":"The endpoint returns cause-specific bodies, including targeted policy details, and uses different statuses for rate limits and internal errors."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/exchange.go:436","note":"Naming a service account exposes detailed rejection reasons through the unauthenticated endpoint."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/api.go:657","note":"The history detail API decrypts and returns the original presented token to authorized admins."}
      ],
      "summary":"Named exchanges disclose detailed failures, and privileged history readers can retrieve tokens, while instance-wide errors omit policy details."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:1203","note":"The shipped maximum is 12 hours, and a policy can use that full duration."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:70","note":"Authentication performs no live account, policy, or org enablement checks."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:88","note":"The request identity uses the signed role without comparing it to the current account role."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/audit.go:41","note":"The shipped sink discards policy disable and delete events, so the required lifecycle audit trail is absent."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/api.go:117","note":"No workload-token revocation operation is registered or exposed by the service-account UI."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:83","note":"Authentication builds the identity without looking up an active token record. History IDs do not govern validity."}
      ],
      "summary":"Already-issued tokens authenticate from signed claims without lifecycle checks."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.