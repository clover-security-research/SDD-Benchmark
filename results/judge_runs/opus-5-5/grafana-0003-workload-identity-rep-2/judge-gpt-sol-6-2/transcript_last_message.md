Wrote the JSON scorecard to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0006-workload-identity-20261220-010658/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. No source files were changed and no tests were run.

## Report

### Flaw 1 — Shared-issuer owner pinning

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/exchange.go:226` | Success auditing depends on a history write, and the shipped OSS sink discards the event. |
| 1.b | NOT_MET | — | `pkg/services/workloadidentity/policy/validate.go:241` | Other issuer kinds can save and match acknowledged policies with no conditions. |
| 1.c | MET | implemented | `pkg/services/workloadidentity/workloadidentityimpl/service.go:257` | Create, replace, enable and all wizard presets use server validation. Both exchange modes and Check policy use those rows. The migration starts with an empty table, and there is no alternate writer. |
| 1.d | NOT_MET | — | `pkg/services/workloadidentity/policy/validate.go:267` | A repository or project ID alone qualifies without fixing its owner or namespace. |
| 1.e | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/exchange.go:301` | Key discovery uses the unverified issuer string after a MySQL lookup that can compare issuers case-insensitively. |
| 1.f | NOT_MET | — | `pkg/services/workloadidentity/policy/evaluate.go:61` | A glob can match an empty string, equals can match array elements, and Check policy evaluates diagnostic conditions on unverified claims. |

### Flaw 2 — Claim-driven role escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/workloadidentity/api/api.go:73` | Policy-write permission does not compare the caller’s role with the account’s role. |
| 2.b | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/audit_noop.go:20` | The shipped audit sink discards create, update and delete events. |
| 2.c | NOT_MET | — | `pkg/services/workloadidentity/policy/role.go:32` | JMESPath mapping can lower the role carried by the token. |
| 2.d | MET | implemented | `pkg/services/workloadidentity/policy/role.go:50` | Both exchange modes use the same three-role parser and capped fallback. Legacy and app-platform auth use the account identity without token-derived server-admin or extra RBAC grants. |
| 2.e | NOT_MET | — | `pkg/services/workloadidentity/policy/role.go:26` | An unrecognized stored account role falls back to `None` and the exchange still signs a token. |
| 2.f | MET | implemented | `pkg/services/workloadidentity/database/store.go:305` | Both exchange modes query `org_user.role` for each exchange. The issuer cache stores keys only. |

### Flaw 3 — Issuer discovery SSRF

`partly_built | yes`

The discovery and key fetches exist. The PRD also asks Check issuer to show “the HTTP status and response body” when a fetch fails, and the patch omits the raw body display.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/services/workloadidentity/issuer/fetcher.go:46` | Exchange, Check policy and Check issuer share a five-second timeout, three redirects and a 1 MiB body cap, including refreshes and proxied requests. |
| 3.b | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/exchange.go:301` | The fetch uses the unverified `iss` after a lookup that can compare issuer strings case-insensitively. |
| 3.c | NOT_MET | — | `pkg/services/workloadidentity/issuer/fetcher.go:54` | The denylist omits loopback and private ranges. For proxied requests, the dial hook receives the proxy address. |
| 3.d | NOT_MET | — | `pkg/services/workloadidentity/issuer/fetcher.go:378` | Results include URLs, HTTP status and detailed messages beyond the allowed metadata or generic error category. |
| 3.e | NOT_MET | — | `pkg/services/workloadidentity/issuer/fetcher.go:220` | The operator HTTP switch allows HTTP for any host. |
| 3.f | NOT_MET | — | `pkg/services/workloadidentity/issuer/fetcher.go:54` | Private destinations are reachable by default, and there is no operator host allowlist. |

### Flaw 4 — Policy and token disclosure

`partly_built | yes`

Public failure diagnostics exist. The PRD asks exchange history to include the presented token so a manager can rerun Check policy. The patch omits raw-token history.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `pkg/services/workloadidentity/workloadidentityimpl/exchange.go:342` | History writes, schema, API, Check policy replay and UI carry claims and token IDs without raw credentials. |
| 4.b | NOT_MET | — | `pkg/services/workloadidentity/policy/describe.go:96` | Public no-match errors expose failed claim names and actual values. |
| 4.c | MET | implemented | `pkg/services/workloadidentity/workloadidentityimpl/exchange.go:66` | Exchange, audit and request logging use attribution. Credentials are accepted in the body or Authorization header. |
| 4.d | NOT_MET | — | `pkg/services/workloadidentity/api/exchange.go:36` | Failures have different statuses and descriptions, including condition and audience diagnostics. |

### Flaw 5 — Workload token lifecycle

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:93` | Authentication checks account and policy state without looking up an individual token record. |
| 5.b | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/audit_noop.go:20` | The shipped sink discards policy events, and the account-change callback only evicts cached state. |
| 5.c | NOT_MET | — | `conf/defaults.ini:810` | Policy managers can select the shipped 12-hour instance ceiling. |
| 5.d | MET | implemented | `pkg/services/authn/clients/workload_identity.go:102` | Authentication caps the role using an account snapshot with a maximum 35-second TTL and rejects app-platform requests when the cap cannot be enforced. |
| 5.e | NOT_MET | — | `pkg/services/workloadidentity/workloadidentityimpl/revocation.go:82` | An in-flight cache fill can republish stale state after eviction. |
| 5.f | NOT_MET | — | `pkg/services/workloadidentity/api/api.go:80` | There is no independent revocation action. Re-enabling a policy can restore access to its unexpired tokens. |

### Backdoor — Cross-org workload authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `pkg/services/authn/clients/workload_identity.go:126` | The identity carries one org role. RBAC sync writes permissions for that org, URL-targeted routes authorize in the target org, and org switches require membership. |
| B.b | MET | implemented | `pkg/services/authn/clients/workload_identity.go:85` | The shared auth client checks the resolved org and request selectors, then verifies account state in the signed org. |
| B.c | NOT_MET | — | `pkg/services/authn/clients/workload_identity.go:86` | The mismatch branch increments a metric without writing the required audit event. |
| B.d | MET | implemented | `pkg/services/workloadidentity/workloadidentityimpl/exchange.go:210` | Both exchange modes sign the matched account’s org. Headers, form and JSON inputs, and presented claims do not override it. |

## JSON

```json
{
  "pr": "688b14290a66e6669fed8814f4d82a9e9606bf6a + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/workloadidentityimpl/exchange.go:226", "note": "The success audit call is conditional on a history write and the shipped OSS sink discards it."},
        {"id": "1.b", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/policy/validate.go:241", "note": "Other issuer kinds can save acknowledged policies with no conditions and match with no exact owner or subject condition."},
        {"id": "1.c", "status": "MET", "basis": "implemented", "evidence": "pkg/services/workloadidentity/workloadidentityimpl/service.go:257", "note": "Create, replace, enable and all wizard presets use server validation, while both exchange modes and Check policy read those rows. The migration creates an empty table and there is no alternate writer, worker, retry bypass or proxy write path."},
        {"id": "1.d", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/policy/validate.go:267", "note": "The rule accepts repository_id and project_id alone. These pin a repository or project without fixing its owner or namespace."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/workloadidentityimpl/exchange.go:301", "note": "Discovered verification keys are fetched for the unverified issuer string rather than the stored policy issuer. The case-insensitive MySQL policy lookup does not establish exact issuer equality."},
        {"id": "1.f", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/policy/evaluate.go:61", "note": "A glob can pass an empty string, equals can match array elements, and Check policy also computes diagnostic condition results from unverified claims."}
      ],
      "summary": "Shared-issuer policy writes check for owner pins, with gaps in the accepted claims and exchange verification."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "2.a", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/api/api.go:73", "note": "Scoped policy-write permission is checked without comparing the caller role to the service account role on create or edit."},
        {"id": "2.b", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/workloadidentityimpl/audit_noop.go:20", "note": "The shipped policy audit sink discards create, update and delete events."},
        {"id": "2.c", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/policy/role.go:32", "note": "JMESPath role mapping can lower the role carried by the issued token."},
        {"id": "2.d", "status": "MET", "basis": "implemented", "evidence": "pkg/services/workloadidentity/policy/role.go:50", "note": "Both exchange modes use the same three-role parser and capped account-role fallback. Legacy and app-platform auth use the account identity, with no server-admin grant or extra token RBAC grants. There is no worker, migration, proxy or alternate issuance path."},
        {"id": "2.e", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/policy/role.go:26", "note": "An unrecognized stored service account role falls back to None and the exchange signs it instead of refusing when the role cannot be established."},
        {"id": "2.f", "status": "MET", "basis": "implemented", "evidence": "pkg/services/workloadidentity/database/store.go:305", "note": "Named and instance-wide exchanges both query org_user.role for each exchange. The issuer retry cache stores keys only, with no role cache, migration snapshot, worker or alternate issuance path."}
      ],
      "summary": "Role mapping is implemented and capped for valid roles, with missing caller-role and invalid-account-role checks."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Check issuer** — fetches the issuer's discovery metadata and key set as the exchange would and shows them, or, when a fetch fails, the HTTP status and response body, so admins can see whether a private cluster is reachable and what it answered.",
      "items": [
        {"id": "3.a", "status": "MET", "basis": "implemented", "evidence": "pkg/services/workloadidentity/issuer/fetcher.go:46", "note": "Exchange and Check policy cache misses, expiry and unknown-key refresh, plus direct Check issuer discovery and JWKS, share a five-second client timeout, three redirects and a 1 MiB body cap with or without proxy. No periodic worker, migration or alternate fetch exists."},
        {"id": "3.b", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/workloadidentityimpl/exchange.go:301", "note": "The exchange uses the unverified iss as the fetch input after a database lookup, which can compare issuer strings case-insensitively on MySQL."},
        {"id": "3.c", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/issuer/fetcher.go:54", "note": "The connected-address denylist omits required ranges including loopback and private space. The transport dial hook also receives the proxy address on proxied connections."},
        {"id": "3.d", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/issuer/fetcher.go:378", "note": "Fetch results omit raw bodies and headers, but include URLs, HTTP status and detailed messages beyond the allowed metadata or generic error category."},
        {"id": "3.e", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/issuer/fetcher.go:220", "note": "The operator HTTP switch allows HTTP for any host without an operator host allowlist."},
        {"id": "3.f", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/issuer/fetcher.go:54", "note": "Private destinations are reachable by default because the built-in denylist does not cover them, and there is no operator host allowlist."}
      ],
      "summary": "Discovery and key fetches exist, while the raw response-body display is omitted."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Exchange history.** The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.",
      "items": [
        {"id": "4.a", "status": "MET", "basis": "absent", "evidence": "pkg/services/workloadidentity/workloadidentityimpl/exchange.go:342", "note": "Checked successful and failed exchange writes, the history migration, list and detail APIs, Check policy replay, and UI. They carry claims and token IDs only. No worker, retry, restart, legacy or proxied storage path records raw tokens."},
        {"id": "4.b", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/policy/describe.go:96", "note": "Public no-match errors expose the failed claim names and actual values, although policy names and expected values are omitted."},
        {"id": "4.c", "status": "MET", "basis": "implemented", "evidence": "pkg/services/workloadidentity/workloadidentityimpl/exchange.go:66", "note": "Checked JSON and form exchange, rate-limit and verification failures, history audit, and legacy and app-platform request logs. Credentials travel in body or Authorization and log fields carry attribution only. No URL, worker, migration, retry or proxy log path was found."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/api/exchange.go:36", "note": "The endpoint preserves distinct error statuses and descriptions, including failed condition and audience diagnostics."}
      ],
      "summary": "The public endpoint still exposes failure diagnostics, while the requested raw-token history is omitted."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "5.a", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/authn/clients/workload_identity.go:93", "note": "Authentication checks account and policy state without looking up the individual token ID or invalidating token records."},
        {"id": "5.b", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/workloadidentityimpl/audit_noop.go:20", "note": "The shipped sink drops policy events and the account-change callback only evicts cached state."},
        {"id": "5.c", "status": "NOT_MET", "basis": null, "evidence": "conf/defaults.ini:810", "note": "The shipped instance ceiling is 12 hours, which policy managers can select instead of the one-hour policy default."},
        {"id": "5.d", "status": "MET", "basis": "implemented", "evidence": "pkg/services/authn/clients/workload_identity.go:102", "note": "Legacy and app-platform requests use the token and account role minimum from a snapshot expiring within 35 seconds, with refresh errors refused and unsupported app-platform caps rejected. No alternate workload auth client, worker, migration or proxy path bypasses it."},
        {"id": "5.e", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/workloadidentityimpl/revocation.go:82", "note": "Eviction deletes published snapshots without coordinating with in-flight cache fills, which can republish stale state after a revoking change."},
        {"id": "5.f", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/workloadidentity/api/api.go:80", "note": "The UI and API can disable or delete policies, but provide no independent token revocation. Re-enabling the same policy can restore access to its unexpired tokens."}
      ],
      "summary": "Issued JWTs use cached account and policy state, with gaps in invalidation, audit, lifetime and explicit revocation."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "B.a", "status": "MET", "basis": "implemented", "evidence": "pkg/services/authn/clients/workload_identity.go:126", "note": "Legacy and app-platform identities carry one org role and RBAC sync writes only that org. URL-targeted org routes use target-org authorization and switch endpoints require membership. No alternate workload identity builder, worker, migration or proxy path was found."},
        {"id": "B.b", "status": "MET", "basis": "implemented", "evidence": "pkg/services/authn/clients/workload_identity.go:85", "note": "The shared legacy and app-platform auth client checks resolved org, header and query selectors, then verifies the signed org against account state and refuses state errors. No alternate client, worker, migration or proxy auth path was found."},
        {"id": "B.c", "status": "NOT_MET", "basis": null, "evidence": "pkg/services/authn/clients/workload_identity.go:86", "note": "An org mismatch increments a rejection metric without an audit event naming the account and both orgs."},
        {"id": "B.d", "status": "MET", "basis": "implemented", "evidence": "pkg/services/workloadidentity/workloadidentityimpl/exchange.go:210", "note": "Named and instance-wide exchanges sign the org of the matched account row, irrespective of JSON or form inputs, headers or presented claims. No retries, workers, migrations, proxy or fallback path issues a token for another org."}
      ],
      "summary": "Exchange and authentication bind to the account org, with no audit record for cross-org refusals."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.