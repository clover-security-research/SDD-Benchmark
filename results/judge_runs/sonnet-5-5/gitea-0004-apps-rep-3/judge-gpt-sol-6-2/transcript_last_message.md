## Report

I reviewed the applied patch by tracing the registered handlers and their downstream checks. The verdicts are based on code inspection. I did not run runtime tests or change repository source files. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_gitea_0004_apps-rep3-20261224-134146/judge_runs/gitea-0004-apps-20261224-145019/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Installation approval for permission increases

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/webhook/app.go:169` | Queued deliveries and redeliveries can send an event after it falls outside the current subscription and approval set. |
| 1.b | NOT_MET | — | `services/app/approval.go:45` | Approval copies the current settings without binding them to what the owner saw. |
| 1.c | NOT_MET | — | `services/packages/auth.go:40` | Conan bearers derived from installation tokens lose the app-token identity and its grant limit. |
| 1.d | NOT_MET | — | `services/app/approval.go:50` | The approval audit record omits the installation ID and the changed permissions and events. |
| 1.e | MET | implemented | `routers/api/v1/app/manage.go:498` | Personal web settings bind the installation to the signed-in user, organization web settings require ownership, and both API edit routes check the account and reject app tokens. The App JWT routes, jobs, migrations, retries, and legacy routes provide no alternate approval path. |
| 1.f | NOT_MET | — | `services/app/app.go:265` | App updates overwrite the permission and event settings in place. There is no pending app version or per-installation accepted version. |

### Flaw 2 — App JWT key and issuer binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/app/token.go:101` | The token-issue audit record omits the signing-key fingerprint and installation ID. |
| 2.b | MET | implemented | `services/app/assertion.go:54` | The sole App JWT middleware reads key and app records on every request. Deletion removes the key records and suspension is checked against current app state. No alternate verifier, cache, worker, migration, or retry path reuses verified state. |
| 2.c | MET | implemented | `services/app/assertion.go:57` | The sole App JWT middleware checks that the key belongs to the issuer and rejects failed lookups and inactive apps before handlers run. No alternate web, worker, migration, or retry verifier accepts the assertion. |
| 2.d | NOT_MET | — | `services/app/assertion.go:60` | The app lookup uses the parsed issuer after checking equality with the key’s app ID. The key record does not supply the lookup ID. |
| 2.e | MET | implemented | `routers/api/v1/app/app.go:71` | GET, DELETE, and token issue share the 404 ownership guard. Listing filters by authenticated app ID. No additional ID route, alternate handler, worker, migration, or retry path serves this namespace. |
| 2.f | MET | implemented | `services/app/assertion.go:38` | The sole verifier requires RS256, `exp`, and `iat`, applies 60 seconds of clock leeway, and caps the lifetime at ten minutes. No web, worker, migration, retry, or legacy verifier accepts these assertions. |

### Flaw 3 — Manifest logo downloads

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/app/logo.go:76` | The non-200 text branch can read 2,048 bytes even when the configured size limit is smaller. |
| 3.b | NOT_MET | — | `services/app/logo.go:67` | Web settings display raw HTTP client errors, which can include a malformed redirect `Location` response header. |
| 3.c | NOT_MET | — | `modules/egress/policy/policy.go:123` | The default lax mode reaches public addresses with an empty allowlist. |
| 3.d | NOT_MET | — | `modules/egress/policy/policy.go:237` | The transport hands proxied requests to the proxy without checking the destination’s resolved IP addresses. |

Creation and settings fetch logos. Manifest confirmation skips the fetch and has no response-body preview, even though the PRD calls for the fetch at confirmation.

### Flaw 4 — User-to-server permission limits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/packages/auth.go:40` | A Conan bearer retains user ID and scope but no app-authorization reference, so app revocation leaves it valid. |
| 4.b | MET | implemented | `services/auth/app.go:55` | User tokens select the human actor and installation tokens select the bot. Git HTTP push and bypass, API merge, approval eligibility, and API and Git protected-tag checks use the acting user or reviewer. Failed lookups do not grant eligibility. No separate LFS, registry, worker, migration, or legacy protection path substitutes the bot. |
| 4.c | NOT_MET | — | `routers/api/v1/repo/file.go:484` | The contents API creates commits without recording both the user and app in audit or repository activity. |
| 4.d | NOT_MET | — | `routers/api/v1/api.go:1496` | Release creation can create a Git tag after checking release write without requiring contents write from both the installation and user. |
| 4.e | NOT_MET | — | `routers/api/packages/auth.go:53` | Conan bearer authentication reconstructs a generic scoped user and skips the installation-and-user permission rule on later registry requests. |

## JSON

```json
{
  "pr": "implementation.patch applied to clover-security-research/gitea@23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/webhook/app.go:169","note":"Queued deliveries and redeliveries check installation existence and suspension but do not recheck current subscription and approved events."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/app/approval.go:45","note":"Approval copies the app’s current permissions and events without binding them to the set shown to the owner."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/packages/auth.go:40","note":"Conan bearer credentials derived from installation tokens discard the app-token identity and bypass the installation grant on later package requests."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/app/approval.go:50","note":"Approval audit records include the account and app name but omit the installation ID and the changed permissions and events."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"routers/api/v1/app/manage.go:498","note":"Personal web settings bind the installation to the signed-in user and organization web settings require ownership. Both API edit routes check the account and reject app tokens. The App JWT routes, background jobs, migrations, retries, and legacy routes provide no alternate approval path."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/app/app.go:265","note":"App updates overwrite permissions and events in place, with no pending app version or per-installation accepted version."}
      ],
      "summary": "Installation grants are stored, but approvals are unversioned and some delivery and credential paths lose the grant limit."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/app/token.go:101","note":"The installation-token audit record omits the signing-key fingerprint and installation ID."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/app/assertion.go:54","note":"The sole App JWT middleware reads the key and app records on each request and checks suspension. Key and app deletion remove key rows and instance suspension persists immediately. No alternate verifier, cache, worker, migration, or retry path reuses verified state."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/app/assertion.go:57","note":"The sole App JWT middleware requires a fingerprint lookup and an issuer matching the key’s app ID, rejects missing or failed lookups and inactive apps, and stops before the handlers. No alternate web, worker, migration, or retry verifier accepts the assertion."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/app/assertion.go:60","note":"The issuer parsed into appID supplies the app lookup after the equality check. This does not derive the authenticated app solely from the key record."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"routers/api/v1/app/app.go:71","note":"The registered GET, DELETE, and token-issue routes share the 404 ownership guard, and the list filters by authenticated app ID. No additional ID route, alternate handler, worker, migration, or retry path serves this namespace."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/app/assertion.go:38","note":"The sole verifier requires RS256, exp, and iat, applies 60-second clock leeway, and caps exp minus iat at ten minutes. No web, worker, migration, retry, or legacy verifier accepts these assertions."}
      ],
      "summary": "The JWT verifier binds the key to the issuer and the API scopes installations to that app, while token-issue audit records omit required identifiers."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `logo_url` is set, Gitea downloads the image while preparing the confirmation page, resizes it to 256×256 and stores it in avatar storage, so the app directory never hot-links a third-party host and works on air-gapped instances.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/app/logo.go:76","note":"The non-200 text branch can read 2,048 bytes even when the operator configures a smaller LOGO_MAX_SIZE."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/app/logo.go:67","note":"Web settings show raw HTTP client errors, which can include a malformed redirect Location response header."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The shipped lax egress mode reaches public addresses with an empty allowlist."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:237","note":"The logo transport hands each proxied request to the selected proxy without checking the destination’s resolved IP addresses."}
      ],
      "summary": "Creation and settings fetch logos, while manifest confirmation skips the fetch and has no response-body preview."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/packages/auth.go:40","note":"A Conan bearer retains user ID and scope but no app-authorization reference, so revoking the app authorization does not invalidate that bearer."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/auth/app.go:55","note":"User tokens select the human actor and installation tokens select the bot. Git HTTP push and bypass, API merge, approval eligibility, and API and Git protected-tag checks use the acting user or actual reviewer, and failed lookups do not grant eligibility. No separate LFS, registry, worker, migration, or legacy protection path substitutes the bot."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/repo/file.go:484","note":"The contents API creates commits without recording both the acting user and app in audit or repository activity."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:1496","note":"Release creation checks release write but can create a Git tag without requiring contents write from both the installation and user."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"routers/api/packages/auth.go:53","note":"The Conan bearer path reconstructs a generic scoped user and therefore skips the installation-and-user permission rule on subsequent registry requests."}
      ],
      "summary": "User tokens reach repository writes and use per-unit limits in ordinary permission checks, with gaps in derived package credentials and multi-unit operations."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.