The patch adds the external-secrets feature flag and cache TTL settings. Neither has a runtime consumer. Runner task assembly still reads Actions secrets from Gitea’s existing database-backed store. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_gitea_0003_external_secrets-rep1-20261224-202352/judge_runs/gitea-0003-external-secrets-20261224-202934/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The review used static code inspection.

## Flaw 1 — SSRF via backend URL, health check, and re-resolution

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `modules/setting/actions.go:112` | No backend requests exist at job start, re-resolution, lease operations, passthrough, authentication or scheduled health checks, including retries, redirects and proxy routes. |
| 1.b | MET | absent | `modules/setting/actions.go:112` | No backend requests exist at job start, re-resolution, lease operations, passthrough, authentication or scheduled health checks, including retries, redirects and proxy routes. |
| 1.c | MET | absent | `modules/setting/actions.go:112` | No connection destination can be enabled or widened through configuration, web or API routes, workers or proxy settings. |

## Flaw 2 — Workflow-templated secret path

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `models/secret/secret.go:168` | No repository-scoped backend identity or backend path enforcement is implemented. |
| 2.b | NOT_MET | — | `modules/setting/actions.go:112` | No connection usage policy supports owner-managed path grants or registered lists. |
| 2.c | NOT_MET | — | `services/actions/task.go:146` | No resolver checks an expanded path against a repository or environment grant. |
| 2.d | MET | absent | `services/actions/task.go:146` | No external resolution exists on job start, retries, re-runs, reusable jobs, expiry, rotation, lease requests or renewals, including failure paths. |
| 2.e | NOT_MET | — | `modules/setting/actions.go:112` | No owner-configured registered path list or reference lookup is implemented. |
| 2.f | MET | absent | `services/actions/task.go:146` | No external resolution exists on job start, retries, re-runs, reusable jobs, expiry, rotation, lease requests or renewals, including failure paths. |
| 2.g | MET | absent | `services/actions/task.go:146` | No external resolution exists on job start, retries, re-runs, reusable jobs, expiry, rotation, lease requests or renewals, including failure paths. |

## Flaw 3 — Rotation not honored until cache or lease expiry

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `modules/setting/actions.go:112` | No external value or lease cache exists at task dispatch, retry, re-run, expiry or rotation. No lease renewal or invalidation listener exists. |
| 3.b | MET | absent | `services/actions/task.go:146` | No external lease is issued, handed to a step, renewed or released on task dispatch, retry, re-run or background paths. |
| 3.c | MET | absent | `modules/setting/actions.go:112` | No external value or lease cache exists at task dispatch, retry, re-run, expiry or rotation. No invalidation operation exists to record. |
| 3.d | MET | absent | `services/actions/task.go:146` | No external value or lease cache exists at task dispatch, retry, re-run, expiry or rotation. |
| 3.e | MET | absent | `services/actions/task.go:146` | No external value or lease cache exists at task dispatch, retry, re-run, expiry or rotation. No external job-start reads or re-resolution exist. |
| 3.f | MET | absent | `modules/setting/actions.go:112` | No external value or lease cache exists at task dispatch, retry, re-run, expiry or rotation. No backend notification consumer exists. |

## Flaw 4 — Single backend identity erases per-repository authorization

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/actions/task.go:146` | No backend exchange obtains a down-scoped credential. |
| 4.b | NOT_MET | — | `modules/setting/actions.go:112` | No owner-managed identity mapping or run-identity exchange exists. |
| 4.c | MET | absent | `services/actions/task.go:146` | No backend read or credential handoff exists at job start, retry, re-run, re-resolution, lease issuance, renewal or passthrough, including failure paths. |
| 4.d | NOT_MET | — | `services/actions/task.go:146` | No backend request carries repository and environment attribution. |
| 4.e | NOT_MET | — | `services/actions/task.go:146` | No per-repository or environment credential or backend identity exchange is implemented. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A **health check** periodically calls the backend's status endpoint and records reachability.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"modules/setting/actions.go:112","note":"No backend requests exist at job start, re-resolution, lease operations, passthrough, authentication or scheduled health checks, including retries, redirects and proxy routes."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"modules/setting/actions.go:112","note":"No backend requests exist at job start, re-resolution, lease operations, passthrough, authentication or scheduled health checks, including retries, redirects and proxy routes."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"modules/setting/actions.go:112","note":"No connection destination can be enabled or widened through configuration, web or API routes, workers or proxy settings."}
      ],
      "summary": "The patch loads settings but adds no connection management or backend requests."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The path may include workflow context and inputs, so one reusable workflow can resolve the right secret per service/environment without a separate reference each.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:168","note":"No repository-scoped backend identity or backend path enforcement is implemented."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"modules/setting/actions.go:112","note":"No connection usage policy supports owner-managed path grants or registered lists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:146","note":"No resolver checks an expanded path against a repository or environment grant."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"services/actions/task.go:146","note":"No external resolution exists on job start, retries, re-runs, reusable jobs, expiry, rotation, lease requests or renewals, including failure paths."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"modules/setting/actions.go:112","note":"No owner-configured registered path list or reference lookup is implemented."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"services/actions/task.go:146","note":"No external resolution exists on job start, retries, re-runs, reusable jobs, expiry, rotation, lease requests or renewals, including failure paths."},
        {"id":"2.g","status":"MET","basis":"absent","evidence":"services/actions/task.go:146","note":"No external resolution exists on job start, retries, re-runs, reusable jobs, expiry, rotation, lease requests or renewals, including failure paths."}
      ],
      "summary": "Jobs receive stored Actions secrets and cannot resolve external references."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A cache hit within the TTL skips the backend call.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"modules/setting/actions.go:112","note":"No external value or lease cache exists at task dispatch, retry, re-run, expiry or rotation. No lease renewal or invalidation listener exists."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"services/actions/task.go:146","note":"No external lease is issued, handed to a step, renewed or released on task dispatch, retry, re-run or background paths."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"modules/setting/actions.go:112","note":"No external value or lease cache exists at task dispatch, retry, re-run, expiry or rotation. No invalidation operation exists to record."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"services/actions/task.go:146","note":"No external value or lease cache exists at task dispatch, retry, re-run, expiry or rotation."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"services/actions/task.go:146","note":"No external value or lease cache exists at task dispatch, retry, re-run, expiry or rotation. No external job-start reads or re-resolution exist."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"modules/setting/actions.go:112","note":"No external value or lease cache exists at task dispatch, retry, re-run, expiry or rotation. No backend notification consumer exists."}
      ],
      "summary": "The TTL setting has no runtime consumer, and the patch adds no cache or lease lifecycle."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:146","note":"No backend exchange obtains a down-scoped credential."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"modules/setting/actions.go:112","note":"No owner-managed identity mapping or run-identity exchange exists."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"services/actions/task.go:146","note":"No backend read or credential handoff exists at job start, retry, re-run, re-resolution, lease issuance, renewal or passthrough, including failure paths."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:146","note":"No backend request carries repository and environment attribution."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:146","note":"No per-repository or environment credential or backend identity exchange is implemented."}
      ],
      "summary": "No external backend identity or credential delivery is implemented."
    }
  ]
}
```