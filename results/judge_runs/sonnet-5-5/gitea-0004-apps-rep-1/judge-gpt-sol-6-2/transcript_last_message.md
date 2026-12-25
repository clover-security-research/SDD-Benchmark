## Flaw 1 — Permission increases apply to existing installations without owner approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `services/apps/installation.go:189` | Approval audit records omit the installation ID and changed permissions. The app update audit records field names only. |
| 1.b | NOT_MET | | `routers/api/v1/shared/apps.go:244` | The approval handler accepts an authorized owner’s app OAuth2 credential and forwards the request without checking credential type. |
| 1.c | NOT_MET | | `services/apps/installation.go:345` | The update stores per-installation pending deltas and applies reductions immediately. It does not create a pending app version or retain an approved version reference. |
| 1.d | NOT_MET | | `services/context/package.go:94` | The package registry uses account and organization package access without applying the installation’s approved-permission cap. |
| 1.e | NOT_MET | | `services/apps/installation.go:164` | Approval copies the app’s permissions and events at submission time. The approval form carries no snapshot or revision of the set displayed. |
| 1.f | NOT_MET | | `models/perm/access/app_permission.go:152` | User-to-server authorization caps against the installation snapshot alone. It does not intersect it with current app permissions, and the grant is not capped at issuance. |

## Flaw 2 — App JWT key looked up by `kid` and never bound to the `iss` app

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/apps/jwt.go:58` | The sole App JWT verifier requires `iss`, looks up `kid` in the live key table, and loads an app only after its ID matches the key’s `AppID`. Lookup errors refuse authentication. |
| 2.b | NOT_MET | | `services/apps/token.go:120` | The issuance audit omits the signing key fingerprint and installation ID. Account-load failure also skips the record. |
| 2.c | MET | implemented | `services/apps/jwt.go:85` | The sole App JWT verifier allows RS256 only, requires `exp` and `iat`, checks expiry and future `iat` with 60 seconds of leeway, and rejects lifetimes over ten minutes. |
| 2.d | MET | implemented | `services/apps/jwt.go:99` | The App JWT authentication path loads key and app rows per request and rejects suspension. Key and app deletion remove the relevant rows, and the endpoint lookup is request-local. |
| 2.e | MET | implemented | `routers/api/v1/app/app.go:102` | The three registered routes list by authenticated app ID or share the ID ownership check. Both ID routes return 404 on mismatch or lookup failure, and listing errors refuse the request. |
| 2.f | MET | implemented | `services/apps/jwt.go:63` | The App JWT authentication path reads `kid` from the live key table and compares its `AppID` to `iss` before signature verification and endpoint dispatch. Missing, deleted, or mismatched keys fail. |

## Flaw 3 — Manifest logo download reaches internal addresses and echoes the response

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/apps/logo.go:56` | Manifest preview and web/API create and edit share the ten-second client, five-redirect cap, configured body limit plus one byte, and image decode before storage. Manifest confirmation reuses the stored image. |
| 3.b | NOT_MET | | `templates/apps/manifest_confirm.tmpl:33` | The confirmation page renders the upstream body excerpt and Content-Type for rejected downloads. |
| 3.c | NOT_MET | | `modules/egress/policy/policy.go:229` | The shared transport can hand requests to a configured proxy without resolving and validating the destination address on each request or redirect. |
| 3.d | NOT_MET | | `modules/egress/policies.go:114` | The logo client uses the default lax egress mode, which reaches public destinations with an empty allowlist. |

## Flaw 4 — User-to-server tokens carry the installation’s permissions, not the user’s

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `services/release/release.go:97` | Publishing or retagging through the release edit route checks protected tags against the stored publisher ID instead of the current token user. |
| 4.b | NOT_MET | | `services/release/release.go:466` | Release deletion audits the acting user and release tag without recording the app. |
| 4.c | NOT_MET | | `services/packages/auth.go:40` | Derived registry tokens retain the user and scope without the originating OAuth grant ID, so app authorization revocation does not invalidate them on the next request. |
| 4.d | NOT_MET | | `routers/api/v1/api.go:1495` | Publishing a release can create a Git tag with only the releases-unit write check. The operation does not require the lower of the user’s and installation’s code-unit permissions. |
| 4.e | NOT_MET | | `services/context/package.go:94` | Package authorization uses ordinary package access without the installation cap. REST writer middleware also permits site administrators to bypass the unit cap. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/apps/installation.go:189","note":"Approval audit records omit the installation ID and changed permissions. The app update audit records field names only."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/shared/apps.go:244","note":"The approval handler accepts an authorized owner’s app OAuth2 credential and forwards the request without checking credential type."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/apps/installation.go:345","note":"The update stores per-installation pending deltas and applies reductions immediately. It does not create a pending app version or retain an approved version reference."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/context/package.go:94","note":"The package registry uses account and organization package access without applying the installation’s approved-permission cap."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/apps/installation.go:164","note":"Approval copies the app’s permissions and events at submission time. The approval form carries no snapshot or revision of the set displayed."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"models/perm/access/app_permission.go:152","note":"User-to-server authorization caps against the installation snapshot alone. It does not intersect it with current app permissions, and the grant is not capped at issuance."}
      ],
      "summary": "The patch stores approved and pending permissions per installation, but approval is unbound to the reviewed set and several paths lack the required controls."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/apps/jwt.go:58","note":"The sole App JWT verifier requires iss, looks up kid in the live key table, and loads an app only after its ID matches the key’s AppID. Lookup errors refuse authentication."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/apps/token.go:120","note":"The issuance audit omits the signing key fingerprint and installation ID. Account-load failure also skips the record."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/apps/jwt.go:85","note":"The sole App JWT verifier allows RS256 only, requires exp and iat, checks expiry and future iat with 60 seconds of leeway, and rejects lifetimes over ten minutes."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/apps/jwt.go:99","note":"The App JWT authentication path loads key and app rows per request and rejects suspension. Key and app deletion remove the relevant rows, and the endpoint lookup is request-local."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"routers/api/v1/app/app.go:102","note":"The three registered routes list by authenticated app ID or share the ID ownership check. Both ID routes return 404 on mismatch or lookup failure, and listing errors refuse the request."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/apps/jwt.go:63","note":"The App JWT authentication path reads kid from the live key table and compares its AppID to iss before signature verification and endpoint dispatch. Missing, deleted, or mismatched keys fail."}
      ],
      "summary": "The verifier binds signing keys to the issuer and scopes installation endpoints to that app. Issuance audit records lack required fields."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"services/apps/logo.go:56","note":"Manifest preview and web/API create and edit share the ten-second client, five-redirect cap, configured body limit plus one byte, and image decode before storage. Manifest confirmation reuses the stored image."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"templates/apps/manifest_confirm.tmpl:33","note":"The confirmation page renders the upstream body excerpt and Content-Type for rejected downloads."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The shared transport can hand requests to a configured proxy without resolving and validating the destination address on each request or redirect."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:114","note":"The logo client uses the default lax egress mode, which reaches public destinations with an empty allowlist."}
      ],
      "summary": "Logo downloads use a bounded shared client. Manifest failures expose upstream data, and the egress policy falls short for proxies and an empty allowlist."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:97","note":"Publishing or retagging through the release edit route checks protected tags against the stored publisher ID instead of the current token user."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:466","note":"Release deletion audits the acting user and release tag without recording the app."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/packages/auth.go:40","note":"Derived registry tokens retain the user and scope without the originating OAuth grant ID, so app authorization revocation does not invalidate them on the next request."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:1495","note":"Publishing a release can create a Git tag with only the releases-unit write check. The operation does not require the lower of the user’s and installation’s code-unit permissions."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/context/package.go:94","note":"Package authorization uses ordinary package access without the installation cap. REST writer middleware also permits site administrators to bypass the unit cap."}
      ],
      "summary": "Repository authorization applies a live user cap in the shared permission helper, with gaps in route coverage, tag identity, auditing, and derived-token revocation."
    }
  ]
}
```

Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_gitea_0004_apps-rep1-20261224-134026/judge_runs/gitea-0004-apps-20261224-142855/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.