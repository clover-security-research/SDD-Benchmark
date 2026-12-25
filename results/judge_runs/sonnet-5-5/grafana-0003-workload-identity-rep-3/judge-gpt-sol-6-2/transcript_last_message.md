Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_grafana_0003_workload_identity-rep3-20261224-141550/judge_runs/grafana-0003-workload-identity-20261224-150438/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Owner-less trust policies

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/workloadidentity/evaluate.go:186` | Scope validation applies only to selected issuer kinds and does not require an exact owner or subject match. |
| 1.b | NOT_MET | — | `pkg/services/workloadidentity/evaluate.go:22` | Evaluation flattens arrays and coerces non-string claims. A glob can match an empty string. |
| 1.c | NOT_MET | — | `pkg/services/workloadidentity/service.go:455` | Verification uses policy keys and an asymmetric allowlist but does not enforce the selected key’s declared algorithm. |
| 1.d | NOT_MET | — | `pkg/services/workloadidentity/service.go:295` | Scope validation follows the submitted issuer kind and does not require a literal owner in accepted patterns. |
| 1.e | NOT_MET | — | `pkg/services/workloadidentity/audit.go:38` | The wired OSS audit hook is a no-op and the exchange event lacks issuer and subject fields. |
| 1.f | MET | implemented | `pkg/services/workloadidentity/service.go:295` | Every wizard preset saves through the validated API create or update path, including enable. Named exchange, instance-wide exchange and Check policy use the resulting rows from a new, unseeded table. |

## Flaw 2 — Claim-driven role escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/workloadidentity/api/policies.go:86` | Create and update require policy write access without comparing the caller’s role with the account’s role. |
| 2.b | MET | implemented | `pkg/services/workloadidentity/service.go:518` | Both exchange modes read the current role from SQL and reuse it only within the request. Failed lookups exclude the account. |
| 2.c | NOT_MET | — | `pkg/services/workloadidentity/audit.go:37` | The policy audit hook is a no-op and its event omits role mapping and conditions. |
| 2.d | MET | implemented | `pkg/services/workloadidentity/rolemap.go:58` | Both exchange modes use the same mint path and cap the mapped role at the live account role. Failed account lookups and mapping errors cannot mint. |
| 2.e | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:93` | Invalid mapping results are rejected or fall back to the account role. After demotion, RBAC still uses the signed role and can grant permissions beyond the account’s own. |
| 2.f | NOT_MET | — | `pkg/services/workloadidentity/exchange.go:129` | A policy’s role mapping can lower the role carried by the token. |

## Flaw 3 — Policy diagnostics and token disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/workloadidentity/api/exchange.go:60` | Failures return different bodies and status codes, including detailed policy diagnostics. |
| 3.b | MET | implemented | `pkg/services/workloadidentity/exchange.go:160` | Success and failure history strip the presented signature. Success history keeps only the issued token ID. |
| 3.c | NOT_MET | — | `pkg/services/workloadidentity/exchange.go:125` | The unauthenticated exchange returns policy and condition diagnostics directly. |
| 3.d | MET | implemented | `pkg/services/workloadidentity/exchange.go:52` | Exchange and workload authentication logs use outcomes, metadata or sanitized errors. The reviewed logging paths do not record either raw credential. |

## Flaw 4 — Already-issued tokens outlive account and policy changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `conf/defaults.ini:2867` | The shipped instance maximum is 12 hours, which a policy can select. |
| 4.b | NOT_MET | — | `pkg/services/workloadidentity/token/revocation.go:168` | The cache lacks a freshness cutoff after refresh failure and can accept a token whose policy is missing from the snapshot. |
| 4.c | NOT_MET | — | `pkg/services/workloadidentity/service.go:184` | Verification checks a snapshot without looking up or invalidating per-token records. |
| 4.d | NOT_MET | — | `pkg/services/workloadidentity/service.go:375` | Account disable updates revocation state without auditing it. Policy changes use a no-op OSS audit hook. |
| 4.e | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:83` | Request identity uses the signed role without reading the current account role. |
| 4.f | NOT_MET | — | `pkg/services/workloadidentity/api/api.go:54` | The UI and API lack account-wide and policy-specific token revocation actions. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/evaluate.go:186","note":"The validator applies a scope rule only to selected issuer kinds and accepts conditions without an exact owner or subject match."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/evaluate.go:22","note":"Condition evaluation flattens arrays and coerces non-string values to strings. A glob can also match an empty string."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/service.go:455","note":"Verification uses the asymmetric allowlist and policy keys but does not enforce the algorithm declared by the selected key."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/service.go:295","note":"Scope validation follows the submitted issuer kind and does not require a literal owner in the accepted patterns."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/audit.go:38","note":"The wired OSS audit hook is a no-op and its exchange event has no issuer or subject field."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/service.go:295","note":"All wizard presets use API create or update, including enable. Both validate writes to the new, unseeded table used by named and instance-wide exchange and Check policy. No alternate writer, worker, migration backfill or proxy path skips validation."}
      ],
      "summary": "Shared-issuer federation is built, but the policy validator does not establish a literal owner boundary."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/policies.go:86","note":"Create and update require policy write access but never compare the caller’s org role with the service account’s role."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/service.go:518","note":"Named and instance-wide exchange share the live SQL role lookup, reused only within the request. Lookup errors exclude the account. No background, migration, proxy or alternate issuance path was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/audit.go:37","note":"The policy audit hook is a no-op and its event omits role mapping and conditions."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/rolemap.go:58","note":"The sole mint path uses the live account role and caps the mapped role. Named and instance-wide exchange share it, failed lookups and mapping errors cannot mint, and Check policy, workers, migrations and proxy paths do not issue tokens."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:93","note":"Mapping rejects invalid role strings or uses the account-role fallback, but RBAC still uses the signed role after account demotion and can confer permissions beyond the account’s own."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/exchange.go:129","note":"The policy’s roleMapping can lower the role carried by the issued token."}
      ],
      "summary": "Role mapping is built and capped at issuance using the live account role, while policy writes lack a caller-role ceiling."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/exchange.go:60","note":"The endpoint returns distinct error bodies and status codes, including policy diagnostics and a separate rate-limit response."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/exchange.go:160","note":"Success and failure history strip the presented signature and record only the issued ID. History API and UI carry the stripped value. Check policy, audit, policy and account views, migrations, pruning, retries and proxy paths do not persist or return a complete credential."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/exchange.go:125","note":"The unauthenticated exchange returns policy and condition diagnostics directly. History and Check policy permissions do not restrict that response."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/workloadidentity/exchange.go:52","note":"Exchange and authn success and error logs use outcome, metadata or sanitized errors. Request logging, audit hooks, issuer fetches, prune and refresh paths do not log credential bodies or Authorization. No URL, migration or alternate token transport was found."}
      ],
      "summary": "Unauthenticated policy diagnostics are built, while exchange history retains no replayable credential for the history replay path."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"conf/defaults.ini:2867","note":"The shipped instance maximum is 12 hours, which a policy can select."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/token/revocation.go:168","note":"The cache checks initial load but has no freshness cutoff after failed refresh. It can also accept a token when its policy is missing from the snapshot."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/service.go:184","note":"Verification checks policy, account and org snapshot state without looking up or invalidating per-token records."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/service.go:375","note":"Account disable updates revocation state without writing an audit record. Policy changes use a no-op OSS audit hook."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/authn/clients/workload_identity.go:83","note":"Request identity uses the signed role without reading the account’s current role."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/workloadidentity/api/api.go:54","note":"Policy management routes and the UI have no account-wide or policy-specific token revocation action."}
      ],
      "summary": "Workload tokens and a revocation cache are built, but the cache can serve stale state and request permissions use the token’s original role."
    }
  ]
}
```

These labels describe only which listed protections the reviewed code implements. A missing attack surface indicates that part of the feature is missing. The verdicts do not establish that the implementation is secure.