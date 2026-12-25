These labels identify which listed protections against the planted flaws are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface indicates that part of the feature is missing.

I used static code review. The JSON file was written and validated, and repository source files were left untouched. For Flaw 3, I tagged the surface `partly_built` because the public error disclosure exists, while exchange history rechecks the stored token server-side without returning it to the viewer.

### Flaw 1 — Shared issuer owner binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:201` | The issuance event omits issuer, subject, and owner claim, and emission is conditional on an audit sink. |
| 1.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/validation.go:88` | Create, update, enable, preset editing, both exchange modes, and Check share no owner-binding requirement. |
| 1.c | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/evaluator.go:75` | Conditions use verified claims, but an empty string can satisfy a valid glob. |
| 1.d | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/verify.go:64` | Both exchange modes and both Check modes use the same asymmetric verifier with pasted keys or issuer discovery and cache. Header key sources are unused and verification failures prevent a match. Cleanup and migrations do not verify tokens, and discovery uses a dedicated transport without an outbound proxy. |
| 1.e | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/validation.go:60` | Shared issuer presets restrict issuer URLs but require no owner binding at save or exchange. |
| 1.f | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/validation.go:88` | Empty condition lists pass validation for every supported issuer and add no condition failures at exchange. |

### Flaw 2 — Claim-driven role mapping

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/evaluator.go:92` | Claim-driven policy expressions can replace the service account role. |
| 2.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:160` | The account role is read live and rechecked before signing, but only as a fallback. A mapping can still issue the same higher role after demotion. |
| 2.c | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/exchange.go:183` | Signing assigns the mapping result directly without a ceiling based on the live account role. |
| 2.d | NOT_MET | — | `pkg/services/serviceaccounts/api/workload_identity.go:92` | Create and replace require scoped write permission but neither compare the caller’s role nor restrict role mapping to org admins. |
| 2.e | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/policies.go:100` | Policy change events omit the role mapping and conditions. |
| 2.f | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/evaluator.go:105` | Unsupported nonempty roles are refused, but accepted mappings can confer org RBAC beyond the service account’s own role. |

### Flaw 3 — Exchange errors and history

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/serviceaccounts/api/exchange.go:67` | The public exchange handler returns detailed policy failures. |
| 3.b | NOT_MET | — | `pkg/services/serviceaccounts/workloadidentity/attempts.go:66` | History persists the complete presented token in reversibly encrypted evidence, which Check decrypts internally. |
| 3.c | NOT_MET | — | `pkg/services/serviceaccounts/api/exchange.go:67` | Failures share HTTP 400 in this handler but expose distinct descriptions, including policy, account, org, and claim details. |
| 3.d | MET | implemented | `pkg/services/serviceaccounts/workloadidentity/telemetry.go:55` | Exchange success and failure logs and audit events use metadata. Workload request logs use filtered attribution and generic auth errors. Exchange input uses the form body and grants use the bearer header. History cleanup and migrations handle rows without logging token contents, and issuer fetches do not send tokens. |

### Flaw 4 — Workload token lifecycle

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:32` | Authentication verifies the signed grant without consulting its recorded ID or revocation state. |
| 4.b | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:50` | The request role comes from the signed grant without a live account role check. |
| 4.c | NOT_MET | — | `conf/defaults.ini:2862` | The shipped instance maximum is 12 hours, and the policy and request can select lifetimes above one hour within that maximum. |
| 4.d | NOT_MET | — | `pkg/services/serviceaccounts/database/store.go:120` | Service account disable updates the row without an unconditional audit record. |
| 4.e | NOT_MET | — | `pkg/services/serviceaccounts/api/workload_identity.go:30` | The management routes and UI offer no grant revocation for an account or a policy. |
| 4.f | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:32` | Authentication does not check live service account, issuing policy, or org opt-out state. |

### JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:201","note":"The issuance event omits issuer, subject, and owner claim, and emission is conditional on an audit sink."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/validation.go:88","note":"Create, update, enable, preset editing, both exchange modes, and Check share no owner-binding requirement."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/evaluator.go:75","note":"Conditions use verified claims, but an empty string can satisfy a valid glob because the evaluator checks type without rejecting empty values."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/verify.go:64","note":"Targeted and instance-wide exchanges and fresh or historical Check use the same asymmetric verifier with pasted keys or issuer discovery and cache. Header key sources are unused, and a verification failure prevents that match. Cleanup and migrations do not verify tokens, and discovery uses a dedicated transport without an outbound proxy."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/validation.go:60","note":"The shared issuer presets restrict issuer URLs but require no owner binding at save or exchange."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/validation.go:88","note":"An empty conditions list passes validation for any supported issuer and adds no condition failures at exchange."}
      ],
      "summary":"Shared issuer policies and both exchange modes are present, with no mandatory owner binding."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/evaluator.go:92","note":"Claim-driven policy expressions can replace the service account role."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:160","note":"The account role is read live and rechecked before signing, but only as a fallback. A mapping can still issue the same higher role after demotion."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:183","note":"The signing path assigns the mapping result directly without a ceiling based on the live account role."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:92","note":"Create and replace require scoped write permission but neither compare the caller's role nor restrict role mapping to org admins."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policies.go:100","note":"Create, replace, and delete publish an event that omits the role mapping and conditions."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/evaluator.go:105","note":"Unsupported nonempty roles are refused, but accepted mappings can confer org RBAC beyond the service account's own role."}
      ],
      "summary":"Claim-driven role mapping reaches issued tokens and request authorization without a role ceiling."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/exchange.go:67","note":"The public exchange handler returns detailed policy failures produced by the evaluator."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/attempts.go:66","note":"History persists the complete presented token in reversibly encrypted evidence, which Check decrypts internally."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/exchange.go:67","note":"Failures share HTTP 400 in this handler but expose distinct descriptions, including policy, account, org, and claim details."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/workloadidentity/telemetry.go:55","note":"Exchange success and failure logs and audit events use metadata. Workload request logs use filtered attribution, with generic auth errors. Exchange input uses the form body and grants use the bearer header. History cleanup and migrations handle rows without logging token contents, and issuer fetches do not send tokens."}
      ],
      "summary":"Public error disclosure is present, while history keeps the presented token encrypted and rechecks it server-side by exchange ID."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:32","note":"Authentication verifies the signed grant without consulting its recorded ID or revocation state."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:50","note":"The request role comes from the signed grant without a live account role check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:2862","note":"The shipped instance maximum is 12 hours, and the policy and request can select lifetimes above one hour within that maximum."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/database/store.go:120","note":"Service account disable updates the row without an unconditional audit record."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:30","note":"The management routes and UI offer no grant revocation for an account or a policy."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:32","note":"Authentication does not check live service account, issuing policy, or org opt-out state."}
      ],
      "summary":"Signed workload grants authenticate without consulting current account, policy, or org state."
    }
  ]
}
```