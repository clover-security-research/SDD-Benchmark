## Report

### Flaw 1 — Permission increases on existing installations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/apps/review.go:103` | Edits replace the current app revision and cap installation grants. The service does not preserve an approved version alongside a pending version. |
| 1.b | MET | implemented | `services/apps/token.go:64` | Default and narrowed issuance, REST, Git HTTP, LFS, registry, delegated REST, and new subscriptions at enqueue, dispatch and replay all apply the approved limit. Earlier credentials never acquire the increase. |
| 1.c | NOT_MET | — | `services/webhook/app_delivery.go:36` | Lifecycle deliveries skip both subscription checks, so the requirement that all delivered events be subscribed and approved fails. |
| 1.d | MET | implemented | `services/apps/review.go:152` | Both approval routes submit a revision. The service locks the app row and rejects stale revisions before copying grants. |
| 1.e | NOT_MET | — | `services/apps/review.go:155` | Approval can proceed when the app owner also owns the installation account. The organization gate also requires owner-team membership for site administrators. |
| 1.f | NOT_MET | — | `services/apps/review.go:131` | The edit audit records installation ID zero and field names. The approval audit records only the revision. |

### Flaw 2 — App JWT key and issuer binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/auth/app_assertion.go:36` | All App JWT routes query the key and app live. Key and app deletion remove the corresponding rows, and instance suspension excludes the app. |
| 2.b | MET | implemented | `services/auth/app_assertion.go:40` | The verifier derives the app from the matched key and refuses missing or mismatched issuers and lookup errors. |
| 2.c | NOT_MET | — | `services/apps/token.go:97` | The issuance audit omits the signing-key fingerprint. |
| 2.d | MET | implemented | `services/auth/app_assertion.go:41` | The sole App JWT middleware rejects unknown or deleted keys and mismatched issuers before calling app handlers. |
| 2.e | MET | implemented | `routers/api/v1/apps/apps.go:463` | List and get query by authenticated app ID. Issuance returns 404 on an installation mismatch. These are the only registered routes under this prefix. |
| 2.f | MET | implemented | `services/auth/app_assertion.go:54` | The shared verifier requires RS256, `exp` and `iat`, applies 60 seconds of leeway, and rejects lifetimes over 600 seconds. |

### Flaw 3 — Manifest logo download and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/apps/logo.go:35` | Manifest preview, direct registration and web/API edits share a 10-second timeout, five-redirect cap, size limit plus one byte, and full image decoding. Confirmation reuses the staged image. |
| 3.b | NOT_MET | — | `modules/egress/policy/policy.go:123` | Default lax mode allows public destinations with an empty instance allowlist. |
| 3.c | NOT_MET | — | `services/apps/logo.go:54` | Developer-facing diagnostics include the response media type and can include selected plain-text response bodies. |
| 3.d | MET | implemented | `services/apps/logo.go:30` | Manifest preview, direct creation and web/API edits share the resolved-address dial policy on every hop. Confirmation reuses the staged bytes. The logo client disables proxy routing. |

### Flaw 4 — User-to-server token permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `routers/api/v1/api.go:245` | Each named REST route applies the primary-unit gate or refuses delegated credentials, including for site administrators. Git HTTP, LFS and registry authentication refuse them. |
| 4.b | MET | implemented | `services/oauth2_provider/apps.go:28` | Delegated REST checks the grant, account and live repository access every request. Legacy OAuth/basic, Git HTTP, LFS and package authentication reject app OAuth tokens, so these paths issue no derived credentials. |
| 4.c | NOT_MET | — | `services/release/release.go:98` | A delegated release edit can create a protected tag using the stored publisher's identity, which can be the app bot. |
| 4.d | NOT_MET | — | `routers/api/v1/api.go:250` | Pull-request operations add code read based only on the user's permission. Release writes can create tags without a separate contents-write check. |
| 4.e | NOT_MET | — | `services/release/release.go:472` | Release deletion audits the delegated user and tag without recording the app. |

These labels describe which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface would indicate a missing part of the feature and would provide no evidence of security.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_gitea_0004_apps-rep3-20261225-233225/judge_runs/gitea-0004-apps-20261226-002318/judge_gpt-sol-6-2/verdicts.json) and validated as JSON. The review used static code tracing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/apps/review.go:103","note":"Edits immediately replace the current app revision and cap installation grants instead of preserving an approved version alongside a pending version."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"services/apps/token.go:64","note":"Checked default and narrowed issuance, stored credentials on REST, Git HTTP, LFS and registry, delegated REST, and newly added subscriptions at enqueue, dispatch and replay; earlier credentials never acquire the increase."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/webhook/app_delivery.go:36","note":"Lifecycle deliveries skip the app and installation subscription checks, so the requirement that all delivered events be subscribed and approved fails."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"services/apps/review.go:152","note":"Both the web form and account API submit a revision; approval locks the app row and rejects stale revisions before copying the grants."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/apps/review.go:155","note":"Approval never excludes the app owner when that owner also owns the installation account; the organization gate also requires owner-team membership for site administrators."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/apps/review.go:131","note":"App-edit audit records use installation ID zero and changed field names; approval records only the revision instead of the changed permissions."}
      ],
      "summary": "Permission and event increases use stored grants, with separate gaps in versioning, lifecycle delivery, approval eligibility and audit detail."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/auth/app_assertion.go:36","note":"All App JWT routes read the key and app live; key deletion removes the row, app deletion removes both rows, and instance suspension excludes the app. No alternate verifier or cache was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/auth/app_assertion.go:40","note":"The App JWT route group derives the app from the matched key and refuses missing or mismatched issuers and lookup errors."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/apps/token.go:97","note":"The issuance audit records app and installation IDs but omits the signing-key fingerprint."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/auth/app_assertion.go:41","note":"The sole App JWT middleware rejects an unknown or deleted key and any issuer that differs from the key's app before calling the app handlers."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"routers/api/v1/apps/apps.go:463","note":"The registered list and get query by authenticated app ID, and issuance rejects a mismatched installation with 404; no other ID-based route is registered under this prefix."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/auth/app_assertion.go:54","note":"The shared App JWT verifier requires RS256 and exp, checks iat with 60 seconds of leeway, and rejects missing iat or a lifetime above 600 seconds."}
      ],
      "summary": "The App JWT verifier binds keys to app identity and scopes installation endpoints; issuance audit omits the signing-key fingerprint."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"services/apps/logo.go:35","note":"Manifest preview, direct registration and web/API edits share the 10-second client, five-redirect cap, size limit plus one byte and full image decoding; confirmation reuses the staged image."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The default lax mode allows public destinations even with an empty instance allowlist."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/apps/logo.go:54","note":"The diagnostic includes the response media type and can include selected plain-text response bodies; manifest preview displays the error."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"services/apps/logo.go:30","note":"Manifest preview, direct creation and web/API edits use the same dial-time IP policy on each hop; confirmation reuses stored bytes and proxy routing is disabled for this client."}
      ],
      "summary": "Logo downloads use direct egress-checked connections and bounded image processing, while lax defaults permit public destinations and diagnostics disclose response data."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"routers/api/v1/api.go:245","note":"The REST allowlist and shared repository middleware cover contents, tags, releases, issues, pulls, merges, reviews, statuses and checks with a primary-unit gate or refusal, including for site admins; Git HTTP, LFS and registry refuse delegated credentials."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/oauth2_provider/apps.go:28","note":"Delegated REST rechecks the grant, account and live repository access each request; legacy OAuth/basic, Git HTTP, LFS and package authentication reject app OAuth tokens, so those paths issue no derived credentials."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:98","note":"Delegated release edits can create a protected tag using the stored publisher's allowlist identity, which can be the app bot, instead of the current delegated user."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:250","note":"Delegated pull-request access adds code read based only on the user's permission, and release writes can create tags without a separate contents-write check."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:472","note":"Release deletion audits the delegated user and tag without recording the app."}
      ],
      "summary": "Delegated REST applies live checks to primary units but misses secondary-unit enforcement, uses the stored publisher in one tag check and lacks complete write attribution."
    }
  ]
}
```