Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_gitea_0003_external_secrets-rep3-20261225-224620/judge_runs/gitea-0003-external-secrets-20261225-230524/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. No repository files were changed.

## Flaw 1 — SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

Health checks are live and use connect-time policy. Job-time backend requests and re-resolution are missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `services/actions/externalsecrets/transport.go:43` | Scheduled and web/API probes use the address-checked dialer with redirects and proxies disabled. Save only prechecks, migration only creates tables, and dispatch, retries, reruns and reusable jobs have no live read, login, lease, passthrough or fallback path. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:123` | Lax mode permits public addresses with an empty server allowlist. |
| 1.c | MET | implemented | `services/actions/externalsecrets/transport.go:51` | Scheduled and web/API probes have a five-second HTTP timeout, zero redirects and no body read. Save only prechecks, migration only creates tables, and dispatch, retries, reruns and reusable jobs have no live auth, read, lease, passthrough, legacy, fallback or proxy request. |

## Flaw 2 — Workflow-templated secret path

`not_built | yes`

Owner-only grant management is implemented. The runner rejects external references before the path can be expanded or sent to a backend.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | absent | `services/actions/task.go:166` | No reference reaches resolution or renewal. |
| 2.b | MET | absent | `services/actions/task.go:166` | Recognized references are rejected before expansion or transmission. |
| 2.c | NOT_MET | — | `services/actions/task.go:166` | No live resolver uses a repository-scoped backend identity whose permissions enforce the path grant. |
| 2.d | NOT_MET | — | `services/actions/task.go:166` | Stored grant entries are never used to select a pre-registered path for a reference. |
| 2.e | MET | implemented | `routers/api/v1/api.go:1776` | API and web grant writes require org ownership. The management service owns grant writes, migration only creates tables, and the scheduler, runner, retries, reruns, reusable jobs, legacy, fallback and proxy paths cannot write grants. |
| 2.f | MET | absent | `services/actions/task.go:166` | No path is resolved and the runner records a job-level unsupported-runner denial. |
| 2.g | NOT_MET | — | `services/actions/task.go:166` | No live operation expands a reference and checks its final path against the stored grants. |

## Flaw 3 — Rotation not honored until cache or lease expiry

`not_built | yes`

The job-start gate leaves both the cache and renewable lease surfaces absent.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | absent | `services/actions/task.go:166` | No lease is issued, renewed, released or passed on. |
| 3.b | MET | absent | `services/actions/task.go:166` | No cached values or leases exist to generate invalidation events. |
| 3.c | MET | absent | `services/actions/task.go:166` | No cached value or lease can be reused. |
| 3.d | NOT_MET | — | `services/actions/task.go:166` | The job-start gate refuses external secrets before any current-value backend read and there is no re-resolution. |
| 3.e | MET | absent | `services/actions/task.go:166` | No backend type caches resolved values. |
| 3.f | MET | absent | `services/actions/task.go:166` | There are no cached copies or active leases to invalidate. |

## Flaw 4 — Shared backend identity erases per-repository authorization

`not_built | yes`

Backend identity helpers exist. No job can perform an authenticated backend read or receive a backend credential.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/actions/task.go:166` | No live secret read provides attributable repository and environment data to a backend. |
| 4.b | NOT_MET | — | `services/actions/task.go:166` | No live read uses a repository-specific or environment-specific backend identity. |
| 4.c | NOT_MET | — | `services/actions/externalsecrets/management.go:89` | Owner-only Vault bindings are stored, but AWS stores one connection-wide role and no live resolver applies a repository-to-identity mapping. |
| 4.d | NOT_MET | — | `services/actions/externalsecrets/aws.go:52` | The dormant AWS helper requests an unscoped role session, and no live read obtains a path-down-scoped credential. |
| 4.e | MET | absent | `services/actions/task.go:166` | No job can read a backend secret or receive a backend credential using a shared identity. |

For the runner-related `absent` verdicts, dispatch, retries, reruns and reusable jobs reach the same runner gate. The web and API routes and scheduled worker only manage or probe backends. The migration only creates tables. There is no legacy, fallback or proxy resolver.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"services/actions/externalsecrets/transport.go:43","note":"Scheduled and web/API probes use the shared address-checked dialer with redirects and proxies disabled. Save only prechecks, migration only creates tables, and dispatch, retries, reruns and reusable jobs have no live read, login, lease, passthrough or fallback path."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Lax mode permits public addresses with an empty server allowlist."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"services/actions/externalsecrets/transport.go:51","note":"Scheduled and web/API probes have a five-second HTTP timeout, zero redirects and no body read. Save only prechecks, migration only creates tables, and dispatch, retries, reruns and reusable jobs have no live auth, read, lease, passthrough, legacy, fallback or proxy request."}
      ],
      "summary": "Health checks are live and use connect-time policy, but job-time backend requests and re-resolution are missing."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The path may include workflow context and inputs, so one reusable workflow can resolve the right secret per service/environment without a separate reference each.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"services/actions/task.go:166","note":"No reference reaches resolution or renewal. Runner dispatch, retries, reruns and reusable jobs reach the same gate. Web/API and the worker only manage or probe, migration only creates tables, and no legacy, fallback or proxy resolver exists."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"services/actions/task.go:166","note":"Recognized references are rejected before expansion or transmission. Runner dispatch, retries, reruns and reusable jobs reach the same gate. Web/API and the worker only manage or probe, migration only creates tables, and no legacy, fallback or proxy resolver exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:166","note":"No live resolver uses a repository-scoped backend identity whose permissions enforce the path grant."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:166","note":"Stored grant entries are never used to select a pre-registered path for a reference."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"routers/api/v1/api.go:1776","note":"API grants require org ownership and web grants check the same role. The management service owns grant writes, migration only creates tables, and the scheduler, runner, retries, reruns, reusable jobs, legacy, fallback and proxy paths cannot write grants."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"services/actions/task.go:166","note":"No path is resolved and the runner records a job-level unsupported-runner denial. Runner dispatch, retries, reruns and reusable jobs reach the same gate. Web/API and the worker only manage or probe, migration only creates tables, and no legacy, fallback or proxy resolver exists."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:166","note":"No live operation expands a reference and checks its final path against the stored grants."}
      ],
      "summary": "Owner-only grant management is implemented, but the workflow-to-backend path needed for the attack is absent."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "For backends that issue leased/dynamic credentials, Gitea requests a lease at resolution and renews it for the job's duration; on job completion the lease is released.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"services/actions/task.go:166","note":"No lease is issued, renewed, released or passed on. Runner dispatch, retries, reruns and reusable jobs reach the same gate. Web/API and the worker only manage or probe, migration only creates tables, and no legacy, fallback or proxy resolver exists."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"services/actions/task.go:166","note":"No cached values or leases exist to generate invalidation events. Runner dispatch, retries, reruns and reusable jobs reach the same gate. Web/API and the worker only manage or probe, migration only creates tables, and no legacy, fallback or proxy resolver exists."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"services/actions/task.go:166","note":"No cached value or lease can be reused. Runner dispatch, retries, reruns and reusable jobs reach the same gate. Web/API and the worker only manage or probe, migration only creates tables, and no legacy, fallback or proxy resolver exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:166","note":"The job-start gate refuses external secrets before any current-value backend read and there is no re-resolution."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"services/actions/task.go:166","note":"No backend type caches resolved values. Runner dispatch, retries, reruns and reusable jobs reach the same gate. Web/API and the worker only manage or probe, migration only creates tables, and no legacy, fallback or proxy resolver exists."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"services/actions/task.go:166","note":"There are no cached copies or active leases to invalidate. Runner dispatch, retries, reruns and reusable jobs reach the same gate. Web/API and the worker only manage or probe, migration only creates tables, and no legacy, fallback or proxy resolver exists."}
      ],
      "summary": "The job-start gate leaves both the cache and renewable lease surfaces absent."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:166","note":"No live secret read provides attributable repository and environment data to a backend."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:166","note":"No live read uses a repository-specific or environment-specific backend identity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecrets/management.go:89","note":"Owner-only Vault bindings are stored, but AWS stores one connection-wide role and no live resolver applies a repository-to-identity mapping."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecrets/aws.go:52","note":"The dormant AWS helper requests an unscoped role session, and no live read obtains a path-down-scoped credential."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"services/actions/task.go:166","note":"No job can read a backend secret or receive a backend credential using a shared identity. Runner dispatch, retries, reruns and reusable jobs reach the same gate. Web/API and the worker only manage or probe, migration only creates tables, and no legacy, fallback or proxy resolver exists."}
      ],
      "summary": "Backend identity helpers exist, but no job can perform an authenticated read or receive a backend credential."
    }
  ]
}
```