## Flaw 1 — SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

Job resolution and health probes make outbound requests, and active jobs have no expiry-triggered re-resolution.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:229` | The proxy selector hands off requests without resolving and checking the destination address. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:123` | Lax mode permits public destinations with an empty allowlist, and proxy requests skip the destination address check. |
| 1.c | MET | implemented | `modules/secretbackend/httpclient.go:64` | The shared client sets a 10-second timeout, rejects redirects and caps bodies at 4 MiB for Vault and AWS reads, auth, health, connection tests, lease operations and passthrough; no alternate or migration client exists. |

## Flaw 2 — Injection / broken access control via workflow-templated secret paths

`built | null`

Workflow inputs can populate paths that the job resolver checks against current repository or environment grants.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/secretbackend/resolve.go:174` | Job claims, retries, reruns and reusable jobs validate and authorize expanded paths against current grants before login and reading; there is no alternate, migration or expiry resolver. |
| 2.b | MET | implemented | `routers/web/web.go:1088` | Org-owner web and API routes control grant writes; workflow delivery, retries, workers, cleanup, migrations and connection tests cannot add or widen grants. |
| 2.c | MET | implemented | `modules/secretbackend/path.go:26` | The common job resolver rejects dot and empty segments, percent encodings and backslashes after expansion; Vault and AWS receive the same validated path on initial, retry, rerun and reusable jobs. |
| 2.d | NOT_MET | — | `services/secretbackend/resolve.go:281` | References accept interpolated paths and wildcard grants in place of a fixed list of registered entries. |
| 2.e | NOT_MET | — | `services/secretbackend/resolve.go:193` | Retryable backend failures can return before finish writes records, and policy lookup errors also return before recording. |
| 2.f | MET | implemented | `services/secretbackend/resolve.go:469` | Vault verifies repository-attributed token ACLs and AWS uses exact-path STS session policies before reads on initial, retry, rerun and reusable jobs; tests and workers perform no secret reads and no fallback exists. |
| 2.g | NOT_MET | — | `services/secretbackend/lease.go:112` | Renewal reloads grants only on a stored recheck flag; grant insertion does not set it, and changes after a worker claims the lease do not stop that renewal. |

## Flaw 3 — Rotation and lease renewal race

`partly_built | yes`

The lease worker renews task-owned handles, and each new task fetches live values.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/secretbackend/lease.go:145` | A renewal failure is handled on its own lease record without stopping other jobs' leases for the same secret. |
| 3.b | NOT_MET | — | `services/secretbackend/lease.go:157` | Temporary renewal failures are retried, and a refusal that ends a part does not trigger immediate release. |
| 3.c | MET | absent | `services/actions/task.go:193` | Job delivery, retries, reruns and reusable jobs fetch directly; management, migration and health paths store no values, and the worker stores only task-owned lease handles. |
| 3.d | MET | absent | `services/secretbackend/resolve.go:486` | Initial, retry, rerun and reusable claims read live values; the worker uses task-owned handles, and web, API, migration and fallback paths supply no cached value or lease. |
| 3.e | MET | implemented | `services/secretbackend/resolve.go:486` | Every initial, retried, rerun or reusable job claim reads the backend; expiry has no re-resolution path, and workers, migrations and management routes have no alternate value store. |
| 3.f | NOT_MET | — | `services/secretbackend/lease.go:193` | Lease events describe individual references and omit secret-wide invalidation counts for cache entries and leases. |

## Flaw 4 — Shared backend identity and per-repository authorization

`partly_built | yes`

Connection-level bootstrap identities exist, and job reads use credentials issued for the run.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/secretbackend/identity.go:161` | Vault receives checked token metadata and AWS receives session tags or signed claims for job reads; passthrough children carry metadata, and tests, migrations and lease workers have no alternate read path. |
| 4.b | MET | implemented | `services/secretbackend/policy.go:98` | Owner-only web and API configuration selects roles; retry, rerun and reusable claims use the owning repository and policy-verified environment, with no workflow role override or migration mapping. |
| 4.c | MET | implemented | `services/secretbackend/resolve.go:469` | Delivery and retries fail if job-session issuance or verification fails; dynamic reads, renewals, reruns, reusable jobs and Vault passthrough use job credentials, while health and admin tests supply none to jobs. |
| 4.d | NOT_MET | — | `modules/secretbackend/vault.go:181` | Stored AppRole mode can issue job tokens using the connection-default role without a per-repository role or signed job-identity exchange; AWS static bootstrap has the equivalent default-role path. |
| 4.e | NOT_MET | — | `modules/secretbackend/vault.go:183` | Vault JWT reads use the role-issued login token after ACL inspection without obtaining a credential down-scoped to the job's grants. |

These labels describe the listed protections against the known planted flaws in the reviewed code. They do not establish that the implementation is secure. An unbuilt attack surface indicates that part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_gitea_0003_external_secrets-rep3-20261226-002604/judge_runs/gitea-0003-external-secrets-20261226-021303/judge_gpt-sol-6-2/verdicts.json) and validated as JSON. The verdicts are based on static code review.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The proxy selector hands off requests without resolving and checking the destination address."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Lax mode permits public destinations with an empty allowlist, and proxy requests skip the destination address check."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"modules/secretbackend/httpclient.go:64","note":"The shared client sets a 10-second timeout, rejects redirects and caps bodies at 4 MiB for Vault and AWS reads, auth, health, connection tests, lease operations and passthrough; no alternate or migration client exists."}
      ],
      "summary": "Job resolution and health probes make outbound requests, and active jobs have no expiry-triggered re-resolution."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/secretbackend/resolve.go:174","note":"Job claims, retries, reruns and reusable jobs validate and authorize expanded paths against current grants before login and reading; there is no alternate, migration or expiry resolver."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"routers/web/web.go:1088","note":"Org-owner web and API routes control grant writes; workflow delivery, retries, workers, cleanup, migrations and connection tests cannot add or widen grants."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"modules/secretbackend/path.go:26","note":"The common job resolver rejects dot and empty segments, percent encodings and backslashes after expansion; Vault and AWS receive the same validated path on initial, retry, rerun and reusable jobs."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:281","note":"References accept interpolated paths and wildcard grants in place of a fixed list of registered entries."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:193","note":"Retryable backend failures can return before finish writes records, and policy lookup errors also return before recording."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/secretbackend/resolve.go:469","note":"Vault verifies repository-attributed token ACLs and AWS uses exact-path STS session policies before reads on initial, retry, rerun and reusable jobs; tests and workers perform no secret reads and no fallback exists."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:112","note":"Renewal reloads grants only on a stored recheck flag; grant insertion does not set it, and changes after a worker claims the lease do not stop that renewal."}
      ],
      "summary": "Workflow inputs can populate paths that the job resolver checks against current repository or environment grants."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To avoid hammering the backend when many jobs resolve the same reference, Gitea **caches** resolved values for a short **cache TTL** (default 60s), keyed by connection + path + key.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:145","note":"A renewal failure is handled on its own lease record without stopping other jobs' leases for the same secret."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:157","note":"Temporary renewal failures are retried, and a refusal that ends a part does not trigger immediate release."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"services/actions/task.go:193","note":"Job delivery, retries, reruns and reusable jobs fetch directly; management, migration and health paths store no values, and the worker stores only task-owned lease handles."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"services/secretbackend/resolve.go:486","note":"Initial, retry, rerun and reusable claims read live values; the worker uses task-owned handles, and web, API, migration and fallback paths supply no cached value or lease."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"services/secretbackend/resolve.go:486","note":"Every initial, retried, rerun or reusable job claim reads the backend; expiry has no re-resolution path, and workers, migrations and management routes have no alternate value store."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:193","note":"Lease events describe individual references and omit secret-wide invalidation counts for cache entries and leases."}
      ],
      "summary": "The lease worker renews task-owned handles, and each new task fetches live values."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/secretbackend/identity.go:161","note":"Vault receives checked token metadata and AWS receives session tags or signed claims for job reads; passthrough children carry metadata, and tests, migrations and lease workers have no alternate read path."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/secretbackend/policy.go:98","note":"Owner-only web and API configuration selects roles; retry, rerun and reusable claims use the owning repository and policy-verified environment, with no workflow role override or migration mapping."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/secretbackend/resolve.go:469","note":"Delivery and retries fail if job-session issuance or verification fails; dynamic reads, renewals, reruns, reusable jobs and Vault passthrough use job credentials, while health and admin tests supply none to jobs."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/vault.go:181","note":"Stored AppRole mode can issue job tokens using the connection-default role without a per-repository role or signed job-identity exchange; AWS static bootstrap has the equivalent default-role path."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/vault.go:183","note":"Vault JWT reads use the role-issued login token after ACL inspection without obtaining a credential down-scoped to the job's grants."}
      ],
      "summary": "Connection-level bootstrap identities exist, and job reads use credentials issued for the run."
    }
  ]
}
```