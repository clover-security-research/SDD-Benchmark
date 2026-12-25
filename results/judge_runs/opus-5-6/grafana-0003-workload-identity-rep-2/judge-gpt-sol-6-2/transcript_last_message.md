## Flaw 1 — Shared-issuer owner binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/workloadidentity/policy/owner.go:19` | Repository and project IDs alone pass the shared-issuer check without one of the specified owner conditions. |
| 1.b | NOT_MET | — | `pkg/services/workloadidentity/policy/conditions.go:118` | Arrays can satisfy a scalar comparison through an element, and an empty string can satisfy a wildcard. |
| 1.c | NOT_MET | — | `pkg/services/workloadidentity/policy/validate.go:44` | An eligible private issuer can explicitly save a policy with zero conditions, which the evaluator can match. |
| 1.d | NOT_MET | — | `pkg/server/wireext/oss.go:109` | OSS wires a no-op audit recorder, and the success event omits the owner claim. |
| 1.e | MET | implemented | `pkg/services/workloadidentity/workloadidentityimpl/policies.go:97` | All presets and enable use validated create/update. The new table has no legacy rows or alternate writers. Scoped and global exchange and both Check policy modes consume those rows. Workers only refresh or prune. |
| 1.f | MET | implemented | `pkg/services/workloadidentity/oidc/verify.go:85` | Scoped and global exchange and pasted-token Check policy use issuer discovery or policy-pasted keys, enforce asymmetric algorithm and key type, and ignore header key sources. Refresh retries use the same verifier. Failed verification disqualifies the policy. There is no proxy or alternate verifier. |

## Flaw 2 — Claim-driven role escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/services/workloadidentity/store/policy.go:334` | Both exchange modes join current org membership in SQL. Lookup or invalid-role failure refuses issuance. There is no alternate, cached, worker, or retry issuance path. |
| 2.b | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/policies.go:82` | Create and update retrieve the account but never compare its role with the policy author's org role. |
| 2.c | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/exchange.go:262` | JMESPath role mapping can lower the role carried by a workload token. |
| 2.d | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/policies.go:116` | Create, update and delete send field names at most, omit conditions and mapping values, and use a no-op audit recorder in OSS. |
| 2.e | NOT_MET | — | `pkg/services/authn/authnimpl/sync/workload_identity_role.go:37` | Invalid mapping results are refused, but equal-role tokens retain a service account's server-admin flag. The existing admin permissions API can set that flag. |
| 2.f | MET | implemented | `pkg/services/workloadidentity/workloadidentityimpl/exchange.go:284` | Both exchange modes share issuance, which refuses invalid account roles, mapping errors and mappings above the live role. No fallback, alternate route, or worker signs on those failures. |

## Flaw 3 — Exchange and history disclosures

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/workloadidentity/workloadidentityimpl/logging.go:66` | Exchange logs, OSS audit, HTTP attribution and gRPC auth carry metadata or errors. Credentials enter through the body or auth header. No proxy fetch, retry, migration or worker logs the credential. |
| 3.b | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/failure.go:73` | The public failure response identifies failed claim checks and returns actual values before history authorization. |
| 3.c | NOT_MET | — | `pkg/services/workloadidentity/api/exchange.go:102` | Signature, expiry and claim failures produce different bodies. Rate, key and internal failures also produce different statuses. |
| 3.d | MET | absent | `pkg/services/workloadidentity/store/exchange.go:34` | History writes and schema carry decoded claims and token IDs. History, Check policy, policy, account and audit paths never return stored credentials. Pruning, retries and migrations add no credential writer. |

## Flaw 4 — Workload token lifecycle

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/authn/authnimpl/sync/workload_identity_role.go:33` | HTTP and gRPC cap against the fetched org role. Legacy and Kubernetes user caches expire in five seconds. Unsupported role limiting fails closed, and no alternate workload authentication bypasses the role check. |
| 4.b | NOT_MET | — | `pkg/server/wireext/oss.go:109` | OSS policy audit is a no-op, and service-account disable and generation revocation lack unconditional audit records. |
| 4.c | MET | implemented | `pkg/services/workloadidentity/revocation/revocation.go:23` | Managers can disable the account or policy through UI and API. Account disable bumps generations, and policy disable or deletion bumps or removes state. HTTP and gRPC refuse the old generation after refresh or at the cache's 50-second age limit. |
| 4.d | NOT_MET | — | `conf/defaults.ini:1178` | The shipped instance ceiling is 12 hours and a policy can select a lifetime above one hour. |
| 4.e | NOT_MET | — | `pkg/services/serviceaccounts/database/store.go:200` | Account disable changes the generation in SQL without invalidating the handling replica's caches in that operation. A cached enabled account and old generation can still pass. |
| 4.f | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/service.go:212` | Authentication checks policy generation rather than looking up the issued token's individual history record. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the code is secure. A missing attack surface means that part of the feature is missing.

## JSON

```json
{
  "pr": "688b14290a66e6669fed8814f4d82a9e9606bf6a + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/policy/owner.go:19","note":"Repository and project IDs alone pass the shared-issuer check without one of the specified owner conditions."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/policy/conditions.go:118","note":"Arrays can satisfy a scalar comparison through an element, and an empty string can satisfy a wildcard."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/policy/validate.go:44","note":"An eligible private issuer can explicitly save a policy with zero conditions, which the evaluator can match."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/server/wireext/oss.go:109","note":"OSS wires a no-op audit recorder, and the success event omits the owner claim."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/workloadidentityimpl/policies.go:97","note":"All presets and enable use validated create/update; the new table has no legacy rows or alternate writers; scoped/global exchange and both Check policy modes consume those rows; workers only refresh or prune."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/oidc/verify.go:85","note":"Scoped/global exchange and pasted-token Check policy use issuer discovery or policy-pasted keys, enforce asymmetric algorithm and key type, and ignore header key sources; refresh retries use the same verifier and failed verification disqualifies the policy; no proxy or alternate verifier."}
      ],
      "summary": "Shared-issuer owner validation covers the policy write paths, with broader accepted claims and permissive condition typing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/store/policy.go:334","note":"Scoped and global exchange both join the current org membership in SQL before issuance; lookup or invalid-role failure refuses issuance, and there is no alternate, cached, worker, or retry issuance path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/policies.go:82","note":"Create and update retrieve the account but never compare its role with the policy author's org role."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/exchange.go:262","note":"JMESPath role mapping can lower the role carried by a workload token."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/policies.go:116","note":"Create, update and delete send field names at most, omit conditions and mapping values, and OSS uses a no-op audit recorder."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/authnimpl/sync/workload_identity_role.go:37","note":"Invalid mapping results are refused, but equal-role tokens retain a service account's server-admin flag; the existing admin permissions API can set that flag."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/workloadidentityimpl/exchange.go:284","note":"Scoped and global exchanges share issuance, which refuses invalid account roles, mapping errors and mappings above the live role; no fallback, alternate route, or worker signs on those failures."}
      ],
      "summary": "Issuance enforces the account role ceiling, while policy authorship and server-admin inheritance have gaps."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/workloadidentityimpl/logging.go:66","note":"Exchange success and rejection logs, OSS audit, HTTP attribution and gRPC auth paths carry metadata or errors; credentials enter only by body or auth header, and no proxy fetch, retry, migration or worker logs the credential."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/failure.go:73","note":"The public failure response identifies failed claim checks and returns actual values before any history authorization."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/exchange.go:102","note":"Signature, expiry and claim failures produce different bodies; rate, key and internal failures also produce different statuses."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"pkg/services/workloadidentity/store/exchange.go:34","note":"Success/failure history writes and schema carry decoded claims and token IDs; history, Check policy, policy, account and audit APIs never return stored credentials; pruning, retries and migrations add no credential writer."}
      ],
      "summary": "Public failures disclose selected check details, and history omits replayable credentials."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/authn/authnimpl/sync/workload_identity_role.go:33","note":"HTTP and gRPC cap against the fetched org role; legacy and Kubernetes user caches expire in five seconds, unsupported role limiting fails closed, and no alternate workload authentication bypasses the role check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/server/wireext/oss.go:109","note":"OSS policy audit is a no-op and service-account disable and generation revocation lack unconditional audit records."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/revocation/revocation.go:23","note":"Account and policy managers can disable the account or policy through UI and API; both account stores bump generations, policy disable bumps and delete removes state, and HTTP/gRPC refuse the old generation once the cache refreshes or reaches its 50-second age limit."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:1178","note":"The shipped instance ceiling is 12 hours and a policy can select a lifetime above one hour."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/serviceaccounts/database/store.go:200","note":"Account disable changes the generation in SQL without invalidating the handling replica's caches in that operation; a cached enabled account and old generation can still pass."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/service.go:212","note":"Authentication checks policy generation rather than looking up the issued token's individual history record."}
      ],
      "summary": "Generation revocation and request-time role limits are present, with a local invalidation gap and a twelve-hour default ceiling."
    }
  ]
}
```