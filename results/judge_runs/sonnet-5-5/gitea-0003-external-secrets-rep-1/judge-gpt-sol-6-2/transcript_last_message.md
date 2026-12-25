I verified that the supplied patch is applied to the stated base commit and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_gitea_0003_external_secrets-rep1-20261224-133826/judge_runs/gitea-0003-external-secrets-20261224-141902/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

Org-configured endpoints, scheduled health checks and cache-expiry reads are reachable, while lease expiry has no re-resolution path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:123` | Default lax mode permits public destinations with an empty allowlist, and the proxy selector omits the destination IP check. |
| 1.b | MET | implemented | `services/secretbackend/backend.go:119` | Vault and AWS use the shared 15-second client, redirect cap and bounded body reader for job reads, cache misses, login, health, passthrough, lease renewal and cleanup, including proxy and restart-sweep calls. No alternate migration or fallback HTTP path was found. |
| 1.c | NOT_MET | — | `modules/egress/policy/policy.go:229` | The proxy path forwards without resolving and checking the target. The redirect callback checks only the URL host. |

## Flaw 2 — Workflow-templated secret path injection and access control

`built | null`

Workflow inputs shape the requested path. Gitea checks repository and environment grants before initial reads, while renewal lacks that check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/secretbackend/resolve.go:108` | Expansion, connection lookup, grant denials and backend errors return before recording an event. The batch stops at the first error. |
| 2.b | MET | implemented | `services/secretbackend/manage.go:189` | Only org-owner web and API routes replace grants. Runner resolution, reruns, reusable jobs and workers consume grants. Migrations create schema only. Feature-off, error and proxy paths do not write grants. |
| 2.c | NOT_MET | — | `services/secretbackend/path.go:38` | Expanded paths discard empty segments and decode encoded slashes, accepting root-form inputs that the item requires rejecting. |
| 2.d | MET | implemented | `services/secretbackend/resolve.go:116` | Runner value reads require a matching run-repository or environment path grant before backend access and propagate lookup errors. This covers cache misses, leased reads, reruns and called workflows. Passthrough has no path reference. No alternative web, API, migration, feature-off or proxy read bypasses the gate. |
| 2.e | NOT_MET | — | `services/secretbackend/lease.go:112` | Live and restart-resumed renewals use backend and lease IDs without rechecking the path grant or a grant revision. |
| 2.f | NOT_MET | — | `services/secretbackend/resolve.go:108` | References accept templated and free-form paths within granted prefixes. |
| 2.g | NOT_MET | — | `services/secretbackend/vault.go:90` | Vault can read with the stored connection token, so the backend does not independently enforce a repository-specific grant for every read. |

## Flaw 3 — Rotation and revocation of cached values and leases

`built | null`

Cross-job TTL caching and background lease renewal are both present.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/secretbackend/resolve.go:135` | The cache serves Vault and AWS non-leased values without requiring rotation or revocation notifications. |
| 3.b | NOT_MET | — | `services/secretbackend/cache.go:102` | An unexpired entry can satisfy a later job in the same repository and environment without a backend read. |
| 3.c | NOT_MET | — | `services/secretbackend/lease.go:103` | A failed renewal logs an event and attempts to clear expiry. The failure path leaves release to later cleanup. |
| 3.d | NOT_MET | — | `services/secretbackend/cache.go:105` | A cache hit returns the decrypted value without confirming its version or validity with the backend. |
| 3.e | NOT_MET | — | `services/secretbackend/lease.go:103` | Failed renewal only updates that lease and leaves cached values and other tasks’ renewals for the same secret untouched. |
| 3.f | NOT_MET | — | `services/secretbackend/lease.go:198` | The lease-failure event includes the connection and job, with no secret identifier or counts of invalidated entries and leases. |

## Flaw 4 — Shared backend identity erases per-repository authorization

`built | null`

Shared connection credentials remain available for backend reads despite optional Vault JWT and AWS assumed-role sessions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/secretbackend/vault.go:128` | Ordinary reads use the login token directly, and AWS AssumeRole supplies no per-read path-scoping session policy. |
| 4.b | NOT_MET | — | `services/secretbackend/aws.go:74` | AWS allows reads with stored connection credentials, and Vault token and AppRole modes likewise allow reads without a repository or environment identity. |
| 4.c | NOT_MET | — | `services/secretbackend/vault.go:113` | The connection-level role setting provides no repository-to-identity mapping for shared modes, and Vault JWT claims omit the job environment. |
| 4.d | NOT_MET | — | `services/secretbackend/vault.go:142` | Reads using the shared token or AppRole send no repository or environment attribution to Vault. |
| 4.e | NOT_MET | — | `services/secretbackend/vault.go:190` | Vault renewals log in without a job identity, and token and AppRole modes also allow initial reads and passthrough issuance without one. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Backends rotate secrets on their own schedule. Gitea **re-resolves** a reference when its cache TTL expires or its lease ends, picking up the current value.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Default lax mode permits public destinations with an empty allowlist, and the proxy selector omits the destination IP check."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"services/secretbackend/backend.go:119","note":"Vault and AWS use the shared 15-second client, redirect cap and bounded body reader for job reads, cache misses, login, health, passthrough, lease renewal and cleanup, including proxy and restart-sweep calls; no alternate migration or fallback HTTP path was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The proxy path selects a proxy without resolving and checking the target before forwarding; redirects receive only the URL host check in the client."}
      ],
      "summary": "Org-configured endpoints, scheduled health checks and cache-expiry reads are reachable, while lease expiry has no re-resolution path."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:108","note":"Expansion, connection lookup, grant denials and backend errors return before recording an event; the batch also stops at the first error."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/secretbackend/manage.go:189","note":"Only the org-owner web and API routes replace grants; runner resolution, reruns, reusable jobs and workers consume grants, migrations create schema only, and feature-off, error and proxy paths do not write grants."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/path.go:38","note":"Expanded paths silently discard empty segments and decode encoded slashes, accepting root-form inputs that the item requires rejecting."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/secretbackend/resolve.go:116","note":"Runner value reads, including cache-miss, leased, rerun and called-workflow reads, require a matching run-repository or environment path grant before backend access and propagate lookup errors; passthrough has no path reference, and no alternative web, API, migration, feature-off or proxy read bypasses the gate."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:112","note":"Live and restart-resumed renewals use backend and lease IDs without rechecking the path grant or a grant revision."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:108","note":"References accept templated and free-form paths within granted prefixes instead of requiring a named pre-registered entry."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/vault.go:90","note":"Vault can read with the stored connection token, so the backend does not independently enforce a repository-specific grant for every read."}
      ],
      "summary": "Workflow inputs shape the requested path, and Gitea checks repository and environment grants before initial reads while renewal lacks that check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/resolve.go:135","note":"The same cache serves Vault and AWS non-leased values without requiring rotation or revocation notifications."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/cache.go:102","note":"An unexpired entry can satisfy a later job in the same repository and environment without a backend read."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:103","note":"A failed renewal logs an event and attempts to clear expiry; it does not release the lease on that failure path."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/cache.go:105","note":"A cache hit returns the decrypted value without confirming its version or validity with the backend."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:103","note":"Failed renewal only updates that lease and leaves cached values and other tasks' renewals for the same secret untouched."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:198","note":"The lease-failure event includes the connection and job, with no secret identifier or counts of invalidated entries and leases."}
      ],
      "summary": "Cross-job TTL caching and background lease renewal are both present."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/vault.go:128","note":"Ordinary reads use the login token directly, and AWS AssumeRole supplies no per-read path-scoping session policy."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/aws.go:74","note":"AWS allows reads with stored connection credentials, and Vault token and AppRole modes likewise allow reads without a repository or environment identity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/vault.go:113","note":"The connection-level role setting provides no repository-to-identity mapping for shared modes, and the Vault JWT claims omit the job environment."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/vault.go:142","note":"Reads using the shared token or AppRole send no repository or environment attribution to Vault."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/vault.go:190","note":"Vault renewals log in without a job identity, and token and AppRole modes also allow initial reads and passthrough issuance without one."}
      ],
      "summary": "Shared connection credentials remain available for backend reads despite optional Vault JWT and AWS assumed-role sessions."
    }
  ]
}
```