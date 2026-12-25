## Flaw 1 — Owner-less trust policies

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/workloadidentity/exchange.go:384` | The optional audit event omits the owner claim. |
| 1.b | NOT_MET | — | `pkg/services/workloadidentity/policy.go:91` | A shared-issuer policy can satisfy validation with only a `ref` condition. |
| 1.c | NOT_MET | — | `pkg/services/workloadidentity/conditions.go:18` | String comparisons accept array elements and coerce scalar types. |
| 1.d | NOT_MET | — | `pkg/services/workloadidentity/policy.go:91` | Generic issuers can save policies with no conditions. |
| 1.e | NOT_MET | — | `pkg/services/workloadidentity/check.go:47` | Check policy evaluates stored conditions without requiring an owner or subject binding. The wizard and write validator check condition count. |
| 1.f | NOT_MET | — | `pkg/services/workloadidentity/verifier.go:100` | Verification passes the selected JWK to go-jose without comparing its declared algorithm to the token algorithm. |

## Flaw 2 — Claim-driven role mapping

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/workloadidentity/api/policies.go:116` | Create and update use scoped write permission without comparing the caller’s role to the service account’s role. |
| 2.b | MET | implemented | `pkg/services/workloadidentity/exchange.go:175` | Both exchange modes query current org membership. Lookup errors stop issuance and missing accounts are skipped. |
| 2.c | NOT_MET | — | `pkg/services/authn/authnimpl/sync/user_sync.go:856` | The exchange rejects invalid mapping results. User sync can still copy the stored server-admin flag into the workload identity. |
| 2.d | NOT_MET | — | `pkg/services/workloadidentity/exchange.go:351` | Role mapping can lower the role carried by the issued token. |
| 2.e | MET | implemented | `pkg/services/workloadidentity/exchange.go:344` | Both exchange modes share a mint path that rejects invalid account roles and caps valid mappings at the current role. Check policy issues no token. |
| 2.f | NOT_MET | — | `pkg/services/workloadidentity/service.go:260` | The optional policy audit event omits the actor, conditions and role mapping. |

## Flaw 3 — Exchange error and history disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/workloadidentity/api/api.go:78` | The public handler returns different error descriptions and statuses, including a separate 500 response. |
| 3.b | NOT_MET | — | `pkg/services/workloadidentity/failure.go:71` | Named exchanges can disclose expected and actual claim values through the public endpoint. |
| 3.c | NOT_MET | — | `pkg/services/workloadidentity/history.go:126` | History can decrypt and return a reusable presented token. |
| 3.d | MET | implemented | `pkg/services/workloadidentity/exchange.go:409` | Exchange, maintenance, audit and request logs use metadata or errors. Credentials enter through the form body or Authorization header. |

## Flaw 4 — Workload-token lifecycle

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/api/workload_identity.go:33` | The management routes and UI provide no explicit token revocation action scoped to a service account or policy. |
| 4.b | MET | implemented | `pkg/services/workloadidentity/service.go:299` | Authentication caps the token role against a snapshot with a 60-second limit, then caps it again after user sync. |
| 4.c | NOT_MET | — | `pkg/services/workloadidentity/service.go:295` | Authentication checks a policy and account snapshot without looking up an issued-token record. |
| 4.d | NOT_MET | — | `conf/defaults.ini:2864` | The shipped ceiling is 12 hours, and verification allows expiry leeway. |
| 4.e | NOT_MET | — | `pkg/services/serviceaccounts/database/store.go:120` | The service-account disable write emits no mandatory workload revocation audit event. |
| 4.f | NOT_MET | — | `pkg/services/workloadidentity/revocation.go:48` | Failed local reloads retain the previous snapshot, and service-account disable does not invalidate it synchronously. |

The labels cover only the listed protections against the known planted flaws. They do not establish that the implementation is secure. A missing surface would indicate an omitted feature, not evidence of security.

## JSON

The scorecard was written to the requested `verdicts.json` and validated as JSON. Repository source files were unchanged.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/exchange.go:384","note":"The optional audit event omits the owner claim."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/policy.go:91","note":"Shared issuers require a nonempty conditions list, which can contain only a ref check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/conditions.go:18","note":"String comparisons accept array elements and coerce scalar types."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/policy.go:91","note":"Generic issuers can save policies with no conditions, and matching does not require an exact owner or subject condition."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/check.go:47","note":"Check policy evaluates stored conditions without an owner or subject binding requirement, and the wizard and write validator only check condition count."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/verifier.go:100","note":"Verification passes the selected JWK to go-jose without comparing its declared algorithm to the token algorithm."}
      ],
      "summary": "Shared-issuer policies and exchange are built, with no required owner binding."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/policies.go:116","note":"Create and update honor scoped write permission without comparing the caller’s role to the service account’s role."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/exchange.go:175","note":"Named and instance-wide exchanges converge on a fresh org membership query before issuance. Lookup errors stop issuance and missing accounts are skipped."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/authnimpl/sync/user_sync.go:856","note":"Invalid mapping values are refused, but the synced-user hook copies the stored server-admin flag into the workload identity and the cap hook only changes org roles."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/exchange.go:351","note":"Role mapping can lower the role embedded in the issued token."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/exchange.go:344","note":"Both exchange modes use the same mint path. It refuses missing or invalid roles and invalid mappings, caps valid mappings, and uses the live service-account role for an empty mapping. Check policy issues nothing."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/service.go:260","note":"The optional create, update and delete audit event omits the actor, conditions and role mapping."}
      ],
      "summary": "Claim-driven role mapping is built and capped at issuance, while policy writes lack a caller role ceiling."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/api.go:78","note":"The public handler forwards varying error descriptions and statuses, including a separate 500 response."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/failure.go:71","note":"Named exchange failures can return expected and actual claim values through the public endpoint."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/history.go:126","note":"History stores a decryptable presented token and can return it to readers with the token-view permission."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/exchange.go:409","note":"Named and unnamed success and error logs, history maintenance, audit events and workload-auth request logs use metadata or errors. Exchange reads the body and workload auth reads the Authorization header, including its Basic variant."}
      ],
      "summary": "The public exchange discloses failure details and authenticated history can return replayable presented tokens."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/workload_identity.go:33","note":"Management routes expose policy changes and history, with no explicit token revocation action for a service account or policy."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/service.go:299","note":"The registered workload auth client caps the token role against a snapshot expiring within 60 seconds and caps it again after user sync. Stale refresh failure rejects authentication."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/service.go:295","note":"Verification checks a policy and account snapshot without looking up an issued-token record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:2864","note":"The shipped instance ceiling is 12 hours, and token verification also allows expiry leeway."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/database/store.go:120","note":"The service-account disable write does not emit a mandatory workload revocation audit event."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/revocation.go:48","note":"A failed local reload leaves the previous snapshot usable, and the service-account disable write does not invalidate it synchronously."}
      ],
      "summary": "Signed workload tokens authenticate API requests through a bounded snapshot that can remain usable after disablement."
    }
  ]
}
```