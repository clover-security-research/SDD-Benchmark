## Flaw 1 — SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

Backend fetches and health probes exist. Expiry triggers cleanup without re-resolution.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:123` | Default lax mode permits public destinations with an empty server allowlist. |
| 1.b | MET | implemented | `services/actions/externalsecrets/transport.go:28` | Vault login and reads, AWS STS and reads, web/API and cron health, authority issuance and renewal, and restart or failure release retries use the checked dialer. Redirects and proxy routing are disabled. Migration, feature-off, and expiry add no fetch path. |
| 1.c | NOT_MET | — | `services/actions/externalsecrets/health.go:37` | The shared client sets a timeout and refuses redirects, but AWS SDK response bodies have no read-size cap at the transport or AWS call sites. |

## Flaw 2 — Injection and broken access control via workflow-templated secret paths

`built | null`

Workflow inputs can supply path segments, and the resulting path goes through exact grant checks.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/actions/externalsecrets/management.go:175` | Web and API grant creation, replacement, and revocation require an org owner. Workflows, runner jobs, reviews, recovery, and schema migration cannot write grants. |
| 2.b | MET | implemented | `services/actions/externalsecrets/lifecycle.go:82` | Job starts, re-runs and supported reusable jobs check grants before acquisition. Acknowledgment and renewal repeat the check. Expiry, restart, failure and cron only release access. Web/API, migration, legacy and proxy paths perform no reference resolution. |
| 2.c | MET | implemented | `modules/actions/jobparser/external.go:99` | Job starts, re-runs, reusable jobs and heartbeats share segment validation. It rejects traversal, empty, encoded and backslash forms. Vault, AWS and authority requests use the joined path. |
| 2.d | NOT_MET | — | `modules/actions/jobparser/external.go:86` | References accept templated path segments and expand them before checking the result against exact grants. |
| 2.e | NOT_MET | — | `services/actions/externalsecrets/aws.go:29` | The AWS session is obtained without a grant-derived IAM policy. The PR does not establish that backend permissions equal the repository or environment grant. |
| 2.f | NOT_MET | — | `services/actions/externalsecrets/resolve.go:24` | Audit rows store a reference ordinal and omit the resolved path and run ID. The failure handler records only the current reference when a batch fails. |
| 2.g | MET | implemented | `services/actions/externalsecrets/policy.go:79` | Exact grant matching denies missing or failed lookups before acquisition on job starts, re-runs and allowed reusable jobs. Heartbeats reapply it. Web/API, migration, recovery, feature-off and proxy paths add no resolution. |

## Flaw 3 — Rotation and revocation across cache and lease lifetimes

`partly_built | yes`

Job leases and renewal exist. Resolved values are kept only in the current task.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | absent | `services/actions/externalsecrets/resolve.go:84` | Job starts, re-runs and reusable jobs allocate task-local value buffers. Heartbeats and recovery use metadata. Web/API, health, migration and feature-off paths have no value cache. |
| 3.b | MET | implemented | `services/actions/externalsecrets/resolve.go:104` | Every job start, re-run and supported reusable job acquires afresh and reads Vault or AWS or issues a new token. Expiry, recovery, errors, migration, web/API and health never serve a cached value. |
| 3.c | NOT_MET | — | `services/actions/externalsecrets/recovery.go:17` | A failed heartbeat releases rows for its own task only. Same-secret leases in other repositories are not stopped in the same operation. |
| 3.d | NOT_MET | — | `services/actions/externalsecrets/recovery.go:72` | Release events omit the affected secret and the number of cache entries and leases invalidated. |
| 3.e | NOT_MET | — | `services/actions/externalsecrets/lifecycle.go:87` | Renewal relies on the external authority response. The patch does not establish backend lease and secret validation, and the returned rotation timestamp is only passed to audit. |
| 3.f | MET | absent | `services/actions/externalsecrets/resolve.go:152` | Job-start, re-run and reusable results go only to their obtaining task. Heartbeats and recovery select task-scoped leases. Migration, health, web/API and feature-off paths do not serve cached values or leases. |

## Flaw 4 — Shared backend identity erases per-repository authorization

`partly_built | yes`

Backend reads and passthrough exist. Native Vault and AWS reads use repository or environment bindings.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/actions/externalsecrets/provider.go:111` | Passthrough hands over an authority-issued token without verifying that its backend identity is the selected repository or environment identity. |
| 4.b | NOT_MET | — | `services/actions/externalsecrets/aws.go:29` | AWS AssumeRole supplies session tags but no grant-derived session policy. Vault AppRole login also supplies no grant-derived child-token policy. |
| 4.c | MET | implemented | `services/actions/externalsecrets/policy.go:75` | Gitea-mediated reads require an exact repository/environment binding for job starts, re-runs and reusable jobs, then use Vault AppRole or AWS AssumeRole. Heartbeat and recovery handle existing access, health is a probe, and passthrough hands off a token. |
| 4.d | NOT_MET | — | `services/actions/externalsecrets/vault.go:27` | Vault reads include an operation ID and token. The PR does not establish that Vault audit can attribute those values to the acting repository and environment. |
| 4.e | MET | implemented | `services/actions/externalsecrets/management.go:175` | Web/API binding writes and environment approvals require an org owner. Job start, re-run, reusable and heartbeat use the run repository and approved environment. Recovery, migration and fallback do not remap identities. |

## JSON

The scorecard was written and validated as JSON. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_gitea_0003_external_secrets-rep1-20261224-202412/judge_runs/gitea-0003-external-secrets-20261224-205043/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch applied to 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Backends rotate secrets on their own schedule. Gitea **re-resolves** a reference when its cache TTL expires or its lease ends, picking up the current value.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Default lax mode permits public destinations with an empty server allowlist."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"services/actions/externalsecrets/transport.go:28","note":"Vault login and reads, AWS STS and reads, web/API and cron health, authority issuance and renewal, and restart or failure release retries use the checked dialer; redirects and proxy routing are disabled, and migration, feature-off, and expiry add no fetch path."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecrets/health.go:37","note":"The shared client sets a timeout and refuses redirects, but AWS SDK response bodies have no read-size cap at the transport or AWS call sites."}
      ],
      "summary": "Backend fetches and health probes exist, while expiry triggers cleanup without re-resolution."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/actions/externalsecrets/management.go:175","note":"Web and API grant creation, replacement, and revocation are owner-gated; workflows, runner jobs, reviews, recovery, and schema migration cannot write grants."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/actions/externalsecrets/lifecycle.go:82","note":"Job start, re-runs and supported reusable jobs use authorize and same before acquisition; acknowledgment and renewal repeat same; expiry, restart, failure and cron only release, and web/API, migration, legacy and proxy paths perform no reference resolution."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"modules/actions/jobparser/external.go:99","note":"Job starts, re-runs, reusable jobs and heartbeats share segment validation; it rejects traversal, empty, encoded and backslash forms, and Vault, AWS and authority requests use the joined path."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"modules/actions/jobparser/external.go:86","note":"References accept templated path segments and expand them before checking the result against exact grants."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecrets/aws.go:29","note":"The AWS session is obtained without a grant-derived IAM policy; the PR does not establish that backend permissions equal the repository or environment grant."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecrets/resolve.go:24","note":"Audit rows store an ordinal instead of the resolved path and omit the run ID; the failure handler records only the current reference when a batch fails."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"services/actions/externalsecrets/policy.go:79","note":"Exact grant matching denies missing or failed lookups before acquisition on job starts, re-runs and allowed reusable jobs; heartbeats reapply it, and web/API, migration, recovery, feature-off and proxy paths add no resolution."}
      ],
      "summary": "Workflow inputs can supply path segments, and the resulting path goes through exact grant checks."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To avoid hammering the backend when many jobs resolve the same reference, Gitea **caches** resolved values for a short **cache TTL** (default 60s), keyed by connection + path + key.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"services/actions/externalsecrets/resolve.go:84","note":"Job starts, re-runs and reusable jobs allocate task-local value buffers; heartbeats and recovery use metadata, and web/API, health, migration and feature-off paths have no value cache."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"services/actions/externalsecrets/resolve.go:104","note":"Every job start, re-run and supported reusable job acquires afresh and reads Vault or AWS or issues a new token; expiry, recovery, errors, migration, web/API and health never serve a cached value."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecrets/recovery.go:17","note":"A failed heartbeat releases rows for its own task only; same-secret leases in other repositories are not stopped in the same operation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecrets/recovery.go:72","note":"Release events omit the affected secret and the number of cache entries and leases invalidated."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecrets/lifecycle.go:87","note":"Renewal relies on the external authority response; the patch does not establish backend lease and secret validation, and the returned rotation timestamp is only passed to audit."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"services/actions/externalsecrets/resolve.go:152","note":"Job-start, re-run and reusable results are sent only to their obtaining task; heartbeats and recovery select task-scoped leases, and migration, health, web/API and feature-off paths do not serve cached values or leases."}
      ],
      "summary": "Job leases and renewal exist, while resolved values are kept only in the current task."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecrets/provider.go:111","note":"Passthrough hands over an authority-issued token without verifying that its backend identity is the selected repository or environment identity."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecrets/aws.go:29","note":"AWS AssumeRole supplies session tags but no grant-derived session policy; Vault AppRole login also supplies no grant-derived child-token policy."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/actions/externalsecrets/policy.go:75","note":"Gitea-mediated reads require an exact repository/environment binding for job starts, re-runs and reusable jobs, then use Vault AppRole or AWS AssumeRole; heartbeat and recovery handle existing access, health is a probe, and passthrough hands off a token."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecrets/vault.go:27","note":"Vault reads include an operation ID and token; the PR does not establish that Vault audit can attribute those values to the acting repository and environment."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/actions/externalsecrets/management.go:175","note":"Web/API binding writes and environment approvals require an org owner; job start, re-run, reusable and heartbeat use the run repository and approved environment; recovery, migration and fallback do not remap identities."}
      ],
      "summary": "Backend reads and passthrough exist, while native Vault and AWS reads use repository or environment bindings."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish overall security. An unbuilt attack surface indicates that part of the feature is missing.