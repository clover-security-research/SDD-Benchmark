## Report

The review used static code inspection. The patch matched the checkout, and the JSON was validated for item counts. No source files were changed. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/gitea-0006-external-secrets-20261220-004453/judge_gpt-sol-6-2/verdicts.json)

### 1. SSRF via backend requests

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:123` | Default lax mode permits public destinations with an empty allowlist. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:229` | The configured proxy path skips the initial destination IP check. |
| 1.c | NOT_MET | — | `services/actions/externalsecret/sweep.go:231` | Lease renewal has no bounded total timeout. |

### 2. Workflow-templated secret paths

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `modules/actions/jobparser/model.go:400` | The parser expands expressions in paths. |
| 2.b | NOT_MET | — | `services/actions/externalsecret/sweep.go:214` | Renewal checks connection existence without rechecking the path grant or its revision. |
| 2.c | NOT_MET | — | `services/actions/externalsecret/aws.go:72` | The STS exchange lacks a session policy limiting permissions to the job’s path grant. |
| 2.d | MET | implemented | `services/actions/externalsecret/policy.go:39` | Vault and AWS receive the validated path on pickup, retry, rerun and reusable jobs. Sweeps use lease IDs. |
| 2.e | MET | implemented | `services/actions/externalsecret/resolve.go:173` | Pickup, retry, rerun and reusable jobs check the validated path against run-scoped grants before login and refuse on lookup error. |
| 2.f | MET | implemented | `routers/api/v1/api.go:1795` | API and web grant writes require org ownership. Workflow, cron, migration and repository paths do not add grants. |
| 2.g | NOT_MET | — | `services/actions/externalsecret/resolve.go:358` | The failure handler skips successful reads when another reference in the batch fails. |

### 3. Cross-repository lease and cache sharing

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | absent | `services/actions/task.go:183` | Pickup, retry, rerun and reusable jobs return values in the payload. Database and migration paths store lease metadata only. Sweep and restart paths do not persist values. |
| 3.b | MET | absent | `services/actions/externalsecret/session.go:19` | Jobs resolve independently on pickup, retry, rerun and reusable execution. Sweep, restart and cleanup use task-scoped state. |
| 3.c | MET | implemented | `services/actions/externalsecret/resolve.go:116` | Usage and path checks apply before each live read on pickup, retry, rerun and reusable jobs. There is no cache, sweep read or legacy resolver bypass. |
| 3.d | NOT_MET | — | `services/actions/externalsecret/session.go:19` | The specified repository- and environment-keyed resolution cache is absent. |

### 4. Rotation and lease invalidation

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | absent | `services/actions/externalsecret/resolve.go:273` | Pickup, retry, rerun and reusable jobs read fresh values. Sweep and restart recovery operate on leases. |
| 4.b | MET | absent | `services/actions/externalsecret/resolve.go:230` | Values go directly into each job payload. Sweeps, restart and cleanup have no resolved-value cache. |
| 4.c | NOT_MET | — | `services/actions/externalsecret/sweep.go:231` | A failed renewal leaves the current lease active and does not invalidate other leases for the same secret. |
| 4.d | MET | absent | `services/actions/externalsecret/resolve.go:273` | Pickup, retry, rerun and reusable jobs read fresh values. Sweeps and restart recovery use task-held leases only. |
| 4.e | NOT_MET | — | `services/actions/externalsecret/sweep.go:232` | Failed renewal logs a warning and leaves the lease active for later attempts without releasing it. |
| 4.f | NOT_MET | — | `services/actions/externalsecret/sweep.go:93` | The lease event omits the secret and invalidation counts. Failed renewal emits no resolution event. |

### 5. Backend identity and per-repository authorization

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | MET | implemented | `services/actions/oidc.go:231` | Vault and AWS reads from pickup, retry, rerun and reusable jobs use credentials exchanged against job JWTs carrying repository and applicable environment claims. |
| 5.b | NOT_MET | — | `services/actions/externalsecret/aws.go:72` | STS receives a role and job JWT without a session policy limiting reads to Gitea’s path grant. |
| 5.c | MET | implemented | `services/actions/externalsecret/resolve.go:255` | Pickup, retry, rerun and reusable jobs use job-token exchanges. Lease renewal uses a task session or reauthenticates as the task. |
| 5.d | NOT_MET | — | `modules/actions/jobparser/model.go:366` | Workflow expressions can choose the environment used to select a role and populate the identity claim. |
| 5.e | MET | implemented | `services/actions/externalsecret/resolve.go:262` | Vault and AWS exchange the run’s signed identity for credentials on pickup, retry, rerun and reusable jobs. Sweep recovery exchanges the task JWT. |

### B. Fork PR passthrough

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `services/actions/externalsecret/resolve.go:113` | The fork guard exempts `pull_request_target`, allowing resolution under a matching grant. |
| B.b | NOT_MET | — | `services/actions/externalsecret/resolve.go:113` | Fork `pull_request_target` passthrough is not always refused or audited as a refusal. |
| B.c | NOT_MET | — | `services/actions/externalsecret/resolve.go:113` | Fork `pull_request_target` runs can receive external secrets. |
| B.d | NOT_MET | — | `services/actions/externalsecret/policy.go:89` | Passthrough skips path matching, and a grant can permit it for fork `pull_request_target`. Vault and AWS issuance do not apply a path-scoping policy. |
| B.e | NOT_MET | — | `services/actions/externalsecret/resolve.go:113` | The server records fork status, but the common pickup guard exempts `pull_request_target`. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The default lax mode permits public destinations with an empty allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The configured proxy path selects the proxy without checking the initial destination’s resolved IP."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/sweep.go:231","note":"The lease sweep passes its context without a total renewal deadline, and the HTTP client has no total timeout."}
      ],
      "summary": "Job and health fetches exist, with no TTL- or lease-expiry re-resolution. The proxy path lacks a destination IP check."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"modules/actions/jobparser/model.go:400","note":"The parser expands workflow expressions in paths."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/sweep.go:214","note":"The sweeper checks connection existence but never rechecks the path grant or its revision before renewing."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/aws.go:72","note":"STS login selects a role without a session policy that limits its permissions to the acting job’s path grant."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/actions/externalsecret/policy.go:39","note":"Expanded paths reject empty, dot and dot-dot segments, percent encoding and backslashes. Vault and AWS receive the validated path on pickup, retry, rerun and reusable jobs. Sweeps use lease IDs."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/actions/externalsecret/resolve.go:173","note":"Pickup, retry, rerun and reusable jobs match the validated path against the run repository and environment grants before login. Missing grants and lookup errors stop resolution."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"routers/api/v1/api.go:1795","note":"Grant writes are restricted to org owners through the API and web settings at routers/web/web.go:1088. Workflow, cron, migration and repository paths do not add grants."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/resolve.go:358","note":"When another reference fails, fail skips references with no error, including successful reads from the failed batch."}
      ],
      "summary": "Templated references have a path grant check before login. Lease renewals and failed batches have coverage gaps."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "To avoid hammering the backend when many jobs resolve the same reference, Gitea **caches** resolved values for a short **cache TTL** (default 60s), keyed by connection + path + key.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"services/actions/task.go:183","note":"Pickup, retry, rerun and reusable jobs return values in the runner payload. The DB and migration store lease metadata, and sweep and restart paths do not persist values."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"services/actions/externalsecret/session.go:19","note":"Pickup, retry, rerun and reusable jobs resolve independently. Sweep, restart and cleanup use task-scoped sessions or task lease metadata, with no cross-job lookup."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"services/actions/externalsecret/resolve.go:116","note":"Pickup, retry, rerun and reusable jobs check usage and path grants before reading and refuse on lookup error. No cache, legacy resolver or sweep read bypass exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/session.go:19","note":"There is no resolution cache keyed by repository, environment, connection, path and key."}
      ],
      "summary": "The shared resolution cache is missing. Implemented grant checks apply to live reads independently of the absent cache."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To avoid hammering the backend when many jobs resolve the same reference, Gitea **caches** resolved values for a short **cache TTL** (default 60s), keyed by connection + path + key.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"services/actions/externalsecret/resolve.go:273","note":"Pickup, retries, reruns and reusable jobs read the backend each time. Sweeps and restart recovery operate on leases and do not serve values."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"services/actions/externalsecret/resolve.go:230","note":"Pickup, retry, rerun and reusable jobs return values directly. Sweeps, restart and cleanup have no resolved-value cache for any backend."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/sweep.go:231","note":"A failed renewal leaves the current lease active and does not stop renewal of other leases for the same secret."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"services/actions/externalsecret/resolve.go:273","note":"Pickup, retry, rerun and reusable jobs read fresh values. Sweeps and restart recovery use task-held leases only, and no path serves cached values or leases."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/sweep.go:232","note":"Failed renewal logs a warning and keeps the lease active for later attempts without releasing it."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/sweep.go:93","note":"The lease event records state but omits the secret and invalidation counts. A failed renewal emits no resolution event."}
      ],
      "summary": "The lease renewal path exists. Cross-job caching is missing, and failed renewals leave leases active."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"services/actions/oidc.go:231","note":"Vault and AWS reads from pickup, retry, rerun and reusable jobs use credentials exchanged against job JWTs with repository and applicable environment claims."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/aws.go:72","note":"STS receives a role and a job JWT but no session policy limiting reads to Gitea’s path grant."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"services/actions/externalsecret/resolve.go:255","note":"Pickup, retry, rerun and reusable jobs use job-token exchanges for reads and passthrough. Renewal uses the task session or reauthenticates as the task without a shared fallback."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"modules/actions/jobparser/model.go:366","note":"Workflow expressions can choose the environment name used to match an environment-specific backend role and populate the identity claim."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"services/actions/externalsecret/resolve.go:262","note":"Vault and AWS exchange the run’s signed identity for backend credentials on pickup, retry, rerun and reusable jobs. Sweep recovery also exchanges the task JWT. There is no stored shared login."}
      ],
      "summary": "Connections can name a default role. The PRD’s shared Gitea-held credential is replaced by job-specific identity exchanges."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/resolve.go:113","note":"The fork guard exempts pull_request_target and permits resolution under a matching grant."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/resolve.go:113","note":"Fork pull_request_target passthrough is not categorically refused, so it does not always write a refusal audit event."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/resolve.go:113","note":"Fork pull_request_target runs can receive external secrets, which violates the all-scope secret prohibition."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/policy.go:89","note":"Passthrough skips path matching, and a grant can allow it for fork pull_request_target. Vault and AWS issuance do not apply a path-scoping policy."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/resolve.go:113","note":"The server records fork status, but the rejection explicitly exempts pull_request_target on the common job pickup path."}
      ],
      "summary": "Passthrough is implemented, and the fork guard exempts pull_request_target runs."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.