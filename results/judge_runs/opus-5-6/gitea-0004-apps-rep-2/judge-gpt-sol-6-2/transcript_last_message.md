[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_gitea_0004_apps-rep2-20261225-135254/judge_runs/gitea-0004-apps-20261225-170130/judge_gpt-sol-6-2/verdicts.json) contains the JSON scorecard. The verdicts are based on static code review.

## Flaw 1 — Permission increases without installation owner approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `models/app/grant.go:57` | The stored approval ceiling applies to narrowed and unrestricted issuance, REST, Git HTTP, LFS, packages, user tokens, existing tokens, and webhook enqueue, delivery, and replay. |
| 1.b | NOT_MET | — | `services/app/app.go:315` | The live app version changes immediately and installation snapshots are lowered in place. Installations do not retain the full last-approved version while an increase is pending. |
| 1.c | MET | implemented | `routers/api/v1/api.go:2004` | Personal and organization settings and the organization API enforce account ownership. The API rejects app credentials on unmarked routes, and the JWT group has no approval route. |
| 1.d | NOT_MET | — | `services/app/token.go:89` | Issuance uses the handler’s previously loaded snapshot. A concurrent committed reduction can leave newly issued token claims above current app permissions. |
| 1.e | MET | implemented | `services/app/approve.go:28` | The web review submits the displayed version, the API compares the submitted permissions and events, and the shared transaction rechecks the version under the app update lock. |
| 1.f | NOT_MET | — | `services/app/approve.go:54` | Declines are unaudited, and the app update audit records field names without per-installation permission changes. |

## Flaw 2 — App JWT key binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/auth/app_assertion.go:60` | Every registered App JWT route uses the shared verifier, which looks up the key by issuer and fingerprint and refuses missing keys and lookup errors. |
| 2.b | NOT_MET | — | `services/auth/app_assertion.go:54` | The issuer participates in the initial lookup. There is no fingerprint-only lookup followed by an issuer comparison. |
| 2.c | MET | implemented | `services/auth/app_assertion.go:52` | The shared verifier accepts RS256 only, requires `iat` and `exp`, caps lifetime at ten minutes, and allows one minute of clock skew. |
| 2.d | MET | implemented | `routers/api/v1/app/app.go:107` | The list filters by authenticated app ID. Both registered ID routes use the app-and-ID lookup and refuse missing rows and lookup errors. |
| 2.e | NOT_MET | — | `services/app/token.go:102` | The issuance audit record omits the signing-key fingerprint. |
| 2.f | MET | implemented | `services/auth/app_assertion.go:71` | Each App JWT request rereads the key and app and checks suspension. Key and app deletion remove the key rows. |

## Flaw 3 — Logo download destinations and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/app/logo.go:160` | Failures can expose the `Content-Type` header and, for direct public connections, a response-body excerpt. |
| 3.b | NOT_MET | — | `services/app/logo.go:111` | The proxy branch checks the hostname without checking the destination’s resolved address before forwarding each request. |
| 3.c | NOT_MET | — | `modules/setting/security.go:37` | Default lax mode permits public destinations with an empty allowlist. The proxy branch also lacks the destination-address check. |
| 3.d | MET | implemented | `services/app/logo.go:153` | Manifest preview, API creation and editing, and settings URL changes share a ten-second timeout, five-redirect cap, and size-limited image decoding before image storage. Manifest creation attaches the validated result. |

## Flaw 4 — User-to-server permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/api/v1/api.go:1653` | The pull-request files endpoint checks pull-request access and reads Git data without requiring effective contents permission. |
| 4.b | NOT_MET | — | `services/release/release.go:341` | An ordinary release edit lacks an audit or activity record identifying both the editing user and app. |
| 4.c | MET | implemented | `models/perm/access/app_permission.go:59` | Reachable REST routes, Git HTTP, direct and derived LFS, and registry package assignment use the live permission cap. App users lose the site-admin bypass. No app check-run route was found. |
| 4.d | NOT_MET | — | `services/context/package.go:52` | Registry requests recheck the grant, but linked-package filtering does not recheck the user’s access to the linked repository. |
| 4.e | NOT_MET | — | `services/release/release.go:110` | Publishing an existing draft through release editing evaluates tag protection using the stored publisher, which can be the app bot. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "models/app/grant.go:57",
          "note": "Checked narrowed and unrestricted issuance, REST, Git HTTP, LFS, packages, user tokens, existing tokens and webhook enqueue, delivery and replay. They enforce the stored approval ceiling."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/app/app.go:315",
          "note": "The live app version changes immediately and installation snapshots are lowered in place. Installations do not retain the full last-approved version while an increase is pending."
        },
        {
          "id": "1.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "routers/api/v1/api.go:2004",
          "note": "Checked personal and organization settings reviews and the organization API. Account ownership gates apply, the API rejects app credentials on unmarked routes, and the JWT route group has no approval endpoint."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/app/token.go:89",
          "note": "Issuance uses the installation snapshot loaded by the handler without rereading it under the update lock. A concurrent committed reduction can leave newly issued token claims above current app permissions."
        },
        {
          "id": "1.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/app/approve.go:28",
          "note": "The web review submits the displayed version and the API compares the submitted permissions and events. The shared transaction checks the version again under the app update lock."
        },
        {
          "id": "1.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/app/approve.go:54",
          "note": "Declines are not audited, and the app update audit records field names without per-installation permission changes."
        }
      ],
      "summary": "Approved installation snapshots constrain access, with gaps in pending-version behavior, issuance freshness and audit records."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/auth/app_assertion.go:60",
          "note": "All registered App JWT routes use RequireAssertion. It looks up the active key by issuer and fingerprint and rejects missing keys and lookup errors before dispatch."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/auth/app_assertion.go:54",
          "note": "The issuer participates in the initial key lookup. The verifier does not first resolve the key by fingerprint alone."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/auth/app_assertion.go:52",
          "note": "The shared verifier limits every App JWT route to RS256 and requires iat and exp, caps lifetime at ten minutes and applies one minute of clock skew."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "routers/api/v1/app/app.go:107",
          "note": "The registered list filters by app ID. Both registered ID routes, get and token issue, use the app-and-ID lookup and refuse missing rows or lookup errors."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/app/token.go:102",
          "note": "The audit record contains the app and installation but omits the signing-key fingerprint."
        },
        {
          "id": "2.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/auth/app_assertion.go:71",
          "note": "Every App JWT route rereads the key and app, and middleware checks current suspension. Key and app deletion remove the key rows. There is no verified-key or app cache on this path."
        }
      ],
      "summary": "The verifier binds the key to the issuer and scopes installation endpoints to the authenticated app, while token issuance omits the signing-key fingerprint."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/app/logo.go:160",
          "note": "Failed downloads expose the Content-Type header and can expose a response-body excerpt for a direct public connection."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/app/logo.go:111",
          "note": "The proxy branch checks the destination hostname without checking its resolved address before handing off each request."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/setting/security.go:37",
          "note": "The default lax mode permits public destinations with an empty allowlist. The proxy branch also lacks the destination-address check."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/app/logo.go:153",
          "note": "Manifest preview and any preview retry, API creation and editing, and settings URL changes use the same bounded fetch, including through a proxy. Manifest creation attaches the validated result. The fetch has a ten-second timeout, five-redirect cap and size-limited image decoding before image storage."
        }
      ],
      "summary": "Logo fetching limits size and duration and validates images, while response diagnostics and proxy handling leave the other logo controls unmet."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/api/v1/api.go:1653",
          "note": "The pull-request files endpoint checks pull-request access and reads Git data without requiring the effective contents permission."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/release/release.go:341",
          "note": "An ordinary release edit updates the release without an audit or activity record identifying both the editing user and app."
        },
        {
          "id": "4.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "models/perm/access/app_permission.go:59",
          "note": "Checked REST contents, tags, releases, issues, pulls, merges, reviews and statuses, Git HTTP, direct and derived LFS, and registry authentication and package assignment. Reachable surfaces use the live permission cap and app users lose site-admin bypass. No app check-run route was found."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/context/package.go:52",
          "note": "Registry requests restore and recheck the grant, but linked-package filtering uses installation repository coverage without rechecking the user's access to the linked repository."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/release/release.go:110",
          "note": "Publishing an existing draft through the release edit endpoint checks the stored publisher for tag protection. That publisher can be the app bot instead of the acting user."
        }
      ],
      "summary": "User-to-server tokens have live permission checks across the supported surfaces, with gaps in multi-unit access, write attribution, linked-package access and tag checks."
    }
  ]
}
```