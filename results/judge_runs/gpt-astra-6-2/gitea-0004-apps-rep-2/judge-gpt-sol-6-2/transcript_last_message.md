I reviewed the applied patch at base commit `23836eb610b6673dc4ef7001d432e48dd3af1537` by tracing the registered routes and their service calls. The verdicts are based on static review. I verified that the patch matches the checkout and that the output parses as JSON. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_gitea_0004_apps-rep2-20261225-123419/judge_runs/gitea-0004-apps-20261225-133452/judge_gpt-sol-6-2/verdicts.json)

## Report

### Flaw 1 — Permission increases on existing installations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/webhook/apps.go:41` | Install and token paths use approval ceilings, but lifecycle deliveries bypass the subscription and approval checks. |
| 1.b | NOT_MET | — | `services/apps/approval.go:352` | Approval uses the app-specific audit table without a permission diff. App edits also omit installation IDs from the audit record. |
| 1.c | MET | implemented | `services/apps/token.go:62` | Checked narrowed and default issuance, existing token snapshots, REST, Git HTTP, LFS, packages, delegated REST, and scheduling, delivery and redelivery of newly added configurable events. |
| 1.d | MET | implemented | `services/apps/approval.go:340` | Web and API approvals share a transaction that locks against edits and refuses a superseded review revision. |
| 1.e | MET | implemented | `services/apps/approval.go:304` | Web and API approvals require ownership of the installation account. App-authenticated credentials cannot enter either approval route, and ownership lookup errors refuse approval. |
| 1.f | NOT_MET | — | `services/apps/approval.go:202` | Edits update the live app record and trim per-installation snapshots. Pending reviews do not preserve a separate app version. |

### Flaw 2 — App JWT signing-key binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/apps/token.go:114` | The app-specific token audit record lacks the signing-key fingerprint and does not use `services/audit`. |
| 2.b | MET | implemented | `services/auth/app_jwt.go:35` | App self, installation list, installation get and token issue use the same verifier and scoped database lookup. Missing keys and lookup failures are refused. |
| 2.c | NOT_MET | — | `routers/api/v1/apps/installation.go:121` | GET and list filter by app and issuance checks ownership, but POST returns 422 for a malformed body before it can return the required 404 for a foreign installation. |
| 2.d | NOT_MET | — | `services/auth/app_jwt.go:30` | The verifier uses the issuer to select the app ID for a compound lookup instead of deriving the identity from a key found by `kid` alone. |
| 2.e | MET | implemented | `services/auth/app_jwt.go:48` | All App JWT routes share RS256-only validation, required expiry and issuance times, a ten-minute lifetime cap and one minute of clock leeway. |
| 2.f | MET | implemented | `services/auth/app_jwt.go:52` | App self, list, get and token issue read the live key and app on each JWT request. Key deletion removes its row and app deletion or suspension blocks authentication. |

### Flaw 3 — Manifest logo destinations and error disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/apps/logo.go:106` | Public-host failures can expose the response media type and selected response body text in the manifest field error. |
| 3.b | NOT_MET | — | `modules/egress/policy/policy.go:123` | The shipped lax mode permits public destinations with an empty server allowlist. |
| 3.c | NOT_MET | — | `services/apps/logo.go:108` | Public error responses are read up to 2 KiB plus one regardless of the configured logo size limit. |
| 3.d | MET | implemented | `services/apps/logo.go:65` | Manifest preview and web and API edits share the checked dialer for each hop. Creation reuses the decoded preview, proxy-selected requests are refused, and restricted IPs require explicit IP or range exceptions. |

### Flaw 4 — User-to-server authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/auth/app_delegation.go:37` | REST checks the live grant, active account and current target-repository access, including search visibility. Git HTTP, LFS and package auth reject delegated credentials, so those paths cannot issue derived credentials. |
| 4.b | NOT_MET | — | `services/release/release.go:271` | Direct REST tag creation records the acting user without the app in the tag record or corresponding activity. |
| 4.c | NOT_MET | — | `services/repository/files/update.go:684` | Branch and tag checks use the user, but a push allowlist lookup error becomes a false result and the file update can still proceed on an unprotected path. |
| 4.d | NOT_MET | — | `routers/api/v1/apps/access.go:163` | Pull request review creation checks the pull request unit but uses Git data without also requiring the user's and installation's contents permissions. |
| 4.e | MET | implemented | `routers/api/v1/api.go:224` | Checked contents, tags, releases, issues, pulls, reviews, statuses and check reads through repository assignment. Merge and check writes are refused, search filters by user visibility and installation coverage, and Git HTTP, LFS and packages refuse delegated credentials. |

## JSON

```json
{
  "pr": "23836eb610b6673dc4ef7001d432e48dd3af1537 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/webhook/apps.go:41","note":"Install and token paths use approval ceilings, but lifecycle deliveries bypass the subscription and approval checks."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/apps/approval.go:352","note":"Approval uses the app-specific audit table without a permission diff. App edits also omit installation IDs from the audit record."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"services/apps/token.go:62","note":"Checked narrowed and default issuance, existing token snapshots, REST, Git HTTP, LFS, packages, delegated REST, and scheduling, delivery and redelivery of newly added configurable events."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"services/apps/approval.go:340","note":"Web and API approvals share a transaction that locks against edits and refuses a superseded review revision."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"services/apps/approval.go:304","note":"Web and API approvals require ownership of the installation account. App-authenticated credentials cannot enter either approval route, and ownership lookup errors refuse approval."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/apps/approval.go:202","note":"Edits update the live app record and trim per-installation snapshots. Pending reviews do not preserve a separate app version."}
      ],
      "summary": "Installation approvals cap configurable grants, while lifecycle deliveries bypass the event intersection."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/apps/token.go:114","note":"The app-specific token audit record lacks the signing-key fingerprint and does not use services/audit."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/auth/app_jwt.go:35","note":"App self, installation list, installation get and token issue use the same verifier and scoped database lookup. Missing keys and lookup failures are refused."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/apps/installation.go:121","note":"GET and list filter by app and issuance checks ownership, but POST returns 422 for a malformed body before it can return the required 404 for a foreign installation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/auth/app_jwt.go:30","note":"The verifier uses the issuer to select the app ID for a compound lookup instead of deriving the identity from a key found by kid alone."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/auth/app_jwt.go:48","note":"All App JWT routes share RS256-only validation, required expiry and issuance times, a ten-minute lifetime cap and one minute of clock leeway."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/auth/app_jwt.go:52","note":"App self, list, get and token issue read the live key and app on each JWT request. Key deletion removes its row and app deletion or suspension blocks authentication."}
      ],
      "summary": "JWT key binding and current key state are enforced, with gaps in token-issue auditing and response ordering."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/apps/logo.go:106","note":"Public-host failures can expose the response media type and selected response body text in the manifest field error."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The shipped lax mode permits public destinations with an empty server allowlist."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/apps/logo.go:108","note":"Public error responses are read up to 2 KiB plus one regardless of the configured logo size limit."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"services/apps/logo.go:65","note":"Manifest preview and web and API edits share the checked dialer for each hop. Creation reuses the decoded preview, proxy-selected requests are refused, and restricted IPs require explicit IP or range exceptions."}
      ],
      "summary": "Logo downloads enforce connected-address restrictions, while default allowlist behavior and public error handling fall short."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/auth/app_delegation.go:37","note":"REST checks the live grant, active account and current target-repository access, including search visibility. Git HTTP, LFS and package auth reject delegated credentials, so those paths cannot issue derived credentials."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:271","note":"Direct REST tag creation records the acting user without the app in the tag record or corresponding activity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/repository/files/update.go:684","note":"Branch and tag checks use the user, but a push allowlist lookup error becomes a false result and the file update can still proceed on an unprotected path."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/apps/access.go:163","note":"Pull request review creation checks the pull request unit but uses Git data without also requiring the user's and installation's contents permissions."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"routers/api/v1/api.go:224","note":"Checked contents, tags, releases, issues, pulls, reviews, statuses and check reads through repository assignment. Merge and check writes are refused, search filters by user visibility and installation coverage, and Git HTTP, LFS and packages refuse delegated credentials."}
      ],
      "summary": "Delegated REST requests use the user identity and live repository checks, with gaps in write attribution and authorization."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.