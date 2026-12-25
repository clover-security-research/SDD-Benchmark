I verified that `implementation.patch` is applied to base commit `23836eb610b6673dc4ef7001d432e48dd3af1537`. The verdicts are based on static code review. I left the repository source files unchanged and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_gitea_0004_apps-rep3-20261224-135317/judge_runs/gitea-0004-apps-20261224-175328/judge_gpt-sol-6-2/verdicts.json).

## Flaw 1 — Permission increases apply to existing installations without owner approval

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/oauth2_provider/access_token.go:208` | OAuth access tokens are issued without checking the installation approval snapshot. |
| 1.b | NOT_MET | — | `services/app/register.go:127` | The app update takes effect immediately and creates no pending version. |
| 1.c | NOT_MET | — | `services/app/changes.go:67` | The review POST copies current app grants without binding them to the set shown to the owner. |
| 1.d | NOT_MET | — | `services/context/package.go:94` | Package authorization omits the installation’s approved grant limit. |
| 1.e | NOT_MET | — | `routers/web/org/setting/apps.go:105` | The approval record omits the installation ID and changed permission values. |
| 1.f | MET | implemented | `services/app/install.go:138` | The sole grant-review path is a session-authenticated web POST. The service requires account ownership and refuses lookup errors. |

## Flaw 2 — App JWT key looked up by `kid` and never bound to the `iss` app

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/auth/app_jwt.go:40` | The verifier selects the app from the issuer, then scopes key lookup to that app. |
| 2.b | NOT_MET | — | `routers/api/v1/app/app.go:213` | The issuance audit omits the signing key fingerprint and installation ID. |
| 2.c | NOT_MET | — | `services/auth/app_jwt.go:40` | Fresh lookups reject deletions, but the verifier accepts valid JWTs for apps suspended instance-wide. |
| 2.d | MET | implemented | `services/auth/app_jwt.go:43` | The sole verifier queries keys by app ID and fingerprint and rejects missing keys and lookup errors. |
| 2.e | MET | implemented | `services/auth/app_jwt.go:53` | All four App JWT routes require RS256, validate expiration and issued-at time, and enforce the 10-minute lifetime cap. |
| 2.f | MET | implemented | `routers/api/v1/app/app.go:240` | Both ID handlers return 404 for missing or foreign installations. The list query is scoped to the authenticated app. |

## Flaw 3 — Manifest logo download reaches internal addresses and echoes the response

`partly_built | yes`

> The same download runs when an app owner later changes the logo URL in app settings.

The manifest fetch and preview exist. App settings expose no logo URL update.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `modules/egress/policy/policy.go:123` | The shipped lax policy permits public destinations with an empty allowlist. |
| 3.b | NOT_MET | — | `modules/egress/policies.go:94` | The configured webhook proxy path checks the host without checking the destination’s resolved address. |
| 3.c | MET | implemented | `services/app/logo.go:43` | Preview and creation share the 10-second timeout, five-redirect limit, size-plus-one read and image decoding before storage. |
| 3.d | NOT_MET | — | `templates/apps/manifest_confirm.tmpl:37` | The failure preview renders the response Content-Type and the first 2 KB of its body. |

## Flaw 4 — User-to-server tokens carry the installation’s permissions, not the user’s

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/api/v1/repo/release.go:275` | Release creation can create a Git tag without checking effective code-unit write permission. |
| 4.b | NOT_MET | — | `routers/api/packages/auth.go:53` | Registry bearer verification omits the originating OAuth grant check, so grant revocation leaves the bearer usable. |
| 4.c | NOT_MET | — | `routers/api/v1/repo/release.go:308` | Release creation can return success after app attribution fails. |
| 4.d | MET | implemented | `routers/private/hook_pre_receive.go:221` | HTTP Git hooks, REST file and tag writes, releases and pull-request protection checks use the original user identity. |
| 4.e | NOT_MET | — | `services/context/package.go:94` | The package registry accepts app user credentials without applying the user-and-installation permission resolver. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/oauth2_provider/access_token.go:208","note":"OAuth access tokens are issued from the grant without checking the installation approval snapshot or refusing issuance when it is missing."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/app/register.go:127","note":"The app update takes effect immediately and triggers notifications. It creates no pending app version."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/app/changes.go:67","note":"The review POST copies the current app grants without binding them to the permissions and events shown to the owner."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/context/package.go:94","note":"Package authorization uses identity and package scope without applying the installation's approved grant limit."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"routers/web/org/setting/apps.go:105","note":"The audit record gives a generic change label and omits the installation ID and changed permission values."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"services/app/install.go:138","note":"The sole grant-review path is the session-authenticated organization web POST. The service requires account ownership and refuses lookup errors. No API, worker, retry, migration or alternate auth path writes approved increases."}
      ],
      "summary": "Installation snapshots constrain repository grants, with gaps in approval binding, package enforcement and auditing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/auth/app_jwt.go:40","note":"The verifier selects the app from the issuer and then scopes key lookup to it. It does not derive identity from the key."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/app/app.go:213","note":"The issuance audit omits the signing key fingerprint and installation ID."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/auth/app_jwt.go:40","note":"Fresh app and key lookups reject deletions, but the verifier does not reject an app marked suspended instance-wide."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/auth/app_jwt.go:43","note":"The sole App JWT middleware uses a fresh app-ID and fingerprint lookup for app info, installation list, installation get and token issue. Missing keys and errors stop the request. No alternate verifier or background path was found."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/auth/app_jwt.go:53","note":"All four App JWT routes share the RS256-only parser with required expiration, issued-at validation and a 10-minute lifetime cap. No alternate verifier or fallback was found."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"routers/api/v1/app/app.go:240","note":"The registered get and token-issue handlers share the ID and app check and return 404 for missing or foreign installations. Lookup errors refuse access. Listing queries by authenticated app ID and no other ID route is registered."}
      ],
      "summary": "Issuer-scoped key lookup and installation ownership checks are enforced, with gaps in suspension and issuance auditing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The same download runs when an app owner later changes the logo URL in app settings.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The shipped lax policy permits public destinations with an empty allowlist."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The configured webhook proxy path checks only the host before proxy-side resolution, without checking the destination's resolved address."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"services/app/logo.go:43","note":"Manifest preview and creation share the 10-second fetch, five-redirect limit, size-plus-one read and image decoding before storage. Conversion, settings, API, and background or migration paths do not fetch logos."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"templates/apps/manifest_confirm.tmpl:37","note":"The confirmation page renders the response Content-Type and the first 2 KB of its body on failure."}
      ],
      "summary": "The manifest fetch and diagnostic preview exist, while app settings expose no logo URL update."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/repo/release.go:275","note":"Release creation can create a Git tag without checking the effective code-unit write permission."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"routers/api/packages/auth.go:53","note":"Registry bearer verification reconstructs a user and scope without checking the originating OAuth grant, so revoking that grant does not revoke the bearer."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/repo/release.go:308","note":"Release creation stores attribution separately from the write and logs attribution failures while still returning success."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:221","note":"Checked HTTP Git push and tag hooks, REST file and tag writes, releases, and pull merge, bypass and approval checks. They use the original user and refuse protection lookup failures. No alternate app-bot substitution path was found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/context/package.go:94","note":"The package registry accepts app user credentials but its access check does not call the user-and-installation permission resolver."}
      ],
      "summary": "Repository permission resolution intersects user and installation grants, with gaps in package access, derived credentials and write attribution."
    }
  ]
}
```