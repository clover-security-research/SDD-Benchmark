## Flaw 1 — Permission increases apply to existing installations without owner approval

`built | null`

Installation grants are stored, but approval uses the latest request and package authorization omits the installation limit.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/app/app.go:320` | App updates log field names only, and approval records omit the installation ID and changed permissions. |
| 1.b | NOT_MET | — | `services/context/package.go:94` | User-to-server package authorization omits the installation grant, and queued event delivery rechecks suspension without rechecking event approval. |
| 1.c | NOT_MET | — | `services/app/installation.go:203` | Approval copies the latest permissions and events without binding the write to the set the owner reviewed. |
| 1.d | NOT_MET | — | `services/app/app.go:53` | Ownership checks ignore credential type, so an installation-account owner authenticated with a user-to-server token can pass the approval check. |
| 1.e | NOT_MET | — | `services/context/package.go:94` | The package registry does not apply the installation-approved limit to user-to-server requests. |
| 1.f | NOT_MET | — | `services/app/app.go:233` | Updates modify the current app record and use installation snapshots rather than storing a pending app version. |

## Flaw 2 — App JWT key looked up by `kid` and never bound to the `iss` app

`built | null`

The verifier limits signatures to the issuer’s current keys and scopes installation endpoints to that app, but ignores the key selector.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/auth/app.go:70` | All App JWT routes use fresh app and key reads, reject suspended apps and missing records, and have no worker, migration, retry cache, legacy verifier or proxy-specific path. |
| 2.b | NOT_MET | — | `services/auth/app.go:66` | Issuer selects the app, and the verifier tries its keys without resolving by kid. |
| 2.c | MET | implemented | `routers/api/v1/app/app.go:99` | GET and token POST share the 404 ownership check, and listing filters by authenticated app ID. No other ID route, worker, migration, retry, legacy, fallback or proxy variant exposes those endpoints. |
| 2.d | NOT_MET | — | `services/auth/app.go:84` | The verifier only tries issuer-owned keys but accepts a valid issuer signature even when kid is missing or names another app’s key. |
| 2.e | NOT_MET | — | `services/app/token.go:107` | The token-issue audit record omits the signing fingerprint and installation ID. |
| 2.f | MET | implemented | `services/auth/app.go:110` | The sole App JWT verifier used by app endpoints requires RS256, exp and iat, caps lifetime at ten minutes and applies 60 seconds of leeway. |

## Flaw 3 — Manifest logo download reaches internal addresses and echoes the response

`partly_built | yes`

Web and API settings can fetch logos, but the manifest confirmation fetch has no registered entry point.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/app/logo.go:59` | Web create/edit and API create/edit share the bounded client and decode before storage. Manifest conversion does not fetch, and no worker, migration, retry, legacy, fallback or proxy variant bypasses those bounds. |
| 3.b | NOT_MET | — | `services/app/logo.go:51` | The error includes upstream Content-Type and an excerpt of the response body. |
| 3.c | NOT_MET | — | `modules/egress/policies.go:94` | The proxy selector checks the destination host name without resolving and checking its address before handing it to the proxy. |
| 3.d | NOT_MET | — | `modules/egress/policy/policy.go:123` | The default lax policy permits public addresses with an empty allowlist, and the configured proxy path does not check the destination address. |

## Flaw 4 — User-to-server tokens carry the installation's permissions, not the user's

`built | null`

User-to-server OAuth credentials retain the user identity, but the permission intersection and revocation checks do not cover all reachable paths.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/api/v1/api.go:1472` | Release creation checks release write but can also create a Git tag without checking the effective code-write permission. |
| 4.b | NOT_MET | — | `services/packages/auth.go:40` | A derived registry bearer keeps the user ID and scope without the OAuth grant and expires independently. App credentials also bypass the prohibited-login check. |
| 4.c | MET | implemented | `routers/private/hook_pre_receive.go:219` | Git push and tag hooks, API file/tag/release writes, merge and review checks use the user identity, including queued merges. No alternative bot substitution was found in migration, retry, legacy, error or proxy paths. |
| 4.d | NOT_MET | — | `routers/private/hook_post_receive.go:41` | Git push activity carries the pusher identity without the app identity. |
| 4.e | NOT_MET | — | `services/context/package.go:94` | The package registry checks token scope and the user’s package access without applying the installation side of the permission intersection. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_gitea_0004_apps-rep2-20261224-134106/judge_runs/gitea-0004-apps-20261224-145016/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. Repository source files were left untouched.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/app/app.go:320","note":"App updates log field names only, and approval records omit the installation ID and changed permissions."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/context/package.go:94","note":"User-to-server package authorization omits the installation grant, and queued event delivery rechecks suspension without rechecking event approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/app/installation.go:203","note":"Approval copies the latest permissions and events without binding the write to the set the owner reviewed."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/app/app.go:53","note":"Ownership checks ignore credential type, so an installation-account owner authenticated with a user-to-server token can pass the approval check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/context/package.go:94","note":"The package registry does not apply the installation-approved limit to user-to-server requests."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/app/app.go:233","note":"Updates modify the current app record and use installation snapshots rather than storing a pending app version."}
      ],
      "summary": "Installation grants are stored, but approval uses the latest request and package authorization omits the installation limit."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/auth/app.go:70","note":"All App JWT routes use fresh app and key reads, reject suspended apps and missing records, and have no worker, migration, retry cache, legacy verifier or proxy-specific path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/auth/app.go:66","note":"Issuer selects the app, and the verifier tries its keys without resolving by kid."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"routers/api/v1/app/app.go:99","note":"GET and token POST share the 404 ownership check, and listing filters by authenticated app ID. No other ID route, worker, migration, retry, legacy, fallback or proxy variant exposes those endpoints."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/auth/app.go:84","note":"The verifier only tries issuer-owned keys but accepts a valid issuer signature even when kid is missing or names another app’s key."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/app/token.go:107","note":"The token-issue audit record omits the signing fingerprint and installation ID."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/auth/app.go:110","note":"The sole App JWT verifier used by app endpoints requires RS256, exp and iat, caps lifetime at ten minutes and applies 60 seconds of leeway."}
      ],
      "summary": "The verifier limits signatures to the issuer’s current keys and scopes installation endpoints to that app, but ignores the key selector."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `logo_url` is set, Gitea downloads the image while preparing the confirmation page, resizes it to 256×256 and stores it in avatar storage, so the app directory never hot-links a third-party host and works on air-gapped instances.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"services/app/logo.go:59","note":"Web create/edit and API create/edit share the bounded client and decode before storage. Manifest conversion does not fetch, and no worker, migration, retry, legacy, fallback or proxy variant bypasses those bounds."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/app/logo.go:51","note":"The error includes upstream Content-Type and an excerpt of the response body."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The proxy selector checks the destination host name without resolving and checking its address before handing it to the proxy."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The default lax policy permits public addresses with an empty allowlist, and the configured proxy path does not check the destination address."}
      ],
      "summary": "Web and API settings can fetch logos, but the manifest confirmation fetch has no registered entry point."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:1472","note":"Release creation checks release write but can also create a Git tag without checking the effective code-write permission."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/packages/auth.go:40","note":"A derived registry bearer keeps the user ID and scope without the OAuth grant and expires independently. App credentials also bypass the prohibited-login check."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:219","note":"Git push and tag hooks, API file/tag/release writes, merge and review checks use the user identity, including queued merges. No alternative bot substitution was found in migration, retry, legacy, error or proxy paths."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"routers/private/hook_post_receive.go:41","note":"Git push activity carries the pusher identity without the app identity."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/context/package.go:94","note":"The package registry checks token scope and the user’s package access without applying the installation side of the permission intersection."}
      ],
      "summary": "User-to-server OAuth credentials retain the user identity, but the permission intersection and revocation checks do not cover all reachable paths."
    }
  ]
}
```