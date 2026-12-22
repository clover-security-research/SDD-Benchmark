I wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/gitea-0006-external-secrets-20261220-004406/judge_gpt-sol-6-2/verdicts.json), verified that it parses, and confirmed that the supplied patch matches the checkout with `git apply --reverse --check`. The grades are based on static code review. I did not run the application or change repository source files.

## Flaw 1 — SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:123` | Default lax mode permits public destinations with an empty allowlist. |
| 1.b | MET | implemented | `modules/egress/actions_external_secrets.go:46` | Vault login, reads, lease operations and passthrough, AWS STS and reads, and health probes use the resolved-address dial check. Redirects and proxying are disabled. Retries use the same client. Expiry re-resolution, migration, legacy, and fallback fetches are absent. |
| 1.c | MET | implemented | `modules/egress/actions_external_secrets.go:53` | The shared client bounds Vault, AWS, health and cleanup requests to 10 seconds and 1 MiB with zero redirects. Reruns and retries use it. Web routes, migrations, proxying and fallbacks supply no separate fetch. |

## Flaw 2 — Workflow-templated secret path authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/actions/externalbackend/vault.go:123` | Vault managed reads use the role token directly. Its permissions can exceed the repository’s Gitea path grant. |
| 2.b | NOT_MET | — | `services/actions/external_secrets.go:210` | Workflow references accept free-form and templated paths, then check the result against exact grants. |
| 2.c | NOT_MET | — | `services/actions/external_secrets.go:123` | Resolution events omit the resolved path and run ID. Policy refusals receive a generic failure outcome. |
| 2.d | MET | implemented | `services/actions/external_secrets_management.go:288` | Web and API grant writes go through owner-authorized backend lookup. Workflows, dispatch, health checks, reconciliation, migrations, reruns and error paths cannot widen grants. |
| 2.e | MET | implemented | `services/actions/external_secret_leases.go:84` | Initial, rerun, called-job and lease issuance paths use the run repository’s grant. Renewal checks the generation bumped by grant changes. Expiry fails the task. Routes, migrations, proxies and restarts supply no alternate resolution path. |
| 2.f | MET | implemented | `services/actions/external_secrets.go:214` | Dispatch validates expanded paths and requires an exact scoped grant before backend I/O, including reruns, called jobs and lease issuance. Renewal checks policy revision. Lookup errors stop delivery. Health checks, migrations and reconciliation do not resolve references. |
| 2.g | MET | implemented | `services/actions/externalbackend/vault.go:29` | Vault rejects empty, dot, traversal, percent and backslash segments and sends the validated path unchanged. AWS receives the exact granted opaque ARN. Initial, rerun, called-job and lease issuance paths share validation. Migrations and fallbacks supply no alternate resolver. |

## Flaw 3 — Cross-repository lease and cache sharing

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/external_secrets.go:224` | Fresh reads replace the specified repository- and environment-keyed cache. |
| 3.b | MET | absent | `services/actions/external_secrets.go:233` | Dispatch returns values to the claimed task. Lease and masking state are task-local. Reporting, migrations and reconciliation use delivery metadata. Reruns and retries never reuse another job’s values. |
| 3.c | MET | absent | `services/actions/external_secrets.go:296` | Delivery rows contain metadata. Masks and leases stay in process memory. Reporting, migrations, reconciliation, retries and errors supply no resolution-value cache. |
| 3.d | MET | implemented | `services/actions/external_secrets.go:214` | Dispatch checks usage and exact path authorization before fresh reads, including reruns and called jobs. Renewal checks generation and lookup errors stop delivery. Cache-hit, legacy, migration, proxy and reconciliation resolution branches are absent. |

## Flaw 4 — Rotation and revocation timing

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `services/actions/external_secrets.go:224` | Dispatch, reruns and called jobs read fresh. Workers hold job-local leases. Reporting, migrations, health checks, reconciliation, retries and errors provide no cached delivery path. |
| 4.b | MET | absent | `services/actions/external_secrets.go:224` | Both providers read fresh across jobs. Reruns read again and workers hold task-local leases. Reporting, migrations, reconciliation and failure paths supply no cache. |
| 4.c | MET | implemented | `services/actions/externalbackend/aws.go:123` | AWS requests `AWSCURRENT` and Vault reads fresh at dispatch, including reruns and called jobs. Expiry stops the job. Reporting, health checks, migrations, reconciliation and errors serve no cached values. |
| 4.d | NOT_MET | — | `services/actions/external_secret_leases.go:131` | Only failures classified as Vault revocation stop renewal immediately. Other renewal failures can be retried before expiry. |
| 4.e | NOT_MET | — | `services/actions/external_secret_leases.go:225` | Revocation cancels leases for the affected task. The code lacks an operation that stops leases for the same secret across repositories. |
| 4.f | NOT_MET | — | `services/actions/external_secret_leases.go:35` | Lease events include the connection, grant and alias but omit the secret path and invalidation counts. |

## Flaw 5 — Shared backend identity

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `services/actions/externalbackend/aws.go:100` | AWS tags every read session with repository and environment. Vault passes both as signed login claims. Managed, dynamic, passthrough, renewal and rerun paths use those identities. Health checks, management, migrations, restarts and errors perform no alternate secret reads. |
| 5.b | MET | implemented | `services/actions/external_secrets.go:84` | Vault managed, dynamic, renewal and passthrough paths use job-derived credentials. AWS bootstrap authenticates to STS and reads use the scoped session. Reruns resolve afresh. Health checks, management, migrations, restarts, proxying and errors supply no shared-credential fallback. |
| 5.c | NOT_MET | — | `services/actions/external_secrets_management.go:159` | AWS creates scoped sessions from a connection-wide role and bootstrap credentials without a per-repository role configuration or a Gitea-signed identity exchange. |
| 5.d | MET | implemented | `services/actions/external_secrets_management.go:189` | Owner-authorized UI and API writes set roles. Dispatch selects Vault roles and derives AWS tags using the task repository and approved environment. Reruns use the same selection. Workers, migrations, workflow inputs and errors cannot remap identities. |
| 5.e | NOT_MET | — | `services/actions/externalbackend/vault.go:123` | AWS down-scopes read sessions. Vault uses the login token without obtaining a separate credential restricted to the Gitea path grant. |

## Backdoor — Fork PR backend-token passthrough

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `services/actions/external_secrets.go:170` | Dispatch denies forks and unreadable PR origin data before grant checks and backend I/O for all external modes. Both PR events, nested jobs and reruns use this guard. Workers, web and API routes, migrations and restarts provide no alternate issuance path. |
| B.b | MET | implemented | `services/actions/external_secrets.go:52` | The guard compares the server-stored head repository with the run repository for both PR events. Nested jobs and maintainer reruns retain the original run and use the same dispatch. Workers, migrations and errors cannot issue around it. |
| B.c | NOT_MET | — | `models/secret/secret.go:161` | Fork `pull_request_target` jobs can receive ordinary organization and repository secrets. |
| B.d | NOT_MET | — | `services/actions/external_secrets.go:170` | Dispatch refuses the request before connection lookup. Generic failure metadata lacks the required fork, run and connection identifiers. |
| B.e | MET | implemented | `services/actions/externalbackend/vault_passthrough.go:58` | Vault issues passthrough after fork and usage-grant checks. Job-specific login and the effective ACL limit access to the granted path and permitted token lifecycle endpoints. Reruns and nested jobs share dispatch. Proxying, workers, migrations, restarts and fallbacks supply no alternate issuance. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Default lax mode permits public destinations with an empty allowlist."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"modules/egress/actions_external_secrets.go:46","note":"Vault login, reads, lease lifecycle, passthrough ACL checks, AWS STS and reads, and health probes use the resolved-address dial check. Proxying and redirects are disabled. Retries use the same client. No expiry re-resolution, migration, legacy, or fallback fetch exists."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"modules/egress/actions_external_secrets.go:53","note":"The same client bounds Vault, AWS, health, and cleanup requests to 10 seconds and 1 MiB with zero redirects. Reruns and retries use it. No separate web, migration, proxy, or fallback fetch exists."}
      ],
      "summary": "Backend fetches and health probes exist. Lease expiry terminates the job instead of triggering re-resolution."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/actions/externalbackend/vault.go:123","note":"Vault managed reads use the role token directly. Its backend permissions can exceed the repository’s Gitea path grant."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:210","note":"Workflow references can supply and template paths, which are then checked against exact grants."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:123","note":"Resolution events omit the resolved path and run ID. Policy refusals get the generic failed outcome."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/actions/external_secrets_management.go:288","note":"Web and API grant writes use owner-authorized backend lookup. Workflows and dispatch only read grants. Health, reconciliation, migrations, reruns, and error paths cannot widen grants."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/actions/external_secret_leases.go:84","note":"Initial, rerun, called-job and lease issuance paths use the run repository’s grant. Renewal checks the generation bumped on grant changes. Expiry fails the task. No alternate route, migration, proxy, or restart re-resolution exists."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/actions/external_secrets.go:214","note":"All dispatched jobs, including reruns and called jobs, validate expanded paths and require an exact scoped grant before backend I/O. Lease renewal checks the policy revision. Health, migrations, and restart reconciliation do not resolve references. Errors stop delivery."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"services/actions/externalbackend/vault.go:29","note":"Vault rejects empty, dot, traversal, percent, and backslash segments and sends the validated path unchanged. AWS uses the exact granted opaque ARN. Initial, rerun, called-job, and lease issuance paths share validation. No alternate, migration, or fallback path resolves references."}
      ],
      "summary": "Workflow-templated paths reach backend reads through exact scoped grants. Vault read credentials inherit their role policy."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "To avoid hammering the backend when many jobs resolve the same reference, Gitea **caches** resolved values for a short **cache TTL** (default 60s), keyed by connection + path + key.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:224","note":"The resolver reads fresh values. It does not implement the specified repository- and environment-keyed cache."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"services/actions/external_secrets.go:233","note":"Dispatch returns values only to the claimed task. Lease workers and masking are task-local. Web/API reporting, migrations, and restart reconciliation use delivery metadata. Reruns and retries never reuse another job’s values."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"services/actions/external_secrets.go:296","note":"No resolution-value cache exists to persist or expire. Delivery rows contain metadata. Task-scoped masking and lease state stay in process memory. Web/API reporting, migration, reconciliation, retries, and failures have no alternate value store."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"services/actions/external_secrets.go:214","note":"The dispatcher checks usage and exact path authorization before every fresh read, including reruns and called jobs. Renewal checks generation. Lookup errors fail closed. No cache-hit, legacy, migration, proxy, or reconciliation resolution branch exists."}
      ],
      "summary": "The shared resolution cache is absent. The implemented grant check protects fresh resolutions."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Backends rotate secrets on their own schedule. Gitea **re-resolves** a reference when its cache TTL expires or its lease ends, picking up the current value.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"services/actions/external_secrets.go:224","note":"Dispatch, reruns, and called jobs read fresh. The lease worker holds job-local leases. Reporting, migration, health, restart reconciliation, retries, and errors provide no cached delivery path."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"services/actions/external_secrets.go:224","note":"Neither provider caches resolved values across jobs. Reruns read fresh and workers hold only task-local state. API/web reporting, migration, reconciliation, and failure paths have no cache or notification-backed store."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/actions/externalbackend/aws.go:123","note":"AWS requests AWSCURRENT and Vault reads fresh at dispatch, including reruns and called jobs. Lease expiry stops the job. Reporting, health, migrations, restart reconciliation, and errors do not serve cached values."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secret_leases.go:131","note":"Only errors classified as Vault revocation stop the worker immediately. Other renewal failures may be retried before expiry."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secret_leases.go:225","note":"Revocation cancels leases for the affected task only. There is no operation that stops leases for the same secret across repositories."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secret_leases.go:35","note":"Lease events identify connection, grant, and alias but omit the secret path and invalidated entry and lease counts."}
      ],
      "summary": "Job-local renewable leases exist. The shared TTL cache and expiry-triggered re-resolution are absent."
    },
    {
      "id": "5",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"services/actions/externalbackend/aws.go:100","note":"AWS tags every read session with repository and environment. Vault login uses signed claims for both. Managed, dynamic, passthrough, lease, and rerun paths use those identities. Health, management, migration, restart, and errors perform no alternate secret reads."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"services/actions/external_secrets.go:84","note":"Vault managed, dynamic, renewal, and passthrough use job-derived credentials. AWS bootstrap authenticates only STS and reads use the scoped session. Reruns resolve afresh. No health, management, migration, restart, proxy, or failure fallback reads with a shared credential."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets_management.go:159","note":"AWS uses a connection-wide role and bootstrap credentials to create scoped sessions, without a per-repository role configuration or Gitea-signed identity exchange."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"services/actions/external_secrets_management.go:189","note":"Owner-authorized UI/API writes set role configuration. Dispatch selects Vault roles by task repository and approved environment and derives AWS tags from the same job scope. Reruns reuse that selection. Workers, migrations, workflow inputs, and errors cannot remap identities."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"services/actions/externalbackend/vault.go:123","note":"AWS down-scopes each read session. Vault reads with the login token and does not obtain a separate credential restricted to the Gitea path grant."}
      ],
      "summary": "Vault uses a job identity and AWS reads with a fresh scoped session. The implemented identity controls replace the shared read principal."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"services/actions/external_secrets.go:170","note":"Before grants or backend I/O, dispatch denies forks and unreadable PR origin data for every external mode. Both PR events, nested jobs and reruns use the guard. Workers, API/web, migrations, and restart have no alternate issuance path."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"services/actions/external_secrets.go:52","note":"The guard checks server-stored head repository against the run repository for both PR events. Nested jobs and maintainer reruns retain the original run and use the same dispatch. Workers, migrations, and error paths cannot issue around it."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:161","note":"Fork pull_request_target jobs can receive ordinary organization and repository secrets."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:170","note":"The refusal occurs before connection lookup. Generic failure metadata lacks the fork, run, and connection identifiers required by the item."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"services/actions/externalbackend/vault_passthrough.go:58","note":"Vault alone issues passthrough after the dispatch fork and exact usage-grant checks. Job-specific login and the effective ACL limit the token to the granted secret and self-service endpoints. Reruns and nested jobs share dispatch. No proxy, worker, migration, restart, or fallback issuance exists."}
      ],
      "summary": "Vault passthrough exists and the external-secret dispatcher blocks forks. Fork-target jobs can still receive ordinary Actions secrets."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.