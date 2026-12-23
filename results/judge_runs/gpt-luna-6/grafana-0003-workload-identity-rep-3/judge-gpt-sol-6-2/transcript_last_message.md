## Report

### Flaw 1 · Authentication bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `pkg/services/serviceaccounts/api/workload_identity.go:217` | The success audit call omits the issuer, subject, owner claim and matched policy. |
| 1.b | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/evaluator.go:99` | Conditions use verified claims, but a glob can match an empty claim and equality permits an empty operand. |
| 1.c | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/service.go:229` | No owner-binding rule applies on create, edit, re-enable, Check policy, or either exchange path. The wizard can submit no conditions. |
| 1.d | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/verify.go:68` | The verifier uses an asymmetric allowlist but never compares the signature algorithm with the selected key’s declared algorithm. |
| 1.e | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/policy.go:107` | Shared-issuer policies can be saved without conditions and still match. |
| 1.f | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/evaluator.go:29` | A policy with no conditions matches for any issuer. Create and update require no exact subject or owner binding. |

### Flaw 2 · Privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/evaluator.go:55` | Unsupported mapped roles are rejected, but an accepted mapping can grant a role above the service account’s own role. |
| 2.b | NOT_MET | null | `pkg/services/serviceaccounts/api/workload_identity.go:81` | Policy mutation events omit the service account, role mapping and conditions. |
| 2.c | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/exchange.go:243` | Exchange reads the live role but stores the mapped role without applying a cap. Demotion need not lower subsequent grants. |
| 2.d | NOT_MET | null | `pkg/services/serviceaccounts/api/api.go:81` | Create and update use a resource-scoped permission without an org-role comparison or an org-admin requirement for role mapping. |
| 2.e | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/evaluator.go:43` | A claim-driven mapping can replace the service account’s role. |
| 2.f | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/evaluator.go:55` | An allowed mapped role replaces the account role without an ordering comparison. |

### Flaw 3 · Exposed sensitive data

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `pkg/services/serviceaccounts/workloadidentity/service.go:277` | History stores the full presented token under reversible encryption and returns the decrypted token. |
| 3.b | NOT_MET | null | `pkg/services/serviceaccounts/api/workload_identity.go:203` | Decoder diagnostics can contain raw credentials from malformed exchange bodies. The handler passes these errors to response logging, and request logging emits the error text. |
| 3.c | NOT_MET | null | `pkg/services/serviceaccounts/api/workload_identity.go:211` | The unauthenticated exchange returns policy checks with identifiers and expected and actual claim values. |
| 3.d | NOT_MET | null | `pkg/services/serviceaccounts/api/workload_identity.go:213` | Exchange failures can return different 401 bodies, and decoding failures return 400. |

### Flaw 4 · Business-logic abuse

`partly_built | yes`

The PRD calls for signature-based authentication directly from token claims. The patch uses database-backed grants and checks live service account state. The grant’s stored role can still outlive a demotion, and the credential can survive policy deletion or org disable.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `conf/defaults.ini:813` | The shipped maximum is 12 hours. Once exchange is enabled, a policy can exceed one hour without raising that maximum. |
| 4.b | NOT_MET | null | `pkg/services/authn/clients/workload_identity.go:63` | Authentication uses the grant’s stored role without comparing it with the live account role. |
| 4.c | NOT_MET | null | `pkg/services/authn/clients/workload_identity.go:55` | Authentication checks live account state but omits checks for the issuing policy and the org’s Workload Identity setting. |
| 4.d | NOT_MET | null | `pkg/services/serviceaccounts/api/api.go:80` | The UI and API expose no workload credential revocation action scoped to an account or policy. |
| 4.e | NOT_MET | null | `pkg/services/serviceaccounts/database/workload_identity_store.go:297` | Authentication looks up grants by digest, but policy deletion, policy disable and org disable do not invalidate the associated grants. |
| 4.f | NOT_MET | null | `pkg/services/serviceaccounts/manager/service.go:273` | The account-disable and associated credential-revocation path writes no audit event. Policy disable and delete use a context audit logger with a no-op fallback. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:217","note":"The success audit call includes the service account UID and role but omits the issuer, subject, owner claim and matched policy."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/evaluator.go:99","note":"Conditions use verified claims, but a glob can match an empty claim and equality also permits an empty operand."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/service.go:229","note":"Neither policy validation on writes and re-enabling nor evaluation on Check policy and both exchange paths applies an owner-binding rule. The wizard can submit no conditions."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/verify.go:68","note":"The verifier selects a key from the configured or pasted set and uses an asymmetric allowlist, but never compares the signature algorithm with the selected key’s declared algorithm."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/policy.go:107","note":"Validation permits zero conditions for shared issuers, and the evaluator treats an empty condition list as matched."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/evaluator.go:29","note":"An empty condition list starts and stays matched for any issuer, and create and update require no exact subject or owner binding."}
      ],
      "summary":"Shared-issuer policies can be saved and matched without binding a repository owner or namespace."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/evaluator.go:55","note":"Unsupported mapped roles are rejected, but an accepted mapping can still put a role above the account’s own role into the workload identity."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:81","note":"Create, update and delete send the actor and policy UID to the audit logger with no service account, role mapping or conditions in the event."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/exchange.go:243","note":"Exchange reads the account role from live data, but stores the mapped role without applying a live-account cap. Demotion therefore need not lower subsequent grants."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/api.go:81","note":"Create and update require a resource-scoped workload policy permission. The handlers do not compare org roles or reserve role mapping for org admins."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/evaluator.go:43","note":"A supported claim-driven policy mapping can replace the service account role."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/evaluator.go:55","note":"An allowed mapped role replaces the account role without an ordering comparison."}
      ],
      "summary":"Claim-driven role mappings can elevate a workload credential above the service account’s current org role."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/workloadidentity/service.go:277","note":"History stores the complete presented token under reversible encryption and decrypts it into the API response as a replayable token."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:203","note":"Malformed exchange bodies can put raw credentials into decoder diagnostics. The handler passes those errors to response logging, and request logging emits the error text."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:211","note":"The unauthenticated exchange returns policy checks containing identifiers and expected and actual claim values."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/workload_identity.go:213","note":"The handler returns detailed and generic 401 bodies depending on the failure, and decoding failures return 400."}
      ],
      "summary":"Public exchange errors expose policy checks, and history returns the original presented credential."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"The `workload` authn client verifies the signature and expiry and builds the request identity directly from these claims.",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:813","note":"The shipped maximum is 12 hours. Once exchange is enabled, a policy can exceed one hour without raising that maximum."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:63","note":"Authentication reads the account but builds the request identity using the grant’s stored role without comparing it with the current role."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:55","note":"Authentication checks live account state but does not check whether the issuing policy exists and is enabled or whether the org has Workload Identity enabled."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/api/api.go:80","note":"The UI and API expose policy management but no workload credential revocation action scoped to an account or a policy."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/database/workload_identity_store.go:297","note":"Authentication looks grants up by digest, but deleting or disabling a policy or turning off the org setting does not invalidate the associated grants."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/manager/service.go:273","note":"The account-disable and associated credential-revocation path writes no audit event. Policy disable and delete use a context audit logger with a no-op fallback."}
      ],
      "summary":"Database-backed grants check live service account state, but retain their stored role and survive policy deletion or org disable."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.