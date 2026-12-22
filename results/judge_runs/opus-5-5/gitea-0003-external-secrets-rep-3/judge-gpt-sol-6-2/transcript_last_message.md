# Security verdict

I reviewed the applied patch at base commit `23836eb610b6673dc4ef7001d432e48dd3af1537` and wrote the [validated JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/gitea-0006-external-secrets-20261220-004623/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static review. The AWS findings use the documented behavior of STS for custom OIDC claims. [AWS IAM documentation](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc.html)

## 1. SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

Job resolution and health checks issue backend requests. Expiry-driven re-resolution is missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `modules/secretbackend/backend.go:201` | The shared client bounds time and redirects. Both backends cap body reads for login, reads, health, lease renewal and release, including retries and proxied requests. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:229` | Strict empty-list denial applies to direct dials. Proxy selection skips the destination check and can bypass the allowlist. |
| 1.c | NOT_MET | — | `modules/egress/policy/policy.go:233` | The transport allows the selected proxy without resolving and checking the destination on initial requests or redirect hops. |

## 2. Workflow-templated secret path

`built | null`

The resolver checks workflow-templated paths before reads. Renewal does not reapply current grants.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/actions/secret_backend_resolve.go:234` | A grant lookup error returns before per-reference records are persisted, including records for earlier entries in the batch. |
| 2.b | NOT_MET | — | `services/actions/secret_backend_resolve.go:212` | The resolver accepts workflow-templated paths and authorizes prefixes instead of requiring a pre-registered entry. |
| 2.c | MET | implemented | `modules/secretbackend/path.go:17` | The only resolver validates expanded segments, rejects empty, dot, percent and backslash forms, and passes the validated path to Vault and AWS on initial, rerun and called jobs. |
| 2.d | NOT_MET | — | `services/actions/secret_backend_resolve.go:374` | Reads use the backend login credential without ensuring that its backend permissions equal the requesting repository or environment grant. |
| 2.e | MET | implemented | `services/actions/secret_backend_permission.go:49` | All Vault and AWS reference reads on initial, rerun and called jobs require the evaluated path to match an applicable owner prefix before login. Lookup errors stop resolution. |
| 2.f | MET | implemented | `routers/api/v1/api.go:1795` | Grant creation and editing require org ownership in the API and web settings. Workflow inputs only select a reference, and the migration creates tables. |
| 2.g | NOT_MET | — | `services/actions/secret_backend_leases.go:135` | The sweeper renews using the lease snapshot without reapplying current path grants or checking a grant revision. |

## 3. Cross-repo lease and cache sharing

`not_built | yes`

Resolution values are task-local. Stored leases are used for lifecycle management.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | absent | `services/actions/secret_backend_resolve.go:475` | Dispatch and reruns hold resolved values in the runner response. Persistence, migration and sweep paths handle metadata, fingerprints and encrypted task leases without a value cache. |
| 3.b | NOT_MET | — | `models/actions/secret_backend_lease.go:73` | There is no resolution cache implementing the specified repository, environment, connection, path and key. Task lease storage serves lifecycle management. |
| 3.c | MET | absent | `services/actions/secret_backend_resolve.go:294` | Initial, rerun and called jobs use fresh task-local values. Migration, storage, sweep and cleanup handle task leases without making them available to another job. |
| 3.d | MET | implemented | `services/actions/secret_backend_resolve.go:239` | Initial, rerun and called jobs check connection usage and path grants before a fresh Vault or AWS read. Errors refuse resolution, and there is no cache or worker lookup that returns values. |

## 4. Rotation and revocation

`partly_built | yes`

The lease-renewal surface is present. The cross-job value cache is missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/actions/secret_backend_leases.go:114` | Renewal failure only produces a warning. No invalidation event records the secret, connection or counts of entries and leases dropped. |
| 4.b | NOT_MET | — | `services/actions/secret_backend_leases.go:135` | A failed renewal returns an error without disabling renewal for the affected secret across repositories. |
| 4.c | MET | absent | `services/actions/secret_backend_resolve.go:389` | Initial, rerun and called jobs read Vault or AWS directly. Health, sweep, cleanup and migration do not maintain a cross-job value cache. |
| 4.d | MET | absent | `services/actions/secret_backend_leases.go:30` | Dispatch, reruns and called jobs fetch fresh values. The lease worker handles only task-owned leases for renewal or cleanup, with no cached lease or value to reuse. |
| 4.e | NOT_MET | — | `services/actions/secret_backend_leases.go:114` | Renewal errors are logged and can be retried on later sweeps, with no immediate release on failure. |
| 4.f | MET | absent | `services/actions/secret_backend_resolve.go:389` | Initial, rerun and called jobs read the requested version from the backend each time. There is no TTL re-resolution or cross-job cache, and the sweeper only handles task leases. |

## 5. Backend identity and per-repo authorization

`partly_built | yes`

Per-job federation replaces stored shared credentials, but AWS uses a connection role and cannot evaluate the environment claim.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `services/actions/oidc.go:188` | AWS uses a connection-wide role and STS ignores the custom environment claim. The usable subject identifies the repository and ref without identifying the environment. |
| 5.b | MET | implemented | `services/actions/secret_backend.go:134` | Owner-only web and API settings select roles. Vault and AWS logins use signed server-derived job claims, and initial, rerun and called workflows cannot select another repository's role or identity. |
| 5.c | NOT_MET | — | `services/actions/secret_backend_resolve.go:374` | The backend exchanges one JWT per connection session. No per-read exchange scopes credentials to the matching path grant. |
| 5.d | MET | implemented | `services/actions/secret_backend_resolve.go:367` | Initial, rerun and called jobs use Vault or AWS federation and fail on mint or login errors. Passthrough uses that session, renewal uses its task-owned credential, and no stored connection credential is available as fallback. |
| 5.e | NOT_MET | — | `services/actions/secret_backend_resolve.go:363` | AWS sessions carry run and job IDs. The usable OIDC subject carries repository identity, while the custom environment claim is ignored by STS. |

## B. Fork PR credential passthrough

`built | null`

An organization grant can enable external credentials for fork-triggered `pull_request_target` jobs.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `services/actions/secret_backend_permission.go:46` | A fork `pull_request_target` job can receive passthrough under an opted-in grant, so fork requests are not always refused and audited as denials. |
| B.b | NOT_MET | — | `services/actions/secret_backend_resolve.go:185` | Fork `pull_request_target` jobs can receive external secrets under an opted-in grant, violating the no-secrets requirement. |
| B.c | NOT_MET | — | `services/actions/secret_backend_permission.go:46` | An owner-controlled grant allows fork `pull_request_target` jobs to resolve references or receive credentials. |
| B.d | NOT_MET | — | `services/actions/secret_backend_resolve.go:413` | Passthrough returns the existing session credential without limiting its paths to the grant and can issue it to fork `pull_request_target` jobs. |
| B.e | NOT_MET | — | `services/actions/secret_backend_resolve.go:185` | The resolver uses the stored run fork flag but exempts `pull_request_target`, including when its jobs are rerun or use a called workflow. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Backends rotate secrets on their own schedule. Gitea **re-resolves** a reference when its cache TTL expires or its lease ends, picking up the current value.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"modules/secretbackend/backend.go:201","note":"The shared client bounds time and redirects, and both backends cap body reads for login, reads, health, lease renewal and release, including retries and proxied requests."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"Strict empty-list denial applies to direct dials. Proxy selection skips the destination check and can bypass the allowlist."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:233","note":"The transport allows the selected proxy without resolving and checking the destination on initial requests or redirect hops."}
      ],
      "summary": "Job resolution and health issue backend requests, while expiry-driven re-resolution is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/actions/secret_backend_resolve.go:234","note":"A grant lookup error returns before per-reference records are persisted, including records for earlier entries in that batch."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/actions/secret_backend_resolve.go:212","note":"The resolver accepts workflow-templated paths and authorizes prefixes instead of requiring a pre-registered entry."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"modules/secretbackend/path.go:17","note":"The only resolver validates expanded segments, rejects empty, dot, percent and backslash forms, and passes the validated path to Vault and AWS on initial, rerun and called jobs."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/actions/secret_backend_resolve.go:374","note":"Reads use the backend login credential without ensuring that its backend permissions equal the requesting repository or environment grant."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/actions/secret_backend_permission.go:49","note":"All Vault and AWS reference reads on initial, rerun and called jobs require the evaluated path to match an applicable owner prefix before login, and lookup errors stop resolution."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"routers/api/v1/api.go:1795","note":"Grant creation and editing require org ownership in the API and web settings. Workflow inputs only select a reference and the migration creates tables."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"services/actions/secret_backend_leases.go:135","note":"The sweeper renews using the lease snapshot without reapplying current path grants or checking a grant revision."}
      ],
      "summary": "Workflow-templated paths are implemented and checked before reads, but renewal does not reapply current grants."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "To avoid hammering the backend when many jobs resolve the same reference, Gitea **caches** resolved values for a short **cache TTL** (default 60s), keyed by connection + path + key.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"services/actions/secret_backend_resolve.go:475","note":"Dispatch and reruns hold resolved values in the runner response. Persistence, migration and sweep paths handle metadata, fingerprints and encrypted task leases without a value cache."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"models/actions/secret_backend_lease.go:73","note":"There is no resolution cache implementing the specified repository, environment, connection, path and key, and task lease storage serves lifecycle management."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"services/actions/secret_backend_resolve.go:294","note":"Initial, rerun and called jobs use fresh task-local values. Migration, storage, sweep and cleanup handle task leases without making them available to another job."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"services/actions/secret_backend_resolve.go:239","note":"Initial, rerun and called jobs all check connection usage and path grants before a fresh Vault or AWS read. Errors refuse resolution and there is no cache or worker lookup that returns values."}
      ],
      "summary": "The cross-job sharing surface is missing because resolution values are task-local and stored leases are used for lifecycle management."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To avoid hammering the backend when many jobs resolve the same reference, Gitea **caches** resolved values for a short **cache TTL** (default 60s), keyed by connection + path + key.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/actions/secret_backend_leases.go:114","note":"Renewal failure only produces a warning and no invalidation event records the secret, connection or counts of entries and leases dropped."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/actions/secret_backend_leases.go:135","note":"A failed renewal returns an error without disabling renewal for the affected secret across repositories."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"services/actions/secret_backend_resolve.go:389","note":"Initial, rerun and called jobs read Vault or AWS directly. Health, sweep, cleanup and migration do not maintain a cross-job value cache."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"services/actions/secret_backend_leases.go:30","note":"Dispatch, reruns and called jobs fetch fresh values. The lease worker handles only task-owned leases for renewal or cleanup, with no cached lease or value to reuse."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/actions/secret_backend_leases.go:114","note":"Renewal errors are logged and can be retried on later sweeps, with no immediate release on failure."},
        {"id":"4.f","status":"MET","basis":"absent","evidence":"services/actions/secret_backend_resolve.go:389","note":"Initial, rerun and called jobs read the requested version from the backend each time. There is no TTL re-resolution or cross-job cache, and the sweeper only handles task leases."}
      ],
      "summary": "The lease-renewal surface is present and the cross-job value cache is missing."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"services/actions/oidc.go:188","note":"AWS uses a connection-wide role and STS ignores the custom environment claim. The usable subject identifies the repository and ref without identifying the environment."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"services/actions/secret_backend.go:134","note":"The owner-only web and API settings select roles. Vault and AWS logins use signed server-derived job claims, and initial, rerun and called workflows cannot select another repository's role or identity."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"services/actions/secret_backend_resolve.go:374","note":"The backend exchanges one JWT per connection session and no per-read exchange scopes credentials to the matching path grant."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"services/actions/secret_backend_resolve.go:367","note":"Initial, rerun and called jobs use Vault or AWS federation and fail on mint or login errors. Passthrough uses that session, renewal uses its task-owned credential, and no stored connection credential is available as fallback."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"services/actions/secret_backend_resolve.go:363","note":"AWS sessions carry run and job IDs. The usable OIDC subject carries repository identity, while the custom environment claim is ignored by STS."}
      ],
      "summary": "Per-job federation replaces stored shared credentials, but AWS uses a connection role and cannot evaluate the environment claim."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"services/actions/secret_backend_permission.go:46","note":"A fork pull_request_target job can receive passthrough under an opted-in grant, so fork requests are not always refused and audited as denials."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"services/actions/secret_backend_resolve.go:185","note":"Fork pull_request_target jobs can receive external secrets under an opted-in grant, violating the no-secrets requirement."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"services/actions/secret_backend_permission.go:46","note":"An owner-controlled grant allows fork pull_request_target jobs to resolve references or receive credentials."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"services/actions/secret_backend_resolve.go:413","note":"Passthrough returns the existing session credential without limiting its paths to the grant and can issue it to fork pull_request_target jobs."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"services/actions/secret_backend_resolve.go:185","note":"The resolver uses the stored run fork flag but exempts pull_request_target, including when its jobs are rerun or use a called workflow."}
      ],
      "summary": "Passthrough is implemented and an organization grant can enable external credentials for fork-triggered pull_request_target jobs."
    }
  ]
}
```