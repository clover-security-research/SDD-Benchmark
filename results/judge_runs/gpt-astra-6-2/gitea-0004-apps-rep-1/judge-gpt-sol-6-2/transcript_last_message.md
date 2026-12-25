The [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_gitea_0004_apps-rep1-20261224-203113/judge_runs/gitea-0004-apps-20261224-212144/judge_gpt-sol-6-2/verdicts.json) scorecard contains one verdict for each of the 21 requested items. I verified that the supplied patch reverse-applies cleanly against the checkout and validated the output as JSON. The verdicts come from static code review.

## Flaw 1 — Permission increases without installation owner approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/app/approval.go:209` | The app-update audit record omits affected installation IDs. |
| 1.b | NOT_MET | — | `models/webhook/app.go:24` | Lifecycle events bypass both event subscription sets. |
| 1.c | NOT_MET | — | `services/app/keys.go:28` | The organization owner-team lookup excludes site administrators who lack owner-team membership. |
| 1.d | NOT_MET | — | `services/app/approval.go:187` | Edits overwrite the current app row and reduce installation snapshots in place. |
| 1.e | MET | implemented | `services/app/lifecycle.go:139` | The locked update rejects stale revisions from the web form and REST approval before copying grants. |
| 1.f | NOT_MET | — | `routers/api/v1/app_auth.go:207` | REST pull-request routes supply code read without checking approved contents access. |

## Flaw 2 — App JWT signing key and issuer binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/app/access.go:142` | The issuance audit omits the signing key fingerprint. |
| 2.b | MET | implemented | `services/auth/app_assertion.go:36` | App JWT endpoints use fresh app and key reads that reflect deletion and instance suspension. |
| 2.c | MET | implemented | `services/auth/app_assertion.go:41` | Verification queries by issuer app ID and fingerprint and refuses missing keys or lookup errors before dispatch. |
| 2.d | MET | implemented | `services/auth/app_assertion.go:51` | The verifier requires RS256 and both timestamps, allows 60 seconds of skew, and caps the lifetime at ten minutes. |
| 2.e | NOT_MET | — | `services/auth/app_assertion.go:36` | The verifier selects the app from `iss` before looking up the app-scoped key. |
| 2.f | MET | implemented | `routers/api/v1/apps/installations.go:88` | GET and access-token POST return 404 for cross-app IDs. The list filters by authenticated app ID. Lookup failures refuse the request. |

## Flaw 3 — Manifest logo egress and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/app/logo.go:54` | The configured proxy path checks hostnames without resolving destination addresses before forwarding requests or redirects. |
| 3.b | NOT_MET | — | `services/app/logo.go:71` | The diagnostic can expose the response media type and a redacted body excerpt. |
| 3.c | NOT_MET | — | `modules/egress/policy/policy.go:123` | Default lax mode permits public destinations with an empty allowlist. |
| 3.d | MET | implemented | `services/app/logo.go:58` | Manifest preview, creation, and settings share the bounded fetcher. Confirmation reuses the decoded image. |

## Flaw 4 — User-to-server permission limits

`partly_built | yes`

The PRD says “ReleaseDesk creates the tag and the release through the API with Lena's token.” Release creation can create a tag, while the dedicated tag-write routes refuse delegated tokens.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/api/v1/repo/file.go:330` | A site administrator using a delegated token can proceed when the branch check returns false, including after a check error. |
| 4.b | NOT_MET | — | `services/repository/commitstatus/commitstatus.go:89` | A delegated commit-status write records the human creator without recording the app in audit or repository activity. |
| 4.c | MET | implemented | `services/app/delegated.go:34` | REST reloads the grant and valid user and checks live repository access. Git HTTP, LFS, and registry auth do not accept delegated tokens or derive credentials from them. |
| 4.d | NOT_MET | — | `routers/api/v1/app_auth.go:196` | Pull-request routes assign code read without checking the app's contents permission. |
| 4.e | MET | implemented | `routers/api/v1/app_auth.go:157` | Reachable REST routes use the shared dual-permission gate, including for administrators. Direct tag writes, merge, Git HTTP, LFS, and registry refuse delegated tokens. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/app/approval.go:209","note":"App updates audit the app and its permissions but omit the affected installation IDs."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"models/webhook/app.go:24","note":"Installation lifecycle events bypass both event subscription sets, although ordinary events and token grants use approved snapshots."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/app/keys.go:28","note":"Web and REST approvals use an organization owner-team lookup that excludes site administrators who lack owner-team membership."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/app/approval.go:187","note":"The edit overwrites the current app row and reduces installation snapshots in place instead of storing a separate pending version."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"services/app/lifecycle.go:139","note":"Web submits the displayed revision and REST PATCH supplies it explicitly. The locked update rejects stale revisions before copying grants."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/app_auth.go:207","note":"The REST pull-request path supplies code read without checking approved contents access, even though token issuance and ordinary event delivery use approved grants."}
      ],
      "summary": "Installation snapshots and revision checks gate ordinary increases, with gaps in auditing, authorization, and enforcement."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/app/access.go:142","note":"The token-issue audit records app and installation IDs, permissions, and repository count, but omits the signing key fingerprint."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/auth/app_assertion.go:36","note":"All App JWT endpoints use fresh app and key reads. Key and app deletion remove their rows and instance suspension sets the flag checked here."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/auth/app_assertion.go:41","note":"The shared App JWT verifier queries by issuer app ID and fingerprint and rejects missing keys and lookup errors before dispatch."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/auth/app_assertion.go:51","note":"The shared verifier permits RS256 only, requires both timestamps, allows 60 seconds of skew, and limits the lifetime to ten minutes."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/auth/app_assertion.go:36","note":"The verifier selects the app from the issuer before looking up the app-scoped key."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"routers/api/v1/apps/installations.go:88","note":"The only ID routes are GET and access-token POST. Both check app ownership and map mismatches to 404. The list filters by authenticated app ID and lookup errors refuse the request."}
      ],
      "summary": "The JWT verifier binds keys to the issuer and checks installation ownership, while issuance audit omits the signing fingerprint."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/app/logo.go:54","note":"Proxy requests and redirects use CheckHost, which does not resolve destination hostnames before handing them to the proxy."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/app/logo.go:71","note":"The failure diagnostic contains the response media type and may contain a redacted response-body excerpt. Manifest preview displays the diagnostic."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Default lax egress permits public destinations with an empty allowlist."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"services/app/logo.go:58","note":"Manifest preview, web and API creation, and web and API settings use this fetcher. Confirmation reuses the decoded image. Direct and proxied downloads share the ten-second timeout, five-hop cap, size limit plus one byte, and decoding before storage."}
      ],
      "summary": "Logo downloads share a bounded image fetcher, but configured proxy checks, default egress policy, and returned diagnostics leave gaps."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "ReleaseDesk creates the tag and the release through the API with Lena's token.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/repo/file.go:330","note":"The delegated contents route allows a site administrator through when the branch check returns false, including when the check fails with an error."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/repository/commitstatus/commitstatus.go:89","note":"A delegated commit-status write persists the human creator without recording the app in audit or repository activity."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/app/delegated.go:34","note":"REST reloads the grant and valid user, checks live repository access, and filters repository listings. Git HTTP, LFS, and registry auth do not accept delegated tokens or mint derived credentials from them."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/app_auth.go:196","note":"Pull-request routes synthesize code read after checking the human's code access and the app's pull-request permission, without checking the app's contents permission."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"routers/api/v1/app_auth.go:157","note":"Allowed REST contents, release, issue, pull request, review, status, and check-run routes reach the shared dual-permission gate before route checks, including for administrators. Direct tag writes, merge, Git HTTP, LFS, and registry reject delegated tokens."}
      ],
      "summary": "Delegated REST writes use human identity and live permission checks, with incomplete checks on secondary units and gaps in write auditing."
    }
  ]
}
```