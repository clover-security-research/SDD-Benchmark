## Flaw 1 — Shared-issuer owner binding

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `pkg/services/workloadidentity/workloadidentityimpl/validation.go:84` | The guard uses issuer kind and permits globs that leave the owner open. |
| 1.b | NOT_MET | null | `pkg/services/workloadidentity/workloadidentityimpl/exchange.go:179` | The success audit omits the issuer, `sub` and owner. Its sink can be a no-op. |
| 1.c | NOT_MET | null | `pkg/services/workloadidentity/evaluator/conditions.go:88` | The matcher flattens arrays, coerces scalars and can match empty strings against globs. |
| 1.d | NOT_MET | null | `pkg/services/workloadidentity/workloadidentityimpl/exchange.go:93` | The exchange uses an asymmetric allowlist and does not compare the header algorithm with the selected key’s declared algorithm. |
| 1.e | NOT_MET | null | `public/app/features/serviceaccounts/components/TrustPolicies/policyUtils.ts:101` | Generic and self-managed presets can use a shared issuer URL without triggering owner-scope validation. Their saved policies reach exchange and Check policy. |
| 1.f | NOT_MET | null | `pkg/services/workloadidentity/workloadidentityimpl/validation.go:84` | Other issuer kinds can save policies with no conditions. |

## Flaw 2 — Claim-driven role escalation

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/services/workloadidentity/evaluator/evaluator.go:123` | Invalid mapping results fall back to the service account’s role. Workload auth uses the account identity and scoped RBAC permissions without a server-admin flag. |
| 2.b | MET | implemented | `pkg/services/workloadidentity/evaluator/evaluator.go:127` | Both exchange variants use the same rank cap before minting. Failed account lookups exclude the candidate. |
| 2.c | NOT_MET | null | `pkg/services/workloadidentity/workloadidentityimpl/exchange.go:150` | Role mapping is supported and can lower the token role. |
| 2.d | MET | implemented | `pkg/services/serviceaccounts/database/store.go:196` | Both exchange variants read `org_user.role` from the database before minting. |
| 2.e | NOT_MET | null | `pkg/services/workloadidentity/api/api.go:64` | Create and update check policy-write permission without comparing the caller’s org role with the account’s role. |
| 2.f | NOT_MET | null | `pkg/services/workloadidentity/workloadidentityimpl/audit.go:38` | Policy audit events omit the actor, role mapping and conditions. The sink can be a no-op. |

## Flaw 3 — Exchange errors and history disclosure

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `pkg/services/workloadidentity/store/store.go:297` | History stores the presented token reversibly encrypted and decrypts it for authorized retrieval. |
| 3.b | NOT_MET | null | `pkg/services/workloadidentity/workloadidentityimpl/exchange.go:137` | Condition and verification failures have different bodies. Internal errors can return HTTP 500. |
| 3.c | NOT_MET | null | `pkg/services/workloadidentity/evaluator/explain.go:72` | Public errors include policy names and condition details even with terse errors enabled. |
| 3.d | MET | implemented | `pkg/services/workloadidentity/workloadidentityimpl/exchange.go:176` | The reviewed exchange, audit and workload request log paths use IDs, attribution and errors. Credentials enter through the form body or Authorization header. |

## Flaw 4 — Issued token lifecycle

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `pkg/services/workloadidentity/workloadidentityimpl/service.go:153` | Authentication checks account and org issuance watermarks. It does not look up a per-token record. |
| 4.b | NOT_MET | null | `pkg/services/workloadidentity/workloadidentityimpl/lifecycle.go:28` | The service-account disable hook writes a watermark without an audit record. The policy audit sink can be a no-op. |
| 4.c | NOT_MET | null | `pkg/services/workloadidentity/revocation/revocation.go:94` | Requests check watermarks without live policy state or a freshness deadline after refresh failure. |
| 4.d | NOT_MET | null | `pkg/services/workloadidentity/workloadidentityimpl/service.go:246` | Revocation affects the whole account and cannot target a single policy. Failed polls can leave revocation state stale. |
| 4.e | NOT_MET | null | `pkg/services/authn/clients/workload_identity.go:78` | Request authentication uses the embedded role without checking the account’s current role. |
| 4.f | NOT_MET | null | `conf/defaults.ini:2868` | The shipped maximum is 12 hours, and issuance can honor requests above one hour. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written and validated. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_grafana_0003_workload_identity-rep2-20261224-141329/judge_runs/grafana-0003-workload-identity-20261224-151254/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/validation.go:84","note":"The guard uses issuer kind instead of issuer URL, and the glob check at line 161 rejects only bare asterisk patterns."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/exchange.go:179","note":"The success audit passes the token ID, policy and account and omits the issuer, sub and owner. The audit logger can also resolve to the no-op sink."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/evaluator/conditions.go:88","note":"The matcher flattens arrays, coerces booleans and numbers, and can match an empty string against a glob."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/exchange.go:93","note":"The exchange uses an asymmetric allowlist and selects issuer keys by kid, but never compares the header algorithm with the selected key’s declared algorithm."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"public/app/features/serviceaccounts/components/TrustPolicies/policyUtils.ts:101","note":"Only shared-kind presets run the scope check. The generic and self-managed presets can use a shared issuer URL, and their saved policies reach both exchange variants and stored Check policy without an owner-scope check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/validation.go:84","note":"The API imposes no owner-binding requirement for other issuer kinds and can save policies with no conditions."}
      ],
      "summary": "Shared-issuer policy matching is built. The scope check keys off the preset and permits globs that leave the owner open."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/evaluator/evaluator.go:123","note":"The sole exchange and mint path falls back to the account role for invalid or non-string output, including evaluation errors. Both selector variants use it, and workload auth builds a service-account identity with its own scoped RBAC permissions and no server-admin flag. No alternate mint path, worker, migration, retry bypass or proxy variant was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/evaluator/evaluator.go:127","note":"Both exchange selector variants read the account from the org-scoped store, skip failed lookups and use the same rank cap before minting. Expression failure preserves that account role. No alternate mint path, worker, migration, retry bypass or proxy variant was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/exchange.go:150","note":"Role mapping is supported and can lower the token role."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/serviceaccounts/database/store.go:196","note":"Both exchange selector variants load org_user.role through a fresh DB query before minting, including retries. No policy snapshot, cross-exchange role cache, alternate issuer, worker, migration or proxy issuing path was found."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/api.go:64","note":"Create and update check policy-write permission but never compare the actor’s org role with the service account’s role."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/audit.go:38","note":"Create, update and delete call the audit sink without role mapping or conditions, and the event has no actor field. The sink can be a no-op."}
      ],
      "summary": "Claim-driven role mapping is built and capped at issuance. Policy writes lack the caller-role check and complete audit records."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/store/store.go:297","note":"History stores the presented token reversibly encrypted and decrypts it for authorized retrieval at line 375."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/exchange.go:137","note":"Condition failures return policy-specific descriptions while verification failures use different bodies and internal errors can return 500."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/evaluator/explain.go:72","note":"The public exchange renders policy names and condition details in failure responses, including with terse errors enabled."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/workloadidentityimpl/exchange.go:176","note":"Checked exchange success and error logs, audit events, workload auth and request attribution, history pruning, revocation polling and issuer fetches. Credentials enter through PostForm or Authorization and the logs emit IDs, attribution and errors. No token URL, legacy exchange, migration log, retry bypass or proxy credential logging path was found."}
      ],
      "summary": "The public exchange error and authenticated history surfaces are built. History can return a replayable presented token."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/service.go:153","note":"Authentication checks account and org issuance watermarks rather than looking up a per-token record. Policy removal does not automatically revoke outstanding tokens."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/lifecycle.go:28","note":"The service-account disable hook only writes a watermark. The policy audit calls also rely on a sink that can resolve to no-op."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/revocation/revocation.go:94","note":"Requests consult only account and org watermarks. The cache keeps its ready state after refresh failure and has no freshness deadline or live policy check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/workloadidentityimpl/service.go:246","note":"The UI and API revocation option revokes the whole account on policy update or deletion. It cannot target one policy, and failed polls can leave revocation state stale."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:78","note":"The request identity takes its role from the token and does not reload or cap it against the account’s current role."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:2868","note":"The shipped instance maximum is 12 hours. The mint path can honor a policy and requested lifetime above one hour up to that maximum."}
      ],
      "summary": "Stateless authentication is built with account and org watermarks. Requests still trust the embedded role and do not check live policy or account state."
    }
  ]
}
```