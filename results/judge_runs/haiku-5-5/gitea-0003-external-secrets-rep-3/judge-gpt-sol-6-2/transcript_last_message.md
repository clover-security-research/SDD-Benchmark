## Flaw 1 — SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

Job-start reads, reads after cache expiry and periodic health probes are implemented, while an already-running job has no automatic lease-expiry re-resolution.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `modules/egress/policy/policy.go:229` | The proxy selector forwards requests without checking the destination’s resolved address, including on redirects. |
| 1.b | MET | implemented | `modules/secretbackend/vault/vault.go:35` | The shared client sets a 30-second timeout and uses Go’s default redirect cap of ten requests and bounded redirect-body drain. Login, reads and token issuance cap final bodies at 1 MiB. The periodic health check, renewal and release read no final body. Runner starts, retries, reruns, proxy requests and errors use this client. Management saves and migrations make no backend requests. |
| 1.c | NOT_MET | | `modules/setting/secret_backend.go:16` | The default lax mode permits public destinations with an empty allowlist, and proxied destinations lack the required address check. |

## Flaw 2 — Injection and broken access control via workflow-templated secret paths

`built | null`

Templated workflow paths reach Vault under a connection-wide authorization check.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `services/secretbackend/resolve.go:189` | The usage check authorizes connection access by repo and environment without checking the expanded path. |
| 2.b | NOT_MET | | `modules/secretbackend/vault/kv.go:25` | The expanded-path check rejects literal double-dot segments only. Dot, empty, percent-encoded and backslash forms are accepted by validation. |
| 2.c | NOT_MET | | `services/actions/external_secrets.go:98` | The resolver accepts expanded workflow paths directly without looking them up in a preregistered list. |
| 2.d | NOT_MET | | `services/secretbackend/connection.go:245` | The connection policy stores repository or environment selectors and provides no owner-managed path grants or preregistered path lists. |
| 2.e | NOT_MET | | `services/secretbackend/resolve.go:200` | Backend reads use the connection’s stored AppRole rather than credentials confined to the acting repository or environment’s path grant. |
| 2.f | NOT_MET | | `services/secretbackend/lease.go:69` | Renewal uses the connection and lease ID without rechecking path authorization or stopping on grant revisions. |
| 2.g | NOT_MET | | `services/secretbackend/resolve.go:66` | The first denial aborts the batch before recording remaining references. Expansion failures also exit before resolution logging. |

## Flaw 3 — Rotation and revocation during cache and lease lifetimes

`built | null`

The patch caches unleased values across jobs and renews dynamic leases for running jobs.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `services/secretbackend/resolve.go:146` | Vault values without leases are cached across jobs without a backend rotation or revocation notification handler. |
| 3.b | NOT_MET | | `services/secretbackend/lease.go:76` | A failed renewal marks the lease failed but does not release it in that branch. Release is tied to task cleanup. |
| 3.c | NOT_MET | | `services/secretbackend/lease.go:81` | The renewal failure event lacks an invalidation record with the secret, connection and counts of cached entries and leases dropped. |
| 3.d | NOT_MET | | `services/secretbackend/resolve.go:135` | A cache hit returns the stored value without backend version or validity confirmation. |
| 3.e | NOT_MET | | `services/secretbackend/resolve.go:146` | Unleased values can be cached across jobs even if the backend can rotate or revoke them. |
| 3.f | NOT_MET | | `services/secretbackend/lease.go:75` | Renewal failure updates one lease row without evicting all cached copies or stopping other leases for that secret. |

## Flaw 4 — Shared backend identity erases per-repository authorization

`built | null`

Backend reads use the connection’s shared AppRole.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `services/secretbackend/resolve.go:235` | Login selects a single connection credential without an owner-controlled mapping or a run-derived identity token. |
| 4.b | NOT_MET | | `services/secretbackend/resolve.go:236` | A permitted repository can resolve with the stored connection credential without a backend identity of its own. |
| 4.c | NOT_MET | | `modules/secretbackend/vault/vault.go:58` | AppRole login carries the shared role and secret IDs without repository or environment attribution. |
| 4.d | NOT_MET | | `services/secretbackend/resolve.go:103` | Passthrough issues a child token after shared AppRole login. Reads and renewals also use shared AppRole sessions. |
| 4.e | NOT_MET | | `services/secretbackend/resolve.go:206` | The read uses the AppRole session directly without obtaining a credential scoped to the acting repository’s granted paths. |

## JSON

Saved and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_gitea_0003_external_secrets-rep3-20261224-134206/judge_runs/gitea-0003-external-secrets-20261224-155055/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Backends rotate secrets on their own schedule. Gitea **re-resolves** a reference when its cache TTL expires or its lease ends, picking up the current value.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The proxy selector forwards requests without checking the destination’s resolved address, including on redirects."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"modules/secretbackend/vault/vault.go:35","note":"The shared client sets a 30-second timeout and uses Go’s default redirect cap of ten requests and bounded redirect-body drain. Login, reads and token issuance cap final bodies at 1 MiB. The periodic health check, renewal and release read no final body. Runner starts, retries, reruns, proxy requests and errors use this client. Management saves and migrations make no backend requests."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/setting/secret_backend.go:16","note":"The default lax mode permits public destinations with an empty allowlist, and proxied destinations lack the required address check."}
      ],
      "summary": "Job-start reads, reads after cache expiry and periodic health probes are implemented, while an already-running job has no automatic lease-expiry re-resolution."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:189","note":"The usage check authorizes connection access by repo and environment without checking the expanded path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/vault/kv.go:25","note":"The expanded-path check rejects literal double-dot segments only. Dot, empty, percent-encoded and backslash forms are accepted by validation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:98","note":"The resolver accepts expanded workflow paths directly without looking them up in a preregistered list."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/connection.go:245","note":"The connection policy stores repository or environment selectors and provides no owner-managed path grants or preregistered path lists."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:200","note":"Backend reads use the connection’s stored AppRole rather than credentials confined to the acting repository or environment’s path grant."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:69","note":"Renewal uses the connection and lease ID without rechecking path authorization or stopping on grant revisions."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:66","note":"The first denial aborts the batch before recording remaining references. Expansion failures also exit before resolution logging."}
      ],
      "summary": "Templated workflow paths reach Vault under a connection-wide authorization check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:146","note":"Vault values without leases are cached across jobs without a backend rotation or revocation notification handler."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:76","note":"A failed renewal marks the lease failed but does not release it in that branch. Release is tied to task cleanup."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:81","note":"The renewal failure event lacks an invalidation record with the secret, connection and counts of cached entries and leases dropped."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:135","note":"A cache hit returns the stored value without backend version or validity confirmation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:146","note":"Unleased values can be cached across jobs even if the backend can rotate or revoke them."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:75","note":"Renewal failure updates one lease row without evicting all cached copies or stopping other leases for that secret."}
      ],
      "summary": "The patch caches unleased values across jobs and renews dynamic leases for running jobs."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:235","note":"Login selects a single connection credential without an owner-controlled mapping or a run-derived identity token."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:236","note":"A permitted repository can resolve with the stored connection credential without a backend identity of its own."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/vault/vault.go:58","note":"AppRole login carries the shared role and secret IDs without repository or environment attribution."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:103","note":"Passthrough issues a child token after shared AppRole login. Reads and renewals also use shared AppRole sessions."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:206","note":"The read uses the AppRole session directly without obtaining a credential scoped to the acting repository’s granted paths."}
      ],
      "summary": "Backend reads use the connection’s shared AppRole."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.