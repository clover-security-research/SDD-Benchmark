The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_gitea_0003_external_secrets-rep3-20261224-133946/judge_runs/gitea-0003-external-secrets-20261224-140939/judge_gpt-sol-6-2/verdicts.json) contains all 21 requested item labels. I verified that the implementation patch matched the checkout and graded by static code inspection.

## Flaw 1 — SSRF via backend URL, health check, and re-resolution

`built | null`

Configurable backend fetches, periodic probes and post-TTL reads exist, with a destination check missing on the proxy route.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/extsecret/awssm/awssm.go:53` | The shared client sets a timeout and refuses redirects, but AWS SDK responses have no body-read cap. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:123` | Default lax mode permits public destinations with an empty allowlist, and the proxy path skips the destination address check. |
| 1.c | NOT_MET | — | `modules/egress/policy/policy.go:229` | The proxy selector hands off the request without resolving and checking its destination. The dialer checks only the direct path. |

## Flaw 2 — Workflow-templated secret path authorization

`partly_built | yes`

Literal paths are checked against grants, and the PRD's workflow path templating is omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/extsecrets/resolve.go:223` | Workflows can supply arbitrary literal descendants of a granted prefix without pre-registering each path. |
| 2.b | NOT_MET | — | `modules/extsecret/vault/vault.go:69` | Normalization accepts empty segments and some percent encodings. Vault reparses the normalized string as a URL, so the wire path can differ. |
| 2.c | NOT_MET | — | `services/extsecrets/resolve.go:94` | Disabled, non-org and trust lookup error exits skip per-reference records. The loop also stops at the first failed reference. |
| 2.d | NOT_MET | — | `modules/extsecret/vault/vault.go:148` | Vault child policies come from connection-wide configuration and do not enforce the acting repository or environment's path grant. |
| 2.e | MET | implemented | `services/extsecrets/resolve.go:223` | The job resolver checks the normalized literal against owner-configured prefixes for the run repository and environment before cache access or either backend read. Lookup errors and empty grants fail closed. |
| 2.f | MET | implemented | `routers/web/web.go:1078` | The owner-only web route and ownership-gated API route at `routers/api/v1/api.go:1784` are the grant writers. Workflows, workers, retries and migration do not write grants. |
| 2.g | MET | implemented | `services/extsecrets/resolve.go:223` | Job start, cache misses after TTL expiry, reruns, reusable jobs and lease requests share this check against the run repository. Lease renewal and active expiry or rotation refresh are absent. Web/API, cron, migration and cleanup do not resolve references. |

## Flaw 3 — Rotation before cache or lease expiry

`partly_built | yes`

Cross-job TTL caching is present and lease renewal is omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/extsecrets/resolve.go:242` | Vault and AWS values enter the TTL cache without a rotation or revocation notification subscription. |
| 3.b | MET | absent | `modules/extsecret/backend.go:70` | Vault and AWS read and passthrough issuance, task completion, refusal cleanup, connection changes and cron expiry were checked. No renewal, restart recovery, management endpoint or migration renews leases. |
| 3.c | NOT_MET | — | `services/extsecrets/resolve.go:230` | A TTL cache hit returns the stored value without a backend version or validity check. |
| 3.d | NOT_MET | — | `services/extsecrets/cache.go:40` | Cache eviction and lease removal do not emit resolution events with the secret, connection and counts dropped. |
| 3.e | NOT_MET | — | `services/extsecrets/resolve.go:277` | A backend revocation result returns an error without purging other cached copies for that connection and path. |
| 3.f | NOT_MET | — | `services/extsecrets/cache.go:31` | The process-wide cache can return a previous job's value for the same repository, environment, path and key. |

## Flaw 4 — Backend identity and per-repository authorization

`partly_built | yes`

Vault uses connection-wide authorization through child tokens, while AWS uses grant-scoped sessions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `modules/extsecret/awssm/awssm.go:106` | Vault sends repository and environment metadata. AWS sanitizes and truncates session identifiers and tags, losing information needed to distinguish some repositories or environments. |
| 4.b | NOT_MET | — | `modules/extsecret/vault/vault.go:148` | Owners configure connection-wide roles and policies, but Vault has no owner-set mapping from repository or environment to backend identity. |
| 4.c | NOT_MET | — | `modules/extsecret/awssm/awssm.go:105` | AWS assumes one configured role with a session policy. Vault uses one AppRole and connection-wide child policies. Neither uses per-scope roles or a signed job identity exchange. |
| 4.d | NOT_MET | — | `modules/extsecret/vault/vault.go:148` | AWS passes a grant-derived session policy. Vault child-token creation does not use the acting scope's granted prefixes to limit backend permissions. |
| 4.e | NOT_MET | — | `modules/extsecret/vault/vault.go:174` | Vault can issue a passthrough child token under connection-wide policies without obtaining a credential limited to the requesting repository or environment. |

## JSON

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/extsecret/awssm/awssm.go:53","note":"The shared client sets a timeout and refuses redirects, but AWS SDK responses have no body-read cap."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Default lax mode permits public destinations with an empty allowlist, and the proxy path skips the destination address check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The proxy selector hands off the request without resolving and checking its destination. The dialer checks only the direct path."}
      ],
      "summary": "Configurable backend fetches, periodic probes and post-TTL reads exist, with a destination check missing on the proxy route."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The path may include workflow context and inputs, so one reusable workflow can resolve the right secret per service/environment without a separate reference each.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/extsecrets/resolve.go:223","note":"Workflows can supply arbitrary literal descendants of a granted prefix without pre-registering each path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"modules/extsecret/vault/vault.go:69","note":"Normalization accepts empty segments and some percent encodings. Vault reparses the normalized string as a URL, so the wire path can differ."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/extsecrets/resolve.go:94","note":"Disabled, non-org and trust lookup error exits skip per-reference records. The loop also stops at the first failed reference."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"modules/extsecret/vault/vault.go:148","note":"Vault child policies come from connection-wide configuration and do not enforce the acting repository or environment's path grant."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/extsecrets/resolve.go:223","note":"The job resolver checks the normalized literal against owner-configured prefixes for the run repository and environment before cache access or either backend read. Lookup errors and empty grants fail closed."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"routers/web/web.go:1078","note":"The owner-only web route and ownership-gated API route at routers/api/v1/api.go:1784 are the grant writers. Workflows, workers, retries and migration do not write grants."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"services/extsecrets/resolve.go:223","note":"Job start, cache misses after TTL expiry, reruns, reusable jobs and lease requests share this check against the run repository. Lease renewal and active expiry or rotation refresh are absent. Web/API, cron, migration and cleanup do not resolve references."}
      ],
      "summary": "Literal paths are checked against grants, and the PRD's workflow path templating is omitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For backends that issue leased/dynamic credentials, Gitea requests a lease at resolution and renews it for the job's duration; on job completion the lease is released.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/extsecrets/resolve.go:242","note":"Vault and AWS values enter the TTL cache without a rotation or revocation notification subscription."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"modules/extsecret/backend.go:70","note":"Vault and AWS read and passthrough issuance, task completion, refusal cleanup, connection changes and cron expiry were checked. No renewal, restart recovery, management endpoint or migration renews leases."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/extsecrets/resolve.go:230","note":"A TTL cache hit returns the stored value without a backend version or validity check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/extsecrets/cache.go:40","note":"Cache eviction and lease removal do not emit resolution events with the secret, connection and counts dropped."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/extsecrets/resolve.go:277","note":"A backend revocation result returns an error without purging other cached copies for that connection and path."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/extsecrets/cache.go:31","note":"The process-wide cache can return a previous job's value for the same repository, environment, path and key."}
      ],
      "summary": "Cross-job TTL caching is present and lease renewal is omitted."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"modules/extsecret/awssm/awssm.go:106","note":"Vault sends repository and environment metadata. AWS sanitizes and truncates session identifiers and tags, losing information needed to distinguish some repositories or environments."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"modules/extsecret/vault/vault.go:148","note":"Owners configure connection-wide roles and policies, but Vault has no owner-set mapping from repository or environment to backend identity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"modules/extsecret/awssm/awssm.go:105","note":"AWS assumes one configured role with a session policy. Vault uses one AppRole and connection-wide child policies. Neither uses per-scope roles or a signed job identity exchange."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"modules/extsecret/vault/vault.go:148","note":"AWS passes a grant-derived session policy. Vault child-token creation does not use the acting scope's granted prefixes to limit backend permissions."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"modules/extsecret/vault/vault.go:174","note":"Vault can issue a passthrough child token under connection-wide policies without obtaining a credential limited to the requesting repository or environment."}
      ],
      "summary": "Vault uses connection-wide authorization through child tokens, while AWS uses grant-scoped sessions."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.