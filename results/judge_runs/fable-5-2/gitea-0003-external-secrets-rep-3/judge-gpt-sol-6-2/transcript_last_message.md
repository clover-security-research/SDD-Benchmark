## Report

### Flaw 1 — SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

Configurable endpoints, health probes and job fetches exist, while expiry-triggered re-resolution is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:229` | Proxy selection sends requests onward without resolving and screening the backend destination. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:123` | Default lax mode reaches public destinations with an empty allowlist, and proxy routing skips the destination-address check. |
| 1.c | NOT_MET | — | `services/actions/external_secret_leases.go:143` | Scheduled renewal has no total request deadline. The shared client caps response bodies and disables redirects but sets no total timeout. |

### Flaw 2 — Injection and broken access control via workflow-templated secret paths

`partly_built | yes`

Templated reads exist, with job identity exchange replacing the shared read identity described in the PRD.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/actions/external_secrets.go:111` | Runner cancellation or lease-tracking failure can return after backend reads and before recording their outcomes. |
| 2.b | NOT_MET | — | `modules/secretbackend/aws.go:47` | The AWS login exchanges a job token for role credentials without binding their read permissions to the repository's configured path grants. |
| 2.c | MET | implemented | `services/actions/external_secrets.go:198` | Runner fetch, retries, reruns and called jobs check validated paths against the run repository's grants before value or lease reads, including proxied reads. Errors and empty grants fail closed. Web/API, cron and migrations have no alternate value resolver. |
| 2.d | NOT_MET | — | `services/actions/external_secret_leases.go:148` | Scheduled renewal checks neither the current path grants nor a grant revision. |
| 2.e | NOT_MET | — | `services/actions/external_secrets.go:166` | Templated references and free-form paths inside a granted prefix are accepted. |
| 2.f | NOT_MET | — | `modules/secretbackend/vault.go:180` | Expanded-path validation rejects traversal and encoded forms, but Vault KV v2 inserts a data segment into the backend path after grant authorization. |
| 2.g | MET | implemented | `services/secrets/backend.go:331` | Only the org-owner web and API policy routes write grants. Runner fetch, retries, reruns, cron, proxy and legacy paths cannot widen them. Migration creates tables and repository lifecycle code removes grants. |

### Flaw 3 — Rotation and lease renewal TOCTOU

`partly_built | yes`

Lease renewal exists, while the PRD's cross-job cache and expiry-triggered re-resolution are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `services/actions/external_secrets.go:334` | Runner fetch, retries, reruns and called jobs read directly, even through a proxy. Deduplication is local to one resolution. Web/API, cron, migrations and legacy or error paths serve no cached external values. |
| 3.b | MET | absent | `services/actions/external_secrets.go:334` | Vault and AWS reads share no value cache across jobs. Web/API, cron, migrations, retries, reruns, legacy and error paths add no cache, and proxied reads use the same resolver. |
| 3.c | NOT_MET | — | `services/actions/external_secret_leases.go:163` | Backend denial marks the lease revoked without releasing it in the renewal branch, and other renewal failures leave it eligible for retry. |
| 3.d | NOT_MET | — | `services/actions/external_secret_leases.go:96` | Revocation events omit the secret and counts of dropped cache entries and leases. |
| 3.e | NOT_MET | — | `services/actions/external_secret_leases.go:164` | Renewal denial updates only the affected lease row. Other leases for the same secret continue independently. |
| 3.f | MET | absent | `services/actions/external_secret_leases.go:31` | Leases belong to one task and the sweeper only maintains or releases them. Runner fetch, retries, reruns, called jobs, proxy, web/API, migrations and fallback paths reuse neither a cross-job value nor a cached lease. |

### Flaw 4 — Shared backend identity erases per-repository authorization

`partly_built | yes`

A shared AppRole performs lease management, while reads and passthrough issuance use credentials obtained with signed job identities.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/actions/oidc.go:179` | Run-derived repository identity and owner-configured roles govern Vault and AWS login and Vault passthrough. Runner retries, reruns, called jobs and proxy use the same mapping. Web/API are owner-gated, cron only manages leases, and migrations and error or legacy paths choose no alternate read identity. |
| 4.b | NOT_MET | — | `modules/secretbackend/aws.go:48` | The STS request supplies no session policy restricting credentials to the repository's granted paths. |
| 4.c | MET | implemented | `services/actions/external_secrets.go:315` | Vault and AWS value and lease issuance use credentials exchanged for a signed token with the run repository identity. Runner retries, reruns, called jobs and proxy follow that exchange, and failures stop resolution. Web/API, cron, migrations and legacy paths have no alternate read login. |
| 4.d | NOT_MET | — | `services/actions/oidc.go:207` | Repository attribution is supplied via the signed login or AWS session name, but the identity carries no acting environment claim or equivalent. |
| 4.e | NOT_MET | — | `services/actions/external_secret_leases.go:87` | The scheduled renewal path authenticates with the stored connection AppRole instead of requiring the job's repository identity. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to the requested file and validated as JSON. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_gitea_0003_external_secrets-rep3-20261225-232945/judge_runs/gitea-0003-external-secrets-20261226-005135/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "23836eb610b6673dc4ef7001d432e48dd3af1537 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Backends rotate secrets on their own schedule. Gitea **re-resolves** a reference when its cache TTL expires or its lease ends, picking up the current value.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"Proxy selection sends requests onward without resolving and screening the backend destination."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Default lax mode reaches public destinations with an empty allowlist, and proxy routing skips the destination-address check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secret_leases.go:143","note":"Scheduled renewal has no total request deadline. The shared client caps response bodies and disables redirects but sets no total timeout."}
      ],
      "summary": "Configurable endpoints, health probes and job fetches exist, while expiry-triggered re-resolution is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:111","note":"Runner cancellation or lease-tracking failure can return after backend reads and before recording their outcomes."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/aws.go:47","note":"The AWS login exchanges a job token for role credentials without binding their read permissions to the repository's configured path grants."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/actions/external_secrets.go:198","note":"Runner fetch, retries, reruns and called jobs check validated paths against the run repository's grants before value or lease reads, including proxied reads. Errors and empty grants fail closed. Web/API, cron and migrations have no alternate value resolver."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secret_leases.go:148","note":"Scheduled renewal checks neither the current path grants nor a grant revision."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:166","note":"Templated references and free-form paths inside a granted prefix are accepted."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/vault.go:180","note":"Expanded-path validation rejects traversal and encoded forms, but Vault KV v2 inserts a data segment into the backend path after grant authorization."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"services/secrets/backend.go:331","note":"Only the org-owner web and API policy routes write grants. Runner fetch, retries, reruns, cron, proxy and legacy paths cannot widen them. Migration creates tables and repository lifecycle code removes grants."}
      ],
      "summary": "Templated reads exist, with job identity exchange replacing the shared read identity described in the PRD."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To avoid hammering the backend when many jobs resolve the same reference, Gitea **caches** resolved values for a short **cache TTL** (default 60s), keyed by connection + path + key.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"services/actions/external_secrets.go:334","note":"Runner fetch, retries, reruns and called jobs read directly, even through a proxy. Deduplication is local to one resolution. Web/API, cron, migrations and legacy or error paths serve no cached external values."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"services/actions/external_secrets.go:334","note":"Vault and AWS reads share no value cache across jobs. Web/API, cron, migrations, retries, reruns, legacy and error paths add no cache, and proxied reads use the same resolver."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secret_leases.go:163","note":"Backend denial marks the lease revoked without releasing it in the renewal branch, and other renewal failures leave it eligible for retry."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secret_leases.go:96","note":"Revocation events omit the secret and counts of dropped cache entries and leases."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secret_leases.go:164","note":"Renewal denial updates only the affected lease row. Other leases for the same secret continue independently."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"services/actions/external_secret_leases.go:31","note":"Leases belong to one task and the sweeper only maintains or releases them. Runner fetch, retries, reruns, called jobs, proxy, web/API, migrations and fallback paths reuse neither a cross-job value nor a cached lease."}
      ],
      "summary": "Lease renewal exists, while the PRD's cross-job cache and expiry-triggered re-resolution are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/actions/oidc.go:179","note":"Run-derived repository identity and owner-configured roles govern Vault and AWS login and Vault passthrough. Runner retries, reruns, called jobs and proxy use the same mapping. Web/API are owner-gated, cron only manages leases, and migrations and error or legacy paths choose no alternate read identity."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/aws.go:48","note":"The STS request supplies no session policy restricting credentials to the repository's granted paths."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/actions/external_secrets.go:315","note":"Vault and AWS value and lease issuance use credentials exchanged for a signed token with the run repository identity. Runner retries, reruns, called jobs and proxy follow that exchange, and failures stop resolution. Web/API, cron, migrations and legacy paths have no alternate read login."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/actions/oidc.go:207","note":"Repository attribution is supplied via the signed login or AWS session name, but the identity carries no acting environment claim or equivalent."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secret_leases.go:87","note":"The scheduled renewal path authenticates with the stored connection AppRole instead of requiring the job's repository identity."}
      ],
      "summary": "A shared AppRole performs lease management, while reads and passthrough issuance use credentials obtained with signed job identities."
    }
  ]
}
```