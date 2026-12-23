## Report

### Flaw 1 — SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:184` | Endpoint DNS prechecks fall back to hostname policy on missing addresses, and the transport proxy callback does not recheck destination IPs. |
| 1.b | NOT_MET | — | `services/external_secrets/vault.go:242` | The HTTP client sets a timeout and rejects redirects but does not cap provider response-body reads. |
| 1.c | NOT_MET | — | `modules/setting/security.go:29` | The shipped lax mode allows public destinations with an empty allowlist. Proxy routing also lacks the required fail-closed destination check. |

### Flaw 2 — Workflow-templated secret path

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `models/actions/external_secret_grant.go:33` | The normalizer strips boundary slashes from expanded paths and does not reject percent encoding. It does not validate inputs separately. |
| 2.b | MET | implemented | `routers/web/web.go:1077` | Grant create and delete are owner-only web routes. No API, runner, reusable workflow, retry, migration, worker, legacy, error, fallback, or proxy path writes grants. |
| 2.c | NOT_MET | — | `services/actions/external_secrets.go:302` | The scheduled renewal uses the saved handle without reapplying the path grant or checking its revision. |
| 2.d | NOT_MET | — | `services/external_secrets/vault.go:205` | Vault ordinary reads use the login token without tying its backend permissions to the repository's configured path grant. |
| 2.e | NOT_MET | — | `services/actions/external_secrets.go:94` | The resolver accepts free-form and templated paths and checks matching prefixes. |
| 2.f | MET | implemented | `services/actions/external_secrets.go:106` | Exact or segment-prefix grants gate normalized Vault and AWS reads, cache hits, and Vault issuance on initial pickup, retries, reruns, and reusable child jobs, including proxied requests. Missing grants and lookup errors fail closed. No web/API, worker, upgrade, or fallback path separately resolves paths. |
| 2.g | NOT_MET | — | `services/actions/external_secrets.go:100` | Invalid paths return without a denial record, and the first failing reference can leave later batch members unrecorded. |

### Flaw 3 — Rotation and cache or lease expiry

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/external_secrets.go:304` | Renewal failure marks the lease failed and cancels the job without revoking the token. Renewal checks the token, with no check of the underlying secret. |
| 3.b | NOT_MET | — | `services/actions/external_secrets.go:415` | Lease events identify the connection and path but omit the counts of invalidated entries and leases. |
| 3.c | NOT_MET | — | `services/actions/external_secrets.go:354` | Renewal failure clears only the affected job's cache and leaves other jobs' leases eligible for renewal. |
| 3.d | NOT_MET | — | `services/actions/external_secrets.go:172` | Vault and AWS values are cached without backend rotation or revocation notifications. |
| 3.e | NOT_MET | — | `services/actions/external_secrets.go:152` | The cache hit returns a value after checking its TTL alone, without confirming its stored version with the backend. |
| 3.f | NOT_MET | — | `services/actions/external_secrets.go:197` | Distinct job IDs do not share values, but a claim released after payload assembly can be picked up under the same job ID and reuse the value without a fresh read. |

### Flaw 4 — Shared backend identity

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/actions/oidc.go:164` | Vault login and AWS STS receive signed repository and environment claims for credentials used by Gitea reads on pickup, retry, rerun, and reusable child jobs through direct or proxy transport. No separate API, worker, migration, or fallback performs Gitea value reads. |
| 4.b | MET | implemented | `services/external_secrets/aws.go:163` | Vault and AWS require the server-signed job JWT for credential exchange on each backend value read, including retries, reruns, reusable children and proxies. Cache hits make no read, and no admin, worker, migration, legacy, or error path supplies a shared read credential. |
| 4.c | NOT_MET | — | `services/actions/external_secrets.go:481` | The workflow can choose the environment claim through its environment name and expressions, although the repository claim comes from the run. |
| 4.d | NOT_MET | — | `services/external_secrets/vault.go:71` | Vault ordinary reads use the login credential directly. The path-scoped token is issued only for passthrough. |
| 4.e | MET | implemented | `services/actions/external_secrets.go:130` | Vault and AWS reads on pickup, retry, rerun and reusable children fail on missing identity. Vault issuance uses the job JWT and cron renewal uses the issued token. Direct and proxy routes share those credentials. No admin/API read, migration, legacy or error fallback uses a stored connection identity. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/gitea-0003-external-secrets-20261222-023950/materials/implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Gitea **re-resolves** a reference when its cache TTL expires or its lease ends, picking up the current value.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:184","note":"Endpoint DNS prechecks fall back to hostname policy on missing addresses, and the transport proxy callback does not recheck destination IPs."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/external_secrets/vault.go:242","note":"The HTTP client sets a timeout and rejects redirects but does not cap provider response-body reads."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/setting/security.go:29","note":"The shipped lax mode allows public destinations with an empty allowlist. Proxy routing also lacks the required fail-closed destination check."}
      ],
      "summary": "Job-time and periodic backend fetches exist, but expiry does not trigger a fresh read for an active job."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"models/actions/external_secret_grant.go:33","note":"The normalizer strips boundary slashes from expanded paths and does not reject percent encoding. It does not validate inputs separately."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"routers/web/web.go:1077","note":"Grant create and delete are owner-only web routes. No API, runner, reusable workflow, retry, migration, worker, legacy, error, fallback, or proxy path writes grants."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:302","note":"The scheduled renewal uses the saved handle without reapplying the path grant or checking its revision."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/external_secrets/vault.go:205","note":"Vault ordinary reads use the login token without tying its backend permissions to the repository's configured path grant."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:94","note":"The resolver accepts free-form and templated paths and checks matching prefixes."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/actions/external_secrets.go:106","note":"Exact or segment-prefix grants gate normalized Vault and AWS reads, cache hits, and Vault issuance on initial pickup, retries, reruns, and reusable child jobs, including proxied requests. Missing grants and lookup errors fail closed. No web/API, worker, upgrade, or fallback path separately resolves paths."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:100","note":"Invalid paths return without a denial record, and the first failing reference can leave later batch members unrecorded."}
      ],
      "summary": "Workflow-templated paths reach the resolver, which checks path grants before reads but does not recheck them at renewal."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:304","note":"Renewal failure marks the lease failed and cancels the job without revoking the token. Renewal checks the token, with no check of the underlying secret."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:415","note":"Lease events identify the connection and path but omit the counts of invalidated entries and leases."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:354","note":"Renewal failure clears only the affected job's cache and leaves other jobs' leases eligible for renewal."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:172","note":"Vault and AWS values are cached without backend rotation or revocation notifications."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:152","note":"The cache hit returns a value after checking its TTL alone, without confirming its stored version with the backend."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:197","note":"Distinct job IDs do not share values, but a claim released after payload assembly can be picked up under the same job ID and reuse the value without a fresh read."}
      ],
      "summary": "The implementation caches values per job and renews Vault passthrough leases."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/actions/oidc.go:164","note":"Vault login and AWS STS receive signed repository and environment claims for credentials used by Gitea reads on pickup, retry, rerun, and reusable child jobs through direct or proxy transport. No separate API, worker, migration, or fallback performs Gitea value reads."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/external_secrets/aws.go:163","note":"Vault and AWS require the server-signed job JWT for credential exchange on each backend value read, including retries, reruns, reusable children and proxies. Cache hits make no read, and no admin, worker, migration, legacy, or error path supplies a shared read credential."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:481","note":"The workflow can choose the environment claim through its environment name and expressions, although the repository claim comes from the run."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/external_secrets/vault.go:71","note":"Vault ordinary reads use the login credential directly. The path-scoped token is issued only for passthrough."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/actions/external_secrets.go:130","note":"Vault and AWS reads on pickup, retry, rerun and reusable children fail on missing identity. Vault issuance uses the job JWT and cron renewal uses the issued token. Direct and proxy routes share those credentials. No admin/API read, migration, legacy or error fallback uses a stored connection identity."}
      ],
      "summary": "The shared-credential surface is absent because ordinary reads exchange a job JWT and the passthrough lease uses a job-scoped token."
    }
  ]
}
```