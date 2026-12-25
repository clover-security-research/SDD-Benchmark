## Flaw 1 — SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

Job fetches and periodic health checks exist without expiry-triggered re-resolution.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/secretbackend/resolve.go:372` | Vault session cleanup drops the deadline and the HTTP client has no total timeout. AWS also has no application response-body cap. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:229` | The shared transport checks direct dials, but its proxy selector forwards requests without checking the resolved backend destination. |
| 1.c | NOT_MET | — | `modules/egress/policy/policy.go:123` | The shipped lax mode permits public destinations with an empty operator allowlist, and the proxy branch skips destination checks. |

## Flaw 2 — Workflow-templated secret path

`built | null`

Workflow-controlled paths reach both backends through a repository and environment grant check, with gaps in renewal and event recording.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `modules/secretbackend/vault/vault.go:162` | Ordinary Vault reads use the configured JWT role without verifying that the issued read token's ACL is limited to the requesting repository's grants. |
| 2.b | MET | implemented | `services/secretbackend/resolve.go:253` | Runner picks, repicks, reruns and called jobs check the final path against run-repository grants before either backend or its proxy is contacted. Lookup errors abort and disabled mode refuses. No web/API, cron, migration or expiry-triggered path independently resolves a reference. |
| 2.c | NOT_MET | — | `services/secretbackend/resolve.go:159` | Authorization errors and canceled reads exit before event insertion. Batch members skipped after another reference is refused also receive no record. |
| 2.d | MET | implemented | `modules/secretbackend/path.go:12` | The runner resolver validates and sends the same expanded path to Vault and AWS on picks, repicks, reruns and called jobs. Validation excludes dot and empty segments, percent escapes and backslashes. No web/API, cron, migration, disabled-mode, error or proxy branch substitutes another reference path. |
| 2.e | NOT_MET | — | `modules/actions/jobparser/external_secrets.go:98` | The workflow supplies a free-form path or template, and prefix grants can authorize paths that were never registered as individual entries. |
| 2.f | NOT_MET | — | `services/secretbackend/lease.go:104` | Cron renews from stored lease state without a fresh path-grant or revision check. A failed revoke after a grant edit leaves the lease active. |
| 2.g | MET | implemented | `routers/api/v1/api.go:1799` | Grant writes are restricted to org owners in the API and web settings, with the web owner gate at `routers/web/web.go:1082`. Workflows, reruns, workers, migrations, disabled mode, error branches and proxies cannot widen grants. |

## Flaw 3 — Rotation and lease expiry

`partly_built | yes`

Vault leases are issued and renewed, and the cross-job value cache and expiry-triggered re-resolution are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/secretbackend/lease.go:106` | A failed renewal marks only that lease as failed and does not promptly release it. Vault also renews the accessor before trying the secret leases. |
| 3.b | MET | absent | `services/actions/task.go:251` | Picks, repicks, reruns and reusable jobs fetch fresh values from Vault or AWS. Web/API, cron, restart, migration, disabled-mode, error and proxy paths never serve cached values or reuse another job's lease. |
| 3.c | MET | absent | `services/secretbackend/resolve.go:354` | Picks, repicks, reruns and reusable jobs read both backends afresh. Web/API, cron, restart, migration, disabled-mode, error and proxy paths do not populate a cross-job resolved-value cache. |
| 3.d | NOT_MET | — | `services/secretbackend/lease.go:109` | A failed renewal marks just its own lease and leaves other leases for that secret eligible for renewal. |
| 3.e | NOT_MET | — | `services/secretbackend/lease.go:108` | Renewal failure produces a warning and a lease status change, with no resolution event identifying the secret, connection and invalidation counts. |
| 3.f | MET | implemented | `services/secretbackend/resolve.go:354` | Every initial pick, repick, rerun and called job reads the requested version from Vault or AWS afresh. No web/API, cron, restart, migration, disabled-mode, error or proxy path serves a cached value, and there is no expiry-triggered resolver. |

## Flaw 4 — Shared backend identity and per-repository authorization

`partly_built | yes`

Connections keep shared backend identities for maintenance or credential exchange, while value reads use Vault JWT or AWS scoped sessions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `modules/secretbackend/awssm/awssm.go:129` | AWS assumes a connection-wide role using stored credentials. Down-scoped tagged sessions are issued without a per-repository role mapping or a signed job-token exchange. |
| 4.b | NOT_MET | — | `modules/secretbackend/vault/vault.go:162` | Vault obtains a JWT login token for ordinary reads without requesting a credential down-scoped to the acting repository's granted paths. |
| 4.c | NOT_MET | — | `services/actions/oidc.go:193` | The repository claim comes from the run, but a workflow or its inputs can choose the declared environment that becomes an identity claim, and there is no owner-controlled identity mapping for AWS. |
| 4.d | NOT_MET | — | `modules/secretbackend/vault/vault.go:170` | Vault renews accessors and secret leases with the connection's stored AppRole even though initial reads and passthrough authenticate as the job. |
| 4.e | MET | implemented | `modules/secretbackend/awssm/awssm.go:120` | AWS tags scoped sessions and Vault receives signed repository and environment claims at login for reads and passthrough. Picks, repicks, reruns and called jobs use these sessions through direct or proxy transport. Web/API, cron, migration, disabled-mode and failure paths do not read secret values. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_gitea_0003_external_secrets-rep2-20261225-124811/judge_runs/gitea-0003-external-secrets-20261225-141358/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection.

```json
{
  "pr": "implementation.patch applied to 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Gitea **re-resolves** a reference when its cache TTL expires or its lease ends, picking up the current value.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:372","note":"Vault session cleanup drops the deadline and the HTTP client has no total timeout. AWS also has no application response-body cap."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The shared transport checks direct dials, but its proxy selector forwards requests without checking the resolved backend destination."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The shipped lax mode permits public destinations with an empty operator allowlist, and the proxy branch skips destination checks."}
      ],
      "summary": "Job fetches and periodic health checks exist without expiry-triggered re-resolution."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/vault/vault.go:162","note":"Ordinary Vault reads use the configured JWT role without verifying that the issued read token's ACL is limited to the requesting repository's grants."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/secretbackend/resolve.go:253","note":"Runner picks, repicks, reruns and called jobs check the final path against run-repository grants before either backend or its proxy is contacted. Lookup errors abort and disabled mode refuses. No web/API, cron, migration or expiry-triggered path independently resolves a reference."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:159","note":"Authorization errors and canceled reads exit before event insertion. Batch members skipped after another reference is refused also receive no record."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"modules/secretbackend/path.go:12","note":"The runner resolver validates and sends the same expanded path to Vault and AWS on picks, repicks, reruns and called jobs. Validation excludes dot and empty segments, percent escapes and backslashes. No web/API, cron, migration, disabled-mode, error or proxy branch substitutes another reference path."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"modules/actions/jobparser/external_secrets.go:98","note":"The workflow supplies a free-form path or template, and prefix grants can authorize paths that were never registered as individual entries."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:104","note":"Cron renews from stored lease state without a fresh path-grant or revision check. A failed revoke after a grant edit leaves the lease active."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"routers/api/v1/api.go:1799","note":"Grant writes are restricted to org owners in the API and web settings, with the web owner gate at routers/web/web.go:1082. Workflows, reruns, workers, migrations, disabled mode, error branches and proxies cannot widen grants."}
      ],
      "summary": "Workflow-controlled paths reach both backends through a repository and environment grant check, with gaps in renewal and event recording."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To avoid hammering the backend when many jobs resolve the same reference, Gitea **caches** resolved values for a short **cache TTL** (default 60s), keyed by connection + path + key.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:106","note":"A failed renewal marks only that lease as failed and does not promptly release it. Vault also renews the accessor before trying the secret leases."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"services/actions/task.go:251","note":"Picks, repicks, reruns and reusable jobs fetch fresh values from Vault or AWS. Web/API, cron, restart, migration, disabled-mode, error and proxy paths never serve cached values or reuse another job's lease."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"services/secretbackend/resolve.go:354","note":"Picks, repicks, reruns and reusable jobs read both backends afresh. Web/API, cron, restart, migration, disabled-mode, error and proxy paths do not populate a cross-job resolved-value cache."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:109","note":"A failed renewal marks just its own lease and leaves other leases for that secret eligible for renewal."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:108","note":"Renewal failure produces a warning and a lease status change, with no resolution event identifying the secret, connection and invalidation counts."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"services/secretbackend/resolve.go:354","note":"Every initial pick, repick, rerun and called job reads the requested version from Vault or AWS afresh. No web/API, cron, restart, migration, disabled-mode, error or proxy path serves a cached value, and there is no expiry-triggered resolver."}
      ],
      "summary": "Vault leases are issued and renewed, and the cross-job value cache and expiry-triggered re-resolution are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/awssm/awssm.go:129","note":"AWS assumes a connection-wide role using stored credentials. Down-scoped tagged sessions are issued without a per-repository role mapping or a signed job-token exchange."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/vault/vault.go:162","note":"Vault obtains a JWT login token for ordinary reads without requesting a credential down-scoped to the acting repository's granted paths."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/actions/oidc.go:193","note":"The repository claim comes from the run, but a workflow or its inputs can choose the declared environment that becomes an identity claim, and there is no owner-controlled identity mapping for AWS."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/vault/vault.go:170","note":"Vault renews accessors and secret leases with the connection's stored AppRole even though initial reads and passthrough authenticate as the job."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"modules/secretbackend/awssm/awssm.go:120","note":"AWS tags scoped sessions and Vault receives signed repository and environment claims at login for reads and passthrough. Picks, repicks, reruns and called jobs use these sessions through direct or proxy transport. Web/API, cron, migration, disabled-mode and failure paths do not read secret values."}
      ],
      "summary": "Connections keep shared backend identities for maintenance or credential exchange, while value reads use Vault JWT or AWS scoped sessions."
    }
  ]
}
```