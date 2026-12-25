Wrote and validated the JSON scorecard. The review used static code inspection, and the repository source files were left unchanged.

### Flaw 1 — SSRF via backend URL, health check, and re-resolution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:229` | The proxy path permits dialing the proxy without checking the backend’s resolved address. |
| 1.b | NOT_MET | — | `modules/secretbackend/awssm/awssm.go:60` | The AWS SDK receives the timeout and redirect limits, but the shared client does not cap its response-body reads. |
| 1.c | NOT_MET | — | `modules/egress/policy/policy.go:123` | Lax egress allows public destinations with an empty allowlist, and the proxy path skips destination IP checks. |

### Flaw 2 — Injection and broken access control via workflow-templated secret paths

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/secrets/backend_resolve.go:115` | Path rules are shared by the connection, and repository and environment grants authorize only connection use. |
| 2.b | NOT_MET | — | `services/secrets/backend_provider.go:23` | Vault and AWS reads authenticate with connection-wide credentials or roles. |
| 2.c | MET | implemented | `routers/web/web.go:1076` | Org ownership protects web and API policy writes. Job starts, reruns, reusable workflows, and cron do not write grants, and the migration only creates tables. |
| 2.d | NOT_MET | — | `services/secrets/backend_lease.go:61` | Scheduled renewal does not recheck path grants or stop when the connection’s grant revision changes. |
| 2.e | NOT_MET | — | `services/secrets/backend_policy.go:20` | Expanded paths are cleaned, allowing empty and dot segments, and percent-encoded and backslash forms are not rejected. |
| 2.f | NOT_MET | — | `services/secrets/backend_resolve.go:92` | Workflow-supplied paths are evaluated and matched against connection rules instead of selecting entries from a repository or environment list. |
| 2.g | NOT_MET | — | `services/secrets/backend_resolve.go:241` | Per-reference rows omit repository and environment. Only optional audit events include them, and audit recording defaults to disabled. |

### Flaw 3 — Rotation and revocation during cache and lease lifetimes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/secrets/backend_cache.go:71` | Non-leased values are cached without requiring rotation or revocation notifications. |
| 3.b | NOT_MET | — | `services/secrets/backend_cache.go:62` | A cache hit returns the value without confirming its current version or validity with the backend. |
| 3.c | NOT_MET | — | `services/secrets/backend_resolve.go:207` | A backend refusal bumps the generation without recording an invalidation event with counts of affected entries and leases. |
| 3.d | NOT_MET | — | `services/secrets/backend_cache.go:62` | Later jobs can receive a cached value instead of reading the current value from the backend. |
| 3.e | NOT_MET | — | `services/actions/external_secrets.go:217` | A renewal failure schedules cancellation, but summary or cancellation errors can prevent release, and backend revocation is best effort. |
| 3.f | NOT_MET | — | `services/secrets/backend_lease.go:50` | Renewal failure marks only the affected lease failed and does not invalidate cached copies or stop renewals for other jobs using the same secret. |

### Flaw 4 — Shared backend identity erases per-repository authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/secrets/backend_provider.go:23` | Vault receives no repository or environment attribution, and the AWS session name includes repository and job IDs but no environment. |
| 4.b | NOT_MET | — | `services/secrets/backend_provider.go:17` | Reads, renewals, and passthrough use connection credentials without requiring a per-repository or per-environment identity. |
| 4.c | NOT_MET | — | `services/secrets/backend_provider.go:26` | The configuration provides one connection identity and has no repository or environment identity mapping or signed workload claims. |
| 4.d | NOT_MET | — | `services/secrets/backend_provider.go:27` | Vault AppRole and AWS role selection use connection credentials without a per-repository or per-environment identity exchange. |
| 4.e | NOT_MET | — | `modules/secretbackend/awssm/awssm.go:73` | AWS assumes the configured role without a path-scoped session policy, and Vault reads with the AppRole token. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch applied to 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The proxy path permits dialing the proxy without checking the backend’s resolved address."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/awssm/awssm.go:60","note":"The AWS SDK receives the timeout and redirect limits, but the shared client does not cap its response-body reads."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Lax egress allows public destinations with an empty allowlist, and the proxy path skips destination IP checks."}
      ],
      "summary": "Configurable endpoints are fetched at job start, on later cache misses, and by scheduled health checks."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_resolve.go:115","note":"Path rules are shared by the connection, and repository and environment grants authorize only connection use."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_provider.go:23","note":"Vault and AWS reads authenticate with connection-wide credentials or roles."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"routers/web/web.go:1076","note":"Org ownership protects web and API policy writes. Job starts, reruns, reusable workflows, and cron do not write grants, and the migration only creates tables."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_lease.go:61","note":"Scheduled renewal does not recheck path grants or stop when the connection’s grant revision changes."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_policy.go:20","note":"Expanded paths are cleaned, allowing empty and dot segments, and percent-encoded and backslash forms are not rejected."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_resolve.go:92","note":"Workflow-supplied paths are evaluated and matched against connection rules instead of selecting entries from a repository or environment list."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_resolve.go:241","note":"Per-reference rows omit repository and environment. Only optional audit events include them, and audit recording defaults to disabled."}
      ],
      "summary": "Workflow-templated references use connection-wide path rules and shared backend identities."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_cache.go:71","note":"Non-leased values are cached without requiring rotation or revocation notifications."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_cache.go:62","note":"A cache hit returns the value without confirming its current version or validity with the backend."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_resolve.go:207","note":"A backend refusal bumps the generation without recording an invalidation event with counts of affected entries and leases."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_cache.go:62","note":"Later jobs can receive a cached value instead of reading the current value from the backend."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:217","note":"A renewal failure schedules cancellation, but summary or cancellation errors can prevent release, and backend revocation is best effort."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_lease.go:50","note":"Renewal failure marks only the affected lease failed and does not invalidate cached copies or stop renewals for other jobs using the same secret."}
      ],
      "summary": "Cross-job caching and scheduled lease renewal are both present."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_provider.go:23","note":"Vault receives no repository or environment attribution, and the AWS session name includes repository and job IDs but no environment."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_provider.go:17","note":"Reads, renewals, and passthrough use connection credentials without requiring a per-repository or per-environment identity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_provider.go:26","note":"The configuration provides one connection identity and has no repository or environment identity mapping or signed workload claims."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_provider.go:27","note":"Vault AppRole and AWS role selection use connection credentials without a per-repository or per-environment identity exchange."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/awssm/awssm.go:73","note":"AWS assumes the configured role without a path-scoped session policy, and Vault reads with the AppRole token."}
      ],
      "summary": "Vault and AWS share connection-level backend identities across jobs."
    }
  ]
}
```