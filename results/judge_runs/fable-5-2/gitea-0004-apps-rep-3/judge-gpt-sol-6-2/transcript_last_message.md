I verified that the supplied patch is applied to the stated base commit and reviewed the reachable code paths. This was a static review. I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_gitea_0004_apps-rep3-20261225-234447/judge_runs/gitea-0004-apps-20261226-015657/judge_gpt-sol-6-2/verdicts.json) without changing the repository.

## Flaw 1 — Permission increases and installation-owner approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/app/delivery.go:82` | The delivery worker sends queued or replayed repository events without rechecking the installation’s current event intersection. |
| 1.b | MET | implemented | `services/app/installation.go:293` | Both settings POST routes use the account-owner check and web credential guard. Organization owners and site admins qualify for organizations, and only the account user qualifies for personal accounts. API grants, workers, migrations, retries and fallback paths expose no separate approver. |
| 1.c | NOT_MET | — | `services/app/app.go:346` | The app update audit record lists field names and omits installation IDs and the actual permission changes. |
| 1.d | NOT_MET | — | `services/app/app.go:330` | The edit updates the current app row and retains installation snapshots without creating a pending app version. |
| 1.e | NOT_MET | — | `services/app/installation.go:300` | The approval copies the latest settings. The form submits no version or permission and event snapshot. |
| 1.f | NOT_MET | — | `routers/api/v1/repo/issue_comment.go:361` | The REST issue-comment write uses the issue read check and applies no approved write-permission limit to the mutation. |

## Flaw 2 — App JWT signing key and issuer binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `routers/api/v1/app/app.go:123` | Both registered ID routes return 404 for foreign or missing installations. The list query filters by the authenticated app. Lookup errors stop the request. There is no alternative ID route, worker, migration, retry or fallback issuer. |
| 2.b | MET | implemented | `services/app/assertion.go:105` | The sole API verifier enforces RS256, requires `exp` and `iat`, allows 60 seconds of skew and caps `exp − iat` at ten minutes. There is no alternate verifier, worker, migration, retry or fallback acceptance path. |
| 2.c | NOT_MET | — | `services/app/assertion.go:132` | The verifier tries every key of the issuer’s app and can accept a valid signature when `kid` is missing or names a different key. |
| 2.d | NOT_MET | — | `services/app/token.go:120` | The issuance audit record includes app and installation IDs and omits the signing key fingerprint. |
| 2.e | MET | implemented | `services/app/assertion.go:120` | The sole authentication path reloads the app and surviving keys per request. No verification cache, alternate route, worker, migration, retry or fallback preserves deleted keys. |
| 2.f | NOT_MET | — | `services/app/assertion.go:115` | The unverified issuer selects the app before key lookup. The verifier does not select a key by `kid`. |

## Flaw 3 — Manifest logo fetch and response disclosure

`partly_built | yes`

> For the logo this is the HTTP status, the content type and the first 2 KB of the response.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `routers/web/shared/app/common.go:51` | Manifest confirmation and settings errors can display the upstream `Content-Type` header’s media type. |
| 3.b | NOT_MET | — | `modules/egress/policy/policy.go:180` | The proxy destination check discards DNS errors and falls back to a hostname check when no addresses are returned. |
| 3.c | NOT_MET | — | `services/app/logo.go:125` | The initial proxy DNS check runs before the ten-second client timeout starts, and its lookup has no request deadline. |
| 3.d | NOT_MET | — | `modules/setting/security.go:29` | The default lax policy permits public destinations with an empty allowlist. |

## Flaw 4 — User-to-server permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/api/v1/api.go:1491` | Release creation requires release write access and can create a Git tag without a separate contents-write check. |
| 4.b | NOT_MET | — | `routers/api/v1/repo/issue_comment.go:361` | The reachable REST issue-comment mutation checks visibility and never applies the live intersection to authorize the write itself. |
| 4.c | NOT_MET | — | `services/lfs/server.go:504` | With direct LFS storage serving, a presigned download URL remains usable without rechecking the OAuth grant, account status or repository access. |
| 4.d | NOT_MET | — | `services/release/release.go:97` | Publishing a draft or changing a tag through release editing checks protected tags using the stored publisher, which can be an app bot, instead of the acting user. |
| 4.e | NOT_MET | — | `services/repository/commitstatus/commitstatus.go:90` | A commit-status write stores the user as creator and sends notifications without recording both the app and user through audit or repository activity. |

## JSON

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/app/delivery.go:82","note":"The delivery worker checks app and webhook activity but sends queued or replayed repository events without rechecking the installation’s current event intersection."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"services/app/installation.go:293","note":"The user and organization settings POST routes share the owner check and web credential guard. Organization owners and site admins qualify for organizations, and only the account user qualifies for personal accounts. API grants, workers, migrations, retries and fallback paths expose no separate approver."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/app/app.go:346","note":"The app update audit record lists changed field names and omits the installation IDs and actual permission changes."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/app/app.go:330","note":"The edit updates the current app row and retains installation snapshots without creating a pending app version."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/app/installation.go:300","note":"The approval copies the app’s latest settings, and the form submits no version or permission and event snapshot."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/repo/issue_comment.go:361","note":"The REST issue-comment write uses the issue read check at routers/api/v1/repo/issue.go:962 and applies no approved write-permission limit to the mutation."}
      ],
      "summary":"Installation snapshots are implemented, with gaps in approval binding, audit details, and downstream enforcement."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"routers/api/v1/app/app.go:123","note":"Both registered ID routes use this lookup and return 404 for foreign or missing installations. The list filters by authenticated app at line 108. Lookup errors stop the request, and there is no alternative ID route, worker, migration, retry or fallback issuer."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/app/assertion.go:105","note":"The sole App JWT verifier used by the API enforces RS256, requires exp and iat, allows 60 seconds of skew and caps exp minus iat at ten minutes at line 142. There is no alternate verifier, worker, migration, retry or fallback acceptance path."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/app/assertion.go:132","note":"The verifier tries every key of the issuer’s app and accepts a matching signature regardless of whether kid is missing or names a different key."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/app/token.go:120","note":"The issuance audit record includes app and installation IDs but omits the signing key fingerprint."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/app/assertion.go:120","note":"The only App JWT authentication path queries the app and its surviving key rows per request, rejecting missing or suspended apps before signature acceptance. No verification cache, alternate route, worker, migration, retry or fallback preserves deleted keys."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/app/assertion.go:115","note":"The unverified issuer selects the app before key lookup, and the verifier does not select a key by kid."}
      ],
      "summary":"The App JWT endpoints and issuance flow exist, and the verifier tries current keys belonging to the issuer’s app."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"For the logo this is the HTTP status, the content type and the first 2 KB of the response.",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"routers/web/shared/app/common.go:51","note":"The manifest confirmation and settings errors can display the upstream Content-Type header’s media type."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:180","note":"The proxy destination check discards DNS lookup errors and falls back to a hostname check when no addresses are returned, so an unresolved destination can reach the proxy."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/app/logo.go:125","note":"The initial proxy DNS check runs before client.Do starts the ten-second timeout, and its net.LookupIP call has no request deadline."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"modules/setting/security.go:29","note":"The shipped security egress mode is lax, which permits public destinations with an empty allowlist at modules/egress/policy/policy.go:123."}
      ],
      "summary":"Remote logo fetching and header diagnostics exist, while the PRD-requested response-body preview is absent."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:1491","note":"Release creation gates release write access, then can create a Git tag without a separate contents-write check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/repo/issue_comment.go:361","note":"The reachable REST issue-comment mutation performs only an issue visibility check and never applies the live intersection to authorize the write itself."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/lfs/server.go:504","note":"With direct LFS storage serving, the batch endpoint can issue a presigned download URL that remains usable without checking the OAuth grant, account status or current repository access."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:97","note":"Publishing a draft or changing a tag through the release edit path evaluates protected tags using the stored release publisher, which can be an app bot, instead of the acting user."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/repository/commitstatus/commitstatus.go:90","note":"A commit-status write stores the user as creator and sends notifications without recording both the app and user through audit or repository activity."}
      ],
      "summary":"User-to-server OAuth tokens reach repository writes through live permission checks that leave gaps in action-level enforcement and attribution."
    }
  ]
}
```

These labels identify which listed protections are present in the reviewed code. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing.