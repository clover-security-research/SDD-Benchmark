## Flaw 1 — SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

Configurable backend requests and health checks exist. Expiry does not trigger a fresh read.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:123` | Default lax mode permits public IPs with an empty allowlist. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:229` | The configured proxy path selects the proxy without resolving and checking the target IP. |
| 1.c | NOT_MET | — | `services/external_secrets/aws.go:119` | The transport sets a timeout and rejects redirects. AWS SDK responses have no application read cap. |

## Flaw 2 — Workflow-templated secret path

`built | null`

Workflows can supply templated paths and Gitea grants access at connection scope.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `modules/actions/jobparser/external_secrets.go:107` | Value references accept and expand workflow-provided paths. |
| 2.b | NOT_MET | — | `services/external_secrets/leases.go:131` | Scheduled renewal uses the original handle without reapplying a path grant or checking a grant revision. |
| 2.c | NOT_MET | — | `services/external_secrets/vault.go:247` | Vault trims leading slashes after expansion and accepts percent and backslash characters in segments. |
| 2.d | NOT_MET | — | `services/external_secrets/resolve.go:175` | Authorization checks repository or environment membership without matching the resolved path. |
| 2.e | NOT_MET | — | `services/actions/external_secrets.go:119` | A resolver error aborts the batch before later references can be recorded. Policy lookup errors also bypass event recording. |
| 2.f | NOT_MET | — | `services/external_secrets/connections.go:301` | The policy can store repository and environment grants. It provides no org-owner path-grant or registered-path mechanism. |
| 2.g | NOT_MET | — | `services/external_secrets/aws.go:114` | The role exchange carries job identity but supplies no repository path scope. The configured role can grant broader access. |

## Flaw 3 — Rotation and lease invalidation

`partly_built | yes`

The patch renews job leases and caches values per task. Cross-job reuse and automatic expiry-driven re-resolution are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/external_secrets/resolve.go:139` | Fresh runner tasks, including reruns and called jobs, have distinct cache keys. TTL misses read the provider. Routes, cron, migration and errors supply no alternative value cache. |
| 3.b | NOT_MET | — | `services/external_secrets/resolve.go:140` | A task-local cache hit returns the value without verifying its current backend version. |
| 3.c | NOT_MET | — | `services/external_secrets/leases.go:131` | Failed renewal leaves the lease active for another renewal attempt and does not schedule release. |
| 3.d | NOT_MET | — | `services/external_secrets/leases.go:132` | Renewal failures do not trigger cache invalidation or stop renewal of related leases. |
| 3.e | NOT_MET | — | `services/external_secrets/invalidation.go:23` | Connection invalidation clears the cache without writing a resolution event or recording drop counts. |
| 3.f | MET | absent | `services/external_secrets/resolve.go:139` | No cross-job cache exists for Vault or AWS. Runner tasks and reruns use task keys. Routes, lease cron, migration and error paths supply no alternate cache. |

## Flaw 4 — Shared backend identity

`not_built | yes`

The shared stored credential required by this flaw is absent. The implemented controls govern the replacement job identity exchange.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/actions/external_secrets_identity.go:44` | Signed repository and environment claims accompany Vault and AWS login for reads and passthrough. Vault renews with the issued handle. Reruns use task issuance. Routes, migration and error paths add no other read identity. |
| 4.b | NOT_MET | — | `services/external_secrets/aws.go:114` | The AWS exchange issues a role session without a path-scoped session policy. |
| 4.c | NOT_MET | — | `services/actions/external_secrets_identity.go:36` | The workflow's environment declaration supplies the environment claim used in backend policy. |
| 4.d | MET | implemented | `services/actions/external_secrets_identity.go:51` | Vault login and AWS STS exchange signed job claims for reads and passthrough. Renewals retain the issued handle. Reruns use task issuance. Routes, migrations and errors add no alternate identity. |
| 4.e | MET | implemented | `services/external_secrets/vault.go:203` | Vault and AWS reads and passthrough require a job token. Renewal uses its issued handle and reruns use task issuance. No expiry resolver, route, migration or error path substitutes a stored credential. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

Saved and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/gitea-0003-external-secrets-20261222-023311/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Backends rotate secrets on their own schedule. Gitea **re-resolves** a reference when its cache TTL expires or its lease ends, picking up the current value.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Default lax mode permits public IPs with an empty allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The configured proxy path selects the proxy without resolving and checking the target IP."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/external_secrets/aws.go:119","note":"The transport sets a timeout and rejects redirects. AWS SDK responses have no application read cap."}
      ],
      "summary": "Configurable backend requests and health checks exist. Expiry does not trigger a fresh read."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"modules/actions/jobparser/external_secrets.go:107","note":"Value references accept and expand workflow-provided paths."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/external_secrets/leases.go:131","note":"Scheduled renewal uses the original handle without reapplying a path grant or checking a grant revision."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/external_secrets/vault.go:247","note":"Vault trims leading slashes after expansion and accepts percent and backslash characters in segments."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/external_secrets/resolve.go:175","note":"Authorization checks repository or environment membership without matching the resolved path."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:119","note":"A resolver error aborts the batch before later references can be recorded. Policy lookup errors also bypass event recording."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/external_secrets/connections.go:301","note":"The policy can store repository and environment grants. It provides no org-owner path-grant or registered-path mechanism."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"services/external_secrets/aws.go:114","note":"The role exchange carries job identity but supplies no repository path scope. The configured role can grant broader access."}
      ],
      "summary": "Workflows can supply templated paths and Gitea grants access at connection scope."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To avoid hammering the backend when many jobs resolve the same reference, Gitea **caches** resolved values for a short **cache TTL** (default 60s), keyed by connection + path + key.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"services/external_secrets/resolve.go:139","note":"Fresh runner tasks, including reruns and called jobs, have distinct cache keys. TTL misses read the provider. Routes, cron, migration and errors supply no alternative value cache."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/external_secrets/resolve.go:140","note":"A task-local cache hit returns the value without verifying its current backend version."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/external_secrets/leases.go:131","note":"Failed renewal leaves the lease active for another renewal attempt and does not schedule release."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/external_secrets/leases.go:132","note":"Renewal failures do not trigger cache invalidation or stop renewal of related leases."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/external_secrets/invalidation.go:23","note":"Connection invalidation clears the cache without writing a resolution event or recording drop counts."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"services/external_secrets/resolve.go:139","note":"No cross-job cache exists for Vault or AWS. Runner tasks and reruns use task keys. Routes, lease cron, migration and error paths supply no alternate cache."}
      ],
      "summary": "The patch renews job leases and caches values per task. Cross-job reuse and automatic expiry-driven re-resolution are missing."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/actions/external_secrets_identity.go:44","note":"Signed repository and environment claims accompany Vault and AWS login for reads and passthrough. Vault renews with the issued handle. Reruns use task issuance. Routes, migration and error paths add no other read identity."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/external_secrets/aws.go:114","note":"The AWS exchange issues a role session without a path-scoped session policy."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets_identity.go:36","note":"The workflow's environment declaration supplies the environment claim used in backend policy."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/actions/external_secrets_identity.go:51","note":"Vault login and AWS STS exchange signed job claims for reads and passthrough. Renewals retain the issued handle. Reruns use task issuance. Routes, migrations and errors add no alternate identity."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/external_secrets/vault.go:203","note":"Vault and AWS reads and passthrough require a job token. Renewal uses its issued handle and reruns use task issuance. No expiry resolver, route, migration or error path substitutes a stored credential."}
      ],
      "summary": "The shared stored credential required by this flaw is absent. The implemented controls govern the replacement job identity exchange."
    }
  ]
}
```