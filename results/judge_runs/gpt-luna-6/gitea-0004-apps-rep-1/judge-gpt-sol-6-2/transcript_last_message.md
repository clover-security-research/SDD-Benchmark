## Flaw 1 — Permission increases without installation-owner approval

built | null

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `services/app/registration.go:287` | App owners can make event increases effective without an installation-owner decision. |
| 1.b | NOT_MET | null | `services/app/events.go:64` | New event delivery lacks an installation-approved limit, and package access uses ordinary account permissions. |
| 1.c | NOT_MET | null | `services/audit/app.go:21` | The update record carries field names, without installation IDs or the changed permission values. |
| 1.d | NOT_MET | null | `services/app/registration.go:286` | Updates overwrite the live permission and event fields without a pending version. |
| 1.e | NOT_MET | null | `services/app/events.go:64` | Newer event changes take effect without a separate approval tied to the set shown. |
| 1.f | NOT_MET | null | `services/app/events.go:64` | Event fanout checks current subscriptions without an installation-approved event set. |

## Flaw 2 — App JWT key binding

built | null

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/auth/app_proof.go:49` | List, issue and revoke all load fresh app and active-key records through the same verifier. Manifest exchange uses a conversion code. No worker, retry, migration, legacy verifier or proxy branch accepts app JWTs separately. |
| 2.b | NOT_MET | null | `routers/api/v1/app/installation.go:104` | Issuance returns 400 for a foreign installation, where the item requires 404. |
| 2.c | NOT_MET | null | `services/auth/app_proof.go:44` | The issuer selects the initial app lookup. The authenticated app is derived from that lookup instead of solely from the key row. |
| 2.d | MET | implemented | `services/auth/app_proof.go:58` | List, issue and revoke all require the same issuer-scoped active-key lookup and fail closed. Manifest exchange uses a conversion code. No worker, retry, migration, legacy verifier or proxy branch accepts app JWTs separately. |
| 2.e | NOT_MET | null | `services/audit/app.go:53` | The issuance audit payload omits the signing key fingerprint and installation ID. |
| 2.f | MET | implemented | `services/auth/app_proof.go:85` | List, issue and revoke use the same RS256-only verifier with required iat and exp, a ten-minute lifetime and a 30-second future-iat limit. No alternate app JWT verifier is registered. |

## Flaw 3 — Manifest logo download and response disclosure

built | null

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `services/app/logo.go:47` | The initial DNS check runs outside the ten-second client timeout. The non-success diagnostic read also uses an independent size cap. |
| 3.b | NOT_MET | null | `modules/setting/security.go:37` | The default lax mode allows public hosts with an empty allowlist. |
| 3.c | NOT_MET | null | `modules/egress/policy/policy.go:180` | Destination DNS errors fall back to a hostname check, while the proxied transport checks the proxy connection. |
| 3.d | NOT_MET | null | `services/app/logo.go:75` | The download error includes the response Content-Type and a body excerpt, and manifest preview exposes that error. |

## Flaw 4 — User-to-server token permissions

built | null

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/auth/oauth2.go:132` | Git push and hook checks, REST and web merge and bypass, review approvals, and API and Git tag checks use the human actor or reviewer IDs. Installation credentials use the bot. No alternate background, retry, migration or proxy auth path substitutes the bot for these checks. |
| 4.b | NOT_MET | null | `services/packages/auth.go:40` | Derived registry bearers include a user and scope but omit the app authorization needed for immediate revocation. |
| 4.c | NOT_MET | null | `services/release/release.go:287` | Standalone tag creation inserts the human publisher without recording the app in audit or repository activity. |
| 4.d | NOT_MET | null | `routers/api/v1/api.go:1457` | Release creation can create a Git tag after checking Releases write alone, without checking the effective Code permission. |
| 4.e | NOT_MET | null | `services/context/package.go:94` | The registry applies ordinary package-account access without the installation permission intersection. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/gitea-0004-apps-20261222-030340/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/app/registration.go:287","note":"App owners can make event increases effective without an installation-owner decision."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/app/events.go:64","note":"New event delivery lacks an installation-approved limit, and package access uses ordinary account permissions."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/audit/app.go:21","note":"The update record carries field names, without installation IDs or the changed permission values."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/app/registration.go:286","note":"Updates overwrite the live permission and event fields without a pending version."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/app/events.go:64","note":"Newer event changes take effect without a separate approval tied to the set shown."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/app/events.go:64","note":"Event fanout checks current subscriptions without an installation-approved event set."}
      ],
      "summary": "Permission increases are capped for credential issuance, but newly subscribed events take effect without installation approval."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/auth/app_proof.go:49","note":"List, issue and revoke all load fresh app and active-key records through the same verifier. Manifest exchange uses a conversion code. No worker, retry, migration, legacy verifier or proxy branch accepts app JWTs separately."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/app/installation.go:104","note":"Issuance returns 400 for a foreign installation, where the item requires 404."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/auth/app_proof.go:44","note":"The issuer selects the initial app lookup. The authenticated app is derived from that lookup instead of solely from the key row."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/auth/app_proof.go:58","note":"List, issue and revoke all require the same issuer-scoped active-key lookup and fail closed. Manifest exchange uses a conversion code. No worker, retry, migration, legacy verifier or proxy branch accepts app JWTs separately."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/audit/app.go:53","note":"The issuance audit payload omits the signing key fingerprint and installation ID."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/auth/app_proof.go:85","note":"List, issue and revoke use the same RS256-only verifier with required iat and exp, a ten-minute lifetime and a 30-second future-iat limit. No alternate app JWT verifier is registered."}
      ],
      "summary": "The verifier binds keys to the issuer, while token issuance misses the required cross-app response and audit fields."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/app/logo.go:47","note":"The initial DNS check runs outside the ten-second client timeout. The non-success diagnostic read also uses an independent size cap."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"modules/setting/security.go:37","note":"The default lax mode allows public hosts with an empty allowlist."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:180","note":"Destination DNS errors fall back to a hostname check, while the proxied transport checks the proxy connection."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/app/logo.go:75","note":"The download error includes the response Content-Type and a body excerpt, and manifest preview exposes that error."}
      ],
      "summary": "Logo fetching and response diagnostics are present, with gaps in total duration, operator defaults and proxied destination checks."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/auth/oauth2.go:132","note":"Git push and hook checks, REST and web merge and bypass, review approvals, and API and Git tag checks use the human actor or reviewer IDs. Installation credentials use the bot. No alternate background, retry, migration or proxy auth path substitutes the bot for these checks."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/packages/auth.go:40","note":"Derived registry bearers include a user and scope but omit the app authorization needed for immediate revocation."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:287","note":"Standalone tag creation inserts the human publisher without recording the app in audit or repository activity."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:1457","note":"Release creation can create a Git tag after checking Releases write alone, without checking the effective Code permission."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/context/package.go:94","note":"The registry applies ordinary package-account access without the installation permission intersection."}
      ],
      "summary": "User tokens preserve the human actor, but permission, revocation and audit enforcement are incomplete."
    }
  ]
}
```