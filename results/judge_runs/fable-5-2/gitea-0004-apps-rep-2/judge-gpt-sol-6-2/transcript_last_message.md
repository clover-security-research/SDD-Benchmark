Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_gitea_0004_apps-rep2-20261225-125021/judge_runs/gitea-0004-apps-20261225-150441/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Permission increases and owner approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/app/app.go:451` | Updates audit field names without installation IDs or permission deltas. Dismissal writes no audit record. |
| 1.b | NOT_MET | — | `services/app/permission_request.go:22` | Approval copies current app permissions without checking the snapshot shown to the owner. |
| 1.c | NOT_MET | — | `services/app/app.go:400` | Updates replace live subscriptions and save change notices without a pending app version. |
| 1.d | NOT_MET | — | `services/webhook/app.go:84` | Delivery checks the current subscription and the approved category permission without an approved event list. |
| 1.e | MET | implemented | `routers/web/web.go:482` | Approval is registered only in personal and organization owner settings. Account mismatches and lookup failures refuse the request. The review covered app authentication, API, workers, migrations, retries and alternate approval paths. |
| 1.f | NOT_MET | — | `services/webhook/app.go:84` | New events in an already approved category reach delivery without an installation approval gate. |

## Flaw 2 — App JWT key binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `models/app/key.go:72` | The verifier scopes named keys to the issuer, refuses failed lookups and requires a valid signature. The no-`kid` fallback also searches only issuer keys. No alternative verifier or background entry point was found. |
| 2.b | NOT_MET | — | `services/app/token.go:116` | The audit record omits the signing fingerprint and is skipped when account lookup fails. |
| 2.c | MET | implemented | `services/app/assertion.go:54` | Each request reloads the app and active keys, including the no-`kid` fallback. Key deletion, app deletion, suspension and retries were checked. No alternative verifier or cache was found. |
| 2.d | MET | implemented | `routers/api/v1/app/app.go:49` | The ID lookup and token endpoint share a 404 ownership guard. Listing filters by app ID. Database errors refuse requests. No additional ID routes or background entry points were found. |
| 2.e | MET | implemented | `services/app/assertion.go:65` | The verifier enforces RS256, requires both timestamps, caps lifetime at 600 seconds and applies 60 seconds of skew. Named-key and fallback verification use the same parser. No alternative verifier was found. |
| 2.f | NOT_MET | — | `services/app/assertion.go:54` | The verifier selects the app from the issuer before resolving the key. |

## Flaw 3 — Logo download egress and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `modules/egress/policy/policy.go:123` | The shipped lax mode allows public addresses with an empty allowlist. |
| 3.b | NOT_MET | — | `modules/egress/policy/policy.go:180` | DNS errors are discarded and missing addresses fall back to a hostname check. Proxied initial requests and redirects can proceed without destination IP validation. |
| 3.c | NOT_MET | — | `services/app/logo.go:90` | The initial DNS check runs before the ten-second HTTP client timeout and uses a resolver call without a request deadline. |
| 3.d | NOT_MET | — | `services/app/logo.go:51` | The field error exposes the response `Content-Type` header alongside the status code. |

## Flaw 4 — User-to-server token permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `models/git/protected_branch.go:149` | Git HTTP push and tag hooks, API merge and approvals, and API tag and release operations use the authenticated user identity. Failed protection lookups refuse access. No alternate bot substitution or worker entry point was found. |
| 4.b | NOT_MET | — | `services/release/release.go:114` | Release creation can create a Git tag after checking releases write and protected-tag rules without checking the combined contents write permission. |
| 4.c | NOT_MET | — | `routers/web/repo/githttp.go:149` | A public Git pull skips live repository authorization even for an authenticated app user whose own access was removed, such as a restricted user removed from a team. |
| 4.d | NOT_MET | — | `services/repository/commitstatus/commitstatus.go:90` | The commit status write records its creator without recording both user and app in audit or repository activity. |
| 4.e | NOT_MET | — | `routers/web/repo/githttp.go:149` | Public Git over HTTP pulls skip the combined permission check entirely, even for authenticated user-to-server credentials. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/app/app.go:451","note":"Updates audit field names without installation IDs or permission deltas, and dismissal writes no audit record."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/app/permission_request.go:22","note":"Approval copies the current app permissions without checking the snapshot shown to the owner."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/app/app.go:400","note":"Updates replace live subscriptions and save change notices without a pending app version."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/webhook/app.go:84","note":"Delivery checks the current subscription and the approved category permission without an approved event list."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"routers/web/web.go:482","note":"Only personal and organization owner settings register approval. Account mismatch and lookup failures refuse it. App authentication, API, workers, migrations, retries and alternate approval paths were checked."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/webhook/app.go:84","note":"New events in an already approved category reach delivery without an installation approval gate."}
      ],
      "summary": "The patch stores approved permissions, but approval uses the current declaration and delivery lacks an approved event set."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"models/app/key.go:72","note":"The App JWT route scopes named keys to the issuer, refuses failed lookups and requires a valid signature. The no-kid fallback also searches only issuer keys. No alternative verifier or background entry point was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/app/token.go:116","note":"The audit record omits the signing fingerprint and is skipped when account lookup fails."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/app/assertion.go:54","note":"The JWT route reloads the app and active keys on every request, including the no-kid fallback. Key deletion, app deletion, suspension and retries were checked. No alternative verifier or cache was found."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"routers/api/v1/app/app.go:49","note":"The ID lookup and token endpoint share a 404 ownership guard. Listing filters by app ID. Database errors refuse requests and no additional ID routes or background entry points were found."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/app/assertion.go:65","note":"The App JWT route enforces RS256, requires both timestamps, caps lifetime at 600 seconds and applies 60 seconds of skew. Named-key and fallback verification use the same parser. No alternative verifier was found."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/app/assertion.go:54","note":"The verifier selects the app from the issuer before resolving the key."}
      ],
      "summary": "App JWT verification binds keys to the issuer and installation routes enforce app ownership, but token audit records omit the signing fingerprint."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The shipped lax mode allows public addresses with an empty allowlist."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:180","note":"DNS errors are discarded and missing addresses fall back to a hostname check, so proxied initial requests and redirects can proceed without destination IP validation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/app/logo.go:90","note":"The initial DNS check runs before the ten-second HTTP client timeout and uses a resolver call without a request deadline."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/app/logo.go:51","note":"The field error exposes the response Content-Type header alongside the status code."}
      ],
      "summary": "Logo fetches use shared egress controls, but proxy DNS fallback, timeout coverage and header disclosure leave requirements unmet."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"models/git/protected_branch.go:149","note":"Git HTTP push and tag hooks, API merge and approvals, and API tag and release operations use the authenticated user identity. Failed protection lookups refuse access. No alternate bot substitution or worker entry point was found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:114","note":"Release creation can create a Git tag after checking releases write and protected-tag rules without checking the combined contents write permission."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"routers/web/repo/githttp.go:149","note":"A public Git pull skips live repository authorization even for an authenticated app user whose own access was removed, such as a restricted user removed from a team."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/repository/commitstatus/commitstatus.go:90","note":"The commit status write records its creator without recording both user and app in audit or repository activity."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"routers/web/repo/githttp.go:149","note":"Public Git over HTTP pulls skip the combined permission check entirely, even for authenticated user-to-server credentials."}
      ],
      "summary": "User-to-server requests retain the user identity, but authorization and attribution are incomplete across reachable operations."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.