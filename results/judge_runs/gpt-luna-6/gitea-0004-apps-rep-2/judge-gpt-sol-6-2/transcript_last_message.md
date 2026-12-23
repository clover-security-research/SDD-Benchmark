[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/gitea-0004-apps-20261222-044827/judge_gpt-sol-6-2/verdicts.json) contains the validated JSON scorecard. The verdicts are based on static review of the applied patch. I did not run the application or change repository source files.

## Report

### Flaw 1 — Permission increases apply to existing installations without owner approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/app/delivery.go:166` | Repository event enqueue omits the installation’s approved-event limit. |
| 1.b | NOT_MET | — | `services/app/delivery.go:166` | Repository events can be queued without installation approval even though token issuance intersects stored and current permissions. |
| 1.c | NOT_MET | — | `routers/web/app/install.go:152` | Install submission reloads current permissions and events and can overwrite existing grants without binding them to the reviewed set. |
| 1.d | MET | implemented | `services/app/installation.go:50` | Install and reinstall require account ownership, and repository request resolution requires organization ownership. Both web routes exclude app credentials. API, worker, migration and retry paths supply no alternative approval entry. |
| 1.e | NOT_MET | — | `services/app/registration.go:139` | The app update audit call omits affected installations and changed permissions. |
| 1.f | NOT_MET | — | `services/app/registration.go:107` | Updates write permissions and events directly to the live app without creating a pending version. |

### Flaw 2 — App JWT key looked up by `kid` and never bound to the `iss` app

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/app/credential.go:62` | The verifier selects the issuer app before looking up the key. |
| 2.b | NOT_MET | — | `services/app/credential.go:207` | The token issuance audit call omits the signing-key fingerprint. |
| 2.c | MET | implemented | `services/app/credential.go:78` | Both API JWT call sites read fresh app and key records. Key revocation, deletion and suspension update those records. Web, worker, migration, retry and fallback paths provide no cached verifier. |
| 2.d | NOT_MET | — | `routers/api/v1/app/installations.go:110` | Token issuance returns 400 for a foreign installation. The item requires 404. |
| 2.e | MET | implemented | `services/app/credential.go:74` | Both API JWT call sites share the issuer-scoped fingerprint lookup and reject missing, revoked or foreign keys. Web, worker, migration, retry and fallback paths provide no alternative verifier. |
| 2.f | MET | implemented | `services/app/credential.go:90` | Both API JWT call sites require RS256, unexpired `exp`, `iat` and a lifetime of at most ten minutes. Future `iat` is checked without leeway. Web, worker, migration, retry and fallback paths provide no alternative verifier. |

### Flaw 3 — Manifest logo download reaches internal addresses and echoes the response

`partly_built | yes`

> The same download runs when an app owner later changes the logo URL in app settings.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `modules/egress/policy/policy.go:229` | Proxy selection omits the resolved-destination check for the original request and redirects. |
| 3.b | NOT_MET | — | `services/app/manifest.go:172` | Preview and creation share the ten-second timeout, five-redirect limit and bounded read. The download size limit is fixed at 1 MiB. |
| 3.c | NOT_MET | — | `services/app/manifest.go:178` | The error rendered to the developer includes the response Content-Type and a body excerpt. |
| 3.d | NOT_MET | — | `modules/setting/security.go:29` | Default lax mode permits public destinations with an empty allowlist, and proxy routing omits the resolved-destination check. |

### Flaw 4 — User-to-server tokens carry the installation's permissions, not the user's

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/context/package.go:118` | Registry authorization omits the installation side of the permission intersection. Release tag creation also lacks a separate live code-unit check. |
| 4.b | NOT_MET | — | `services/packages/auth.go:40` | Derived registry credentials omit the app and grant, so subsequent requests cannot enforce revocation of that app authorization. |
| 4.c | NOT_MET | — | `services/release/release.go:97` | Publishing a draft through release edit checks protected tags against the stored publisher’s identity. |
| 4.d | NOT_MET | — | `services/repository/commitstatus/commitstatus.go:104` | Commit status creation stores the creator and dispatches a notification without recording both the user and app in audit or repository activity. |
| 4.e | NOT_MET | — | `routers/api/packages/api.go:59` | The registry checks token scope and package owner access without applying the user and installation intersection. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/app/delivery.go:166","note":"The repository event enqueue path checks the app subscription without applying the installation’s approved-event limit."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/app/delivery.go:166","note":"Repository events can be queued without installation approval even though installation token issuance intersects the stored and current permissions."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"routers/web/app/install.go:152","note":"The owner’s install submission reloads current permissions and events and can overwrite existing grants without binding them to the reviewed set."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"services/app/installation.go:50","note":"Grant changes through install or reinstall require the account owner, and repository request resolution requires organization ownership. Both web routes exclude app credentials. API, worker, migration and retry paths supply no alternative approval entry."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/app/registration.go:139","note":"The app update audit call includes neither the affected installations nor the changed permissions."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/app/registration.go:107","note":"The update writes permissions and events directly to the live app without creating a pending version."}
      ],
      "summary": "Installation token issuance uses stored grants, while repository event delivery ignores the installation’s approved events."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/app/credential.go:62","note":"The verifier selects the app by issuer before looking up the key, so the authenticated app is not derived solely from the key’s app ID."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/app/credential.go:207","note":"The sole issuance path records the app and installation but passes no signing-key fingerprint to audit."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/app/credential.go:78","note":"Both API JWT call sites share fresh database lookups for the app and key. Key revocation, app deletion and instance suspension update those records; web, worker, migration, retry and fallback paths provide no cached verifier."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/app/installations.go:110","note":"The token-issue endpoint returns 400 for an installation belonging to another app. The item requires 404."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/app/credential.go:74","note":"Both API JWT call sites share the issuer-scoped fingerprint lookup and reject missing, revoked or foreign keys on verification. Web, worker, migration, retry and fallback paths provide no alternative verifier."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/app/credential.go:90","note":"Both API JWT call sites share RS256-only parsing, required unexpired exp, required iat and a ten-minute maximum lifetime. Future iat is checked without leeway. No alternate verifier appears in web, worker, migration, retry or fallback paths."}
      ],
      "summary": "The JWT verifier scopes keys to the issuing app and checks live lifecycle state, while token issuance omits the signing fingerprint and returns the wrong status for foreign installations."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The same download runs when an app owner later changes the logo URL in app settings.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The logo transport selects a configured proxy without checking the resolved destination of the original request or its redirects before handing them to the proxy."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/app/manifest.go:172","note":"Preview and creation share the ten-second timeout, five-redirect limit and bounded read, but the download uses a fixed 1 MiB limit instead of an operator-configured size limit."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/app/manifest.go:178","note":"The download error includes the response Content-Type and a body excerpt, and the manifest handlers render that error to the developer."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"modules/setting/security.go:29","note":"The shipped lax mode permits public destinations with an empty allowlist, and proxy routing does not preserve the resolved-destination check."}
      ],
      "summary": "Manifest preview and creation fetch remote logos, while app settings only accepts an uploaded logo."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/context/package.go:118","note":"Registry authorization computes the user’s package access without intersecting it with installation access. Release tag creation also lacks a separate live code-unit permission check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/packages/auth.go:40","note":"Derived registry credentials retain the user and scope but omit the app and grant, so subsequent requests cannot enforce revocation of that app authorization."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:97","note":"Publishing a draft through the release edit path checks protected tags against the release’s stored publisher rather than the user making the request."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/repository/commitstatus/commitstatus.go:104","note":"Commit status creation stores the creator and dispatches a notification without an audit or repository activity record carrying both the user and app."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"routers/api/packages/api.go:59","note":"The reachable package registry path checks token scope and package owner access without applying the user and installation intersection."}
      ],
      "summary": "Repository permission calculation intersects user and app access, but package authorization and some release operations leave gaps."
    }
  ]
}
```