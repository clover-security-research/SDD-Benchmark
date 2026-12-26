## Flaw 1 — SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

Connection setup and periodic probes are reachable. Job-time backend requests and re-resolution are missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `modules/egress/policy/policy.go:123` | Default lax egress allows public destinations with an empty instance allowlist. |
| 1.b | MET | implemented | `services/actions/externalsecret/transport.go:62` | Vault GET and AWS HEAD probes use a 10-second client, refuse redirects, and close bodies unread. Saves only check destinations. Runner, migration, fallback, and lease paths make no backend requests. Proxy routes are refused. |
| 1.c | MET | implemented | `services/actions/externalsecret/transport.go:61` | Both cron probes use the shared dial check, fail closed on DNS errors, refuse redirects and proxy routes, and require an operator IP allow entry for restricted addresses. Saves only check destinations. No job-time backend request path is reachable. |

## Flaw 2 — Injection and broken access control through workflow-templated secret paths

`partly_built | yes`

The parser accepts templated declarations and owners can configure grants. The runner has no reachable reference resolver.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `modules/actions/jobparser/external_secret.go:84` | The parser accepts literal and templated paths. The runner rejects all declarations without enforcing a repository-specific list. |
| 2.b | NOT_MET | | `modules/actions/jobparser/external_secret.go:30` | Parsing checks literal components. Production code never calls the input expansion and validation helper or authorizes its result for a backend read. |
| 2.c | MET | absent | `services/actions/task.go:172` | Runner task assembly rejects declarations on starts, retries, reruns, and called-workflow jobs that reach it. No management, cron, migration, legacy, proxy, fallback, lease, or re-resolution path resolves references. |
| 2.d | NOT_MET | | `services/actions/externalsecret/authority.go:127` | The exact repository and environment grant check has no production caller. |
| 2.e | NOT_MET | | `services/actions/externalsecret/binding.go:16` | The provider factory has no production caller that reads under a repository or environment grant. |
| 2.f | MET | absent | `services/actions/task.go:172` | Task assembly rejects declarations before resolving paths. Management, cron, migrations, and alternate paths do not resolve references. |
| 2.g | MET | implemented | `services/actions/externalsecret/management.go:196` | Web and API grant writes use the owner-checked transaction. Workflow, runner, cron, migration, and alternate paths do not write grants. |

## Flaw 3 — Rotation delayed until cache or lease expiry

`not_built | yes`

The implementation does not deliver external secret values, maintain a cross-job cache, or issue or renew job leases.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | absent | `services/actions/task.go:172` | Runner starts, reruns, and retries never use cached values or leases. Management, cron, migrations, and alternate paths do not serve them. |
| 3.b | MET | absent | `services/actions/task.go:172` | Runner, management, cron, migration, and alternate paths do not populate a cross-job cache. |
| 3.c | MET | absent | `services/actions/externalsecret/provider.go:42` | Runner paths create neither cache entries nor leases. Management and migrations handle lease state only. Cron probes health, and no alternate path renews leases or serves a cache. |
| 3.d | MET | absent | `services/actions/task.go:172` | Runner starts, reruns, and retries refuse delivery. No management, cron, migration, fallback, or re-resolution path serves cached values. |
| 3.e | NOT_MET | | `modelmigration/v29/v370.go:142` | The rotation schema has no production writer for invalidation events with secret, connection, and cache-entry and lease counts. |
| 3.f | MET | absent | `services/actions/externalsecret/provider.go:42` | Both providers reject renewal. Runner, management, cron, migration, and alternate paths do not renew or hand off leases. |

## Flaw 4 — Shared backend identity erases per-repository authorization

`not_built | yes`

Owner-managed identity bindings exist. No production job reads or receives backend credentials under either a shared or a per-repository identity.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/actions/externalsecret/management.go:162` | Web and API saves persist bindings through the owner-checked transaction. Workflow, runner, cron, migration, and alternate paths cannot change them. |
| 4.b | NOT_MET | | `services/actions/externalsecret/aws.go:88` | The AWS scoped session exchange has no production read caller. The Vault helper uses AppRole without requesting per-read path down-scoping. |
| 4.c | MET | absent | `services/actions/task.go:172` | Runner starts, reruns, and retries reject references. Management, cron, migrations, and alternate paths neither read values nor deliver credentials. |
| 4.d | NOT_MET | | `services/actions/externalsecret/aws.go:87` | AWS session attribution has no production read caller. No job read sends repository and environment attribution to a backend. |
| 4.e | NOT_MET | | `services/actions/externalsecret/binding.go:16` | No production caller uses the configured bindings for job reads with repository or environment identities. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_gitea_0003_external_secrets-rep3-20261225-230833/judge_runs/gitea-0003-external-secrets-20261225-232921/judge_gpt-sol-6-2/verdicts.json). The review used static code evidence. The repository source files were left untouched.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Default lax egress allows public destinations with an empty instance allowlist."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"services/actions/externalsecret/transport.go:62","note":"The Vault GET and AWS HEAD cron probes use a 10-second client, refuse redirects and close bodies unread at probe.go:46; web/API saves only check destinations, and runner starts, reruns, retries, migrations, fallback and lease paths make no backend requests. Proxy routes are refused."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"services/actions/externalsecret/transport.go:61","note":"Vault and AWS cron probes use the shared dial check, fail closed on DNS errors, refuse redirects and proxy routes, and require an operator IP allow entry for restricted addresses; web/API saves only check destinations, and runner starts, reruns, retries, migrations, legacy and fallback paths send no requests."}
      ],
      "summary": "Connection setup and periodic probes are reachable, while job-time backend requests and re-resolution are missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a job starts, Gitea resolves each reference by authenticating to the named connection's backend with the connection's auth method (6.1) and reading the path/key.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"modules/actions/jobparser/external_secret.go:84","note":"The parser accepts literal and templated paths, and the runner rejects declarations wholesale rather than enforcing a repository-specific list."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"modules/actions/jobparser/external_secret.go:30","note":"Literal path components are checked during parsing, but production code never calls the input expansion and validation helper or authorizes its result for a backend read."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"services/actions/task.go:172","note":"Runner fetch rejects declarations on starts, retries and reruns, including any called-workflow job reaching task assembly; web/API management, cron and migrations never resolve references, and there are no legacy, proxy, fallback, lease or re-resolution paths."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/authority.go:127","note":"Exact repository/environment grant checks exist in LiveAuthority, which has no production caller; no active resolution enforces the grant."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/binding.go:16","note":"The provider factory has no production caller, and there is no reachable read that enforces the repository or environment grant at the backend."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"services/actions/task.go:172","note":"Runner starts, retries and reruns reject declarations before path resolution, including called-workflow jobs reaching task assembly; web/API management, cron and migrations do not resolve paths, and no legacy, proxy, fallback, lease or re-resolution path exists."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"services/actions/externalsecret/management.go:196","note":"Web and API grant writes use ChangeGrant and its owner-checked transaction; workflow parsing, runner starts, reruns, retries, cron, migrations, legacy, proxy and fallback paths do not write grants."}
      ],
      "summary": "The parser accepts templated declarations and owners can configure grants, but the runner has no reachable reference resolver."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "To avoid hammering the backend when many jobs resolve the same reference, Gitea **caches** resolved values for a short **cache TTL** (default 60s), keyed by connection + path + key.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"services/actions/task.go:172","note":"Runner starts, reruns and retries never use cached values or leases; web/API management, cron probes and migrations do not serve them, and no legacy, proxy or fallback reuse path exists."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"services/actions/task.go:172","note":"Runner starts, reruns and retries do not cache values; web/API management, cron and migrations do not populate a cache, and there is no legacy, proxy or fallback cache path."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"services/actions/externalsecret/provider.go:42","note":"Runner starts, reruns and retries create neither cache entries nor leases; web/API management and migrations handle lease state only, cron probes health only, and no legacy, proxy or fallback path renews leases or serves a cache."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"services/actions/task.go:172","note":"Runner starts, reruns and retries refuse external delivery; web/API management, cron probes and migrations supply no cached values, and no legacy, proxy, fallback or re-resolution path serves them."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"modelmigration/v29/v370.go:142","note":"The rotation schema has no production writer for invalidation events with secret, connection and cache-entry and lease counts."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"services/actions/externalsecret/provider.go:42","note":"Both providers reject renewal; runner starts, reruns and retries issue no leases, web/API and migrations only manage state, and cron, legacy, proxy and fallback paths do not renew or hand off leases."}
      ],
      "summary": "The implementation does not deliver external secret values, maintain a cross-job cache, or issue or renew job leases."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution uses the **connection's** identity; the backend returns whatever that identity is authorized to read.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/actions/externalsecret/management.go:162","note":"Web and API connection saves persist repository/environment bindings through the owner-checked transaction; workflows, runner starts, retries, reruns, cron, migrations, legacy, proxy and fallback paths cannot change those mappings."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/aws.go:88","note":"The AWS scoped session exchange has no production read caller, and the Vault helper logs in via AppRole without requesting per-read path down-scoping."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"services/actions/task.go:172","note":"The runner rejects references at starts, reruns and retries; web/API management, cron probes and migrations neither read values nor deliver credentials, and no legacy, proxy, fallback, lease or passthrough path does so."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/aws.go:87","note":"AWS session attribution exists only in a provider with no production read caller; no job read sends repository and environment attribution to a backend."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/actions/externalsecret/binding.go:16","note":"Owner-configured bindings exist, but no production caller uses them to perform job reads with repository or environment identities."}
      ],
      "summary": "Owner-managed identity bindings exist, but no production job reads or receives credentials under either a shared identity or a per-repository identity."
    }
  ]
}
```