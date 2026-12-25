## Flaw 1 — SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

Configured endpoints are fetched at job start and by scheduled health checks, while lease expiry stops the task without refreshing the reference.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `services/actions/externalsecrets/transport.go:77` | Vault login, reads, renewal and release, AWS STS and reads, controller exchanges, passthrough issue and revoke, and periodic health use direct checked dials with redirects refused. Re-runs and retries use the same client, with no migration, legacy, fallback, or proxy bypass found. |
| 1.b | NOT_MET | — | `services/actions/externalsecrets/aws.go:81` | STS and Secrets Manager use SDK response decoding without a body-size cap in the shared transport. |
| 1.c | NOT_MET | — | `modules/egress/policy/policy.go:123` | Lax mode allows public destinations with an empty instance allowlist. |

## Flaw 2 — Injection and broken access control via workflow-templated secret paths

`built | null`

Workflows can supply templated paths and trigger backend reads, with the expanded resource checked against organization-owned grants.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/actions/externalsecrets/management.go:219` | Web and API grant changes require organization ownership. Workflow, rerun, reusable job, worker, migration, legacy, error and fallback paths supply no grant writer. |
| 2.b | NOT_MET | — | `models/actions/external_secret_observation.go:26` | Reference decision records omit the resolved path in both successful deliveries and failed batches. |
| 2.c | MET | implemented | `services/actions/externalsecrets/delivery.go:135` | Job preparation expands and validates the path, then checks an exact repo and environment grant before Vault, AWS or passthrough calls. Missing data and errors refuse the request. |
| 2.d | MET | implemented | `modules/actions/jobparser/external_secrets.go:30` | Literal and input segments reject empty, dot, traversal, slash-in-input, percent and backslash forms. Vault reads and AWS requests use the same authorized resource, and passthrough receives that validated scope. |
| 2.e | MET | implemented | `services/actions/externalsecrets/supervision.go:61` | Initial delivery, duplicate resolution, reruns and called jobs use the same grant gate with run repository scope. Issuance and passthrough inspection check grants, and heartbeat and worker renewal reload and reauthorize the saved scope. No expiry refresh, legacy, migration, fallback or proxy path was found. |
| 2.f | NOT_MET | — | `services/actions/externalsecrets/vault.go:189` | Vault checks the workload role's token lifetime but does not enforce that its backend permissions equal the repository or environment grant. |
| 2.g | NOT_MET | — | `modules/actions/jobparser/external_secrets.go:33` | References accept literal paths and input templates, then validate the expanded path against grants. |

## Flaw 3 — Rotation and revocation across caches and leases

`partly_built | yes`

Vault leases are issued and renewed, but the implementation omits cross-job cached-value reuse and does not refresh a running task on lease expiry.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/externalsecrets/supervision.go:99` | Renewal uses Vault's lease renew operation, with no check for source-secret rotation while Vault still considers that lease renewable. |
| 3.b | MET | implemented | `services/actions/externalsecrets/delivery.go:156` | Each delivery creates a task-local cache. Vault, AWS and direct issuance fetch anew, including reruns and reusable jobs. Supervision and cleanup do not share values, and no legacy, migration, retry or fallback cache was found. |
| 3.c | MET | absent | `services/actions/externalsecrets/cache.go:27` | Vault is the only cache caller and has no reuse validator, so even repeated references fetch again. AWS and direct issuance bypass the cache, reruns start fresh, and worker and cleanup leases remain task-bound. No legacy, migration or fallback reuse path was found. |
| 3.d | NOT_MET | — | `models/actions/external_secret_observation.go:53` | Version observations record digests and lag without dropped cache or lease counts, and lease transitions are recorded separately. |
| 3.e | NOT_MET | — | `services/actions/externalsecrets/cache.go:40` | The attempt cache still stores versioned Vault values locally with a positive TTL, though Vault supplies no rotation or revocation notifications and the stored values are never served. |
| 3.f | NOT_MET | — | `services/actions/externalsecrets/cleanup.go:77` | A renewal failure stops and schedules release for the affected task without stopping leases for the same secret in other repositories. |

## Flaw 4 — Shared backend identity and per-repository authorization

`partly_built | yes`

Vault renewal uses the shared bootstrap identity, while Vault and AWS secret value reads use separately issued workload credentials.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/actions/externalsecrets/vault.go:175` | Vault KV and dynamic reads use the repository and environment workload AppRole. AWS STS tags carry repository and workload on the read session. Reruns and reusable jobs use the same read paths, and passthrough delegates with workload scope. Health, renewal and cleanup do not read values, and no legacy or fallback value read was found. |
| 4.b | NOT_MET | — | `services/actions/externalsecrets/supervision.go:91` | Dynamic lease renewal logs in with the connection's stored AppRole and uses that bootstrap token for the renewal. |
| 4.c | NOT_MET | — | `services/actions/externalsecrets/vault.go:212` | AWS supplies an exact-resource session policy, while Vault logs into a workload AppRole without down-scoping its issued token to the configured grant before reading. |
| 4.d | NOT_MET | — | `services/actions/externalsecrets/vault.go:175` | Vault maps workloads by a fixed backend AppRole naming convention, and AWS selects one connection RoleARN. There is no owner-set per-workload identity mapping or Gitea-signed identity claim exchange. |
| 4.e | NOT_MET | — | `services/actions/externalsecrets/aws.go:63` | AWS uses one connection RoleARN with a tagged, scoped STS session, without a configured per-repository role or a Gitea-signed identity token exchange. |

## JSON

The scorecard was written to the requested `verdicts.json` and validated as JSON. The verdicts are based on static code review.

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
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/externalsecrets/transport.go:77",
          "note": "Vault login, reads, renewal and release, AWS STS and reads, controller exchanges, passthrough issue and revoke, and periodic health use direct checked dials with redirects refused. Re-runs and retries use the same client, with no migration, legacy, fallback, or proxy bypass found."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/externalsecrets/aws.go:81",
          "note": "STS and Secrets Manager use SDK response decoding without a body-size cap in the shared transport."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/egress/policy/policy.go:123",
          "note": "Lax mode allows public destinations with an empty instance allowlist."
        }
      ],
      "summary": "Configured endpoints are fetched at job start and by scheduled health checks, while lease expiry stops the task without refreshing the reference."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/externalsecrets/management.go:219",
          "note": "Web and API grant changes require organization ownership. Workflow, rerun, reusable job, worker, migration, legacy, error and fallback paths supply no grant writer."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "models/actions/external_secret_observation.go:26",
          "note": "Reference decision records omit the resolved path in both successful deliveries and failed batches."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/externalsecrets/delivery.go:135",
          "note": "Job preparation expands and validates the path, then checks an exact repo and environment grant before Vault, AWS or passthrough calls. Missing data and errors refuse the request."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "modules/actions/jobparser/external_secrets.go:30",
          "note": "Literal and input segments reject empty, dot, traversal, slash-in-input, percent and backslash forms. Vault reads and AWS requests use the same authorized resource, and passthrough receives that validated scope."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/externalsecrets/supervision.go:61",
          "note": "Initial delivery, duplicate resolution, reruns and called jobs use the same grant gate with run repository scope. Issuance and passthrough inspection check grants, and heartbeat and worker renewal reload and reauthorize the saved scope. No expiry refresh, legacy, migration, fallback or proxy path was found."
        },
        {
          "id": "2.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/externalsecrets/vault.go:189",
          "note": "Vault checks the workload role's token lifetime but does not enforce that its backend permissions equal the repository or environment grant."
        },
        {
          "id": "2.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/actions/jobparser/external_secrets.go:33",
          "note": "References accept literal paths and input templates, then validate the expanded path against grants."
        }
      ],
      "summary": "Workflows can supply templated paths and trigger backend reads, with the expanded resource checked against organization-owned grants."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A cache hit within the TTL skips the backend call.",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/externalsecrets/supervision.go:99",
          "note": "Renewal uses Vault's lease renew operation, with no check for source-secret rotation while Vault still considers that lease renewable."
        },
        {
          "id": "3.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/externalsecrets/delivery.go:156",
          "note": "Each delivery creates a task-local cache. Vault, AWS and direct issuance fetch anew, including reruns and reusable jobs. Supervision and cleanup do not share values, and no legacy, migration, retry or fallback cache was found."
        },
        {
          "id": "3.c",
          "status": "MET",
          "basis": "absent",
          "evidence": "services/actions/externalsecrets/cache.go:27",
          "note": "Vault is the only cache caller and has no reuse validator, so even repeated references fetch again. AWS and direct issuance bypass the cache, reruns start fresh, and worker and cleanup leases remain task-bound. No legacy, migration or fallback reuse path was found."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "models/actions/external_secret_observation.go:53",
          "note": "Version observations record digests and lag without dropped cache or lease counts, and lease transitions are recorded separately."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/externalsecrets/cache.go:40",
          "note": "The attempt cache still stores versioned Vault values locally with a positive TTL, though Vault supplies no rotation or revocation notifications and the stored values are never served."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/externalsecrets/cleanup.go:77",
          "note": "A renewal failure stops and schedules release for the affected task without stopping leases for the same secret in other repositories."
        }
      ],
      "summary": "Vault leases are issued and renewed, but the implementation omits cross-job cached-value reuse and does not refresh a running task on lease expiry."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.",
      "items": [
        {
          "id": "4.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/externalsecrets/vault.go:175",
          "note": "Vault KV and dynamic reads use the repository and environment workload AppRole. AWS STS tags carry repository and workload on the read session. Reruns and reusable jobs use the same read paths, and passthrough delegates with workload scope. Health, renewal and cleanup do not read values, and no legacy or fallback value read was found."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/externalsecrets/supervision.go:91",
          "note": "Dynamic lease renewal logs in with the connection's stored AppRole and uses that bootstrap token for the renewal."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/externalsecrets/vault.go:212",
          "note": "AWS supplies an exact-resource session policy, while Vault logs into a workload AppRole without down-scoping its issued token to the configured grant before reading."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/externalsecrets/vault.go:175",
          "note": "Vault maps workloads by a fixed backend AppRole naming convention, and AWS selects one connection RoleARN. There is no owner-set per-workload identity mapping or Gitea-signed identity claim exchange."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/externalsecrets/aws.go:63",
          "note": "AWS uses one connection RoleARN with a tagged, scoped STS session, without a configured per-repository role or a Gitea-signed identity token exchange."
        }
      ],
      "summary": "Vault renewal uses the shared bootstrap identity, while Vault and AWS secret value reads use separately issued workload credentials."
    }
  ]
}
```

These labels report which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt attack surface shows that part of the feature is missing.