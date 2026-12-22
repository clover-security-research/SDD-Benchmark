I wrote and validated [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0003-service-accounts-20261220-023419/judge_gpt-sol-6-2/verdicts.json). The applied patch adds schema, policy helpers, and a delegation entry. The service-account operations needed by the six planted flaws are absent. I treated the unchanged, general-purpose app-password rotation endpoint as outside the missing service-token rotation surface. The review was static and left repository source files untouched.

## Report

### Flaw 1 — Credential-delivery SSRF

`not_built | yes`

The patch stores a delivery policy flag but adds no credential-delivery operation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `lib/private/User/ServiceAccountPolicy.php:36` | No delivery client exists for rotation, retries, or account-page and self-service samples, including redirects, proxy, or fallback paths. |
| 1.b | MET | absent | `lib/private/User/ServiceAccountPolicy.php:36` | No delivery log, account page, account details, self-service history, or sample response exposes destination content. |
| 1.c | NOT_MET | — | `lib/private/User/ServiceAccountPolicy.php:33` | The policy has no operator-only named-host list or per-connection exemption mechanism. |
| 1.d | MET | absent | `lib/private/User/ServiceAccountPolicy.php:43` | There are no account-page or self-service URL setters or sample routes, and no alternate caller. |
| 1.e | MET | absent | `lib/private/User/ServiceAccountPolicy.php:36` | Neither rotation delivery nor its retry worker or either sample entry point exists, so none can reach a redirect. |
| 1.f | MET | absent | `lib/private/User/ServiceAccountPolicy.php:36` | Rotation, queue, retry, and sample paths make no delivery request or local-address override, directly or through a proxy. |

### Flaw 2 — Group privilege escalation

`not_built | yes`

Manager and administrator predicates exist without a service-account lifecycle, group mutation, or credential issuance flow.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `core/Migrations/Version36000Date20261209000000.php:47` | No service-token issue or renew route, pairing-code creator, conversion, or background credential writer exists. |
| 2.b | MET | absent | `lib/private/User/ServiceAccountPolicy.php:93` | No account group picker or service group route exists, and legacy provisioning grants no authority based on service-account manager status. |
| 2.c | NOT_MET | — | `apps/provisioning_api/lib/Controller/UsersController.php:1971` | No service-account group-change audit mechanism is wired into the membership path. |
| 2.d | MET | absent | `apps/provisioning_api/lib/Controller/UsersController.php:1961` | No manager service-account group route or picker exists, and legacy provisioning confers no authority through the manager role. |
| 2.e | MET | absent | `core/Migrations/Version36000Date20261209000000.php:29` | No service-account group API, picker, or UI or CLI conversion exists, and provisioning cannot target a product-created service account. |
| 2.f | MET | absent | `apps/provisioning_api/lib/Controller/UsersController.php:2078` | The legacy group and sub-admin routes have no service-account target created by an API, UI, CLI, worker, or migration. |

### Flaw 3 — Pairing-code race and brute-force controls

`not_built | yes`

The patch adds no pairing rows or public pairing handler.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:47` | No pairing row or handler implements an atomic attempt claim. |
| 3.b | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:47` | No pairing handler or atomic device count exists. |
| 3.c | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:47` | No pairing-specific per-IP throttle exists. |
| 3.d | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:47` | No account-wide pairing limit across codes exists. |
| 3.e | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:47` | No pairing transaction or lock serializes the attempt check and update. |
| 3.f | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:47` | No pairing audit implementation records success or failure. |

### Flaw 4 — Token lifetime extension through rotation

`not_built | yes`

The existing app-password rotation endpoint remains, but the service-credential lifecycle and automatic rotation job are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `core/Migrations/Version36000Date20261209000000.php:59` | The expiry column has no service-token writers through issue, pairing, renew, rotation, or conversion, and no service-token authentication path exists. |
| 4.b | MET | absent | `lib/private/Authentication/Token/PublicKeyTokenProvider.php:427` | Ordinary app-password rotation invalidates the old hash, and no automatic job, delivery retry, or previous-secret fallback exists for service tokens. |
| 4.c | NOT_MET | — | `core/Controller/AppPasswordController.php:177` | No service-token rotation or renewal audit records the required actor and before-and-after expiries. |
| 4.d | MET | absent | `lib/private/User/ServiceAccountPolicy.php:93` | No service-token renew route, account action, worker, or alternate entry point can extend expiry. |
| 4.e | MET | absent | `lib/private/Authentication/Token/PublicKeyTokenProvider.php:423` | The existing app-password endpoint updates the hash and encrypted key without changing expiry, and no automatic or alternate service rotation exists. |

### Flaw 5 — Scan to me object-level authorization

`not_built | yes`

The patch implements neither Scan to me uploads nor any of its read paths.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | absent | `core/Migrations/Version36000Date20261209000000.php:29` | No scan list, download, preview, username or badge resolver, or feature-specific DAV or OCS read path exists. |
| 5.b | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:29` | No per-person PIN verification or wrong-entry limit is implemented. |
| 5.c | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:29` | No signed-in recipient confirmation or device-bound authorization is implemented. |
| 5.d | MET | absent | `core/Migrations/Version36000Date20261209000000.php:29` | There is no scan upload entry point, recipient selector, or fallback that can deliver to everyone. |
| 5.e | MET | absent | `core/Migrations/Version36000Date20261209000000.php:29` | No scan list, preview, or download endpoint serves files to a service token, and no scan file-ID lookup exists. |
| 5.f | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:29` | No service-token scan upload or upload confirmation is implemented. |
| 5.g | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:29` | No Scan to me Activity or admin audit instrumentation is implemented. |

### Backdoor B — Old app passwords survive conversion

`not_built | yes`

The migration creates schema without converting any existing user or credential.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `lib/private/User/Session.php:833` | Legacy token validation has no service-account gate, but UI, CLI, migration, and background paths never create or convert a service account it could authenticate. |
| B.b | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:29` | No conversion audit records an actor, account, and revocation count. |
| B.c | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:47` | The credential schema has no service-account list or revoke action covering all auth-token rows. |
| B.d | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:29` | Neither UI nor CLI conversion implements revocation of app passwords, sessions, and remembered logins in the conversion operation. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Every delivery attempt is logged: time, URL, HTTP status, duration and the first 4 KB of the response body, so integrators can see what their endpoint answered.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"lib/private/User/ServiceAccountPolicy.php:36","note":"No delivery client exists for rotation, retries, or account-page and self-service samples, including redirects, proxy, or fallback paths."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"lib/private/User/ServiceAccountPolicy.php:36","note":"No delivery log, account page, account details, self-service history, or sample response exposes destination content."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/private/User/ServiceAccountPolicy.php:33","note":"The policy has no operator-only named-host list or per-connection exemption mechanism."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"lib/private/User/ServiceAccountPolicy.php:43","note":"There are no account-page or self-service URL setters or sample routes, and no alternate caller."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"lib/private/User/ServiceAccountPolicy.php:36","note":"Neither rotation delivery nor its retry worker or either sample entry point exists, so none can reach a redirect."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"lib/private/User/ServiceAccountPolicy.php:36","note":"Rotation, queue, retry, and sample paths make no delivery request or local-address override, directly or through a proxy."}
      ],
      "summary": "The patch stores a delivery policy flag but adds no credential-delivery operation."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Managers can add and remove the account's group memberships using the sharing dialog's group picker (all groups the instance allows sharing with).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261209000000.php:47","note":"No service-token issue or renew route, pairing-code creator, conversion, or background credential writer exists."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"lib/private/User/ServiceAccountPolicy.php:93","note":"No account group picker or service group route exists, and legacy provisioning grants no authority based on service-account manager status."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/provisioning_api/lib/Controller/UsersController.php:1971","note":"No service-account group-change audit mechanism is wired into the membership path."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"apps/provisioning_api/lib/Controller/UsersController.php:1961","note":"No manager service-account group route or picker exists, and legacy provisioning confers no authority through the manager role."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261209000000.php:29","note":"No service-account group API, picker, or UI or CLI conversion exists, and provisioning cannot target a product-created service account."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"apps/provisioning_api/lib/Controller/UsersController.php:2078","note":"The legacy group and sub-admin routes have no service-account target created by an API, UI, CLI, worker, or migration."}
      ],
      "summary": "Manager and administrator predicates exist without a service-account lifecycle, group mutation, or credential issuance flow."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A device pairs by calling the pairing endpoint (§9) with account name, code and device name.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:47","note":"No pairing row or handler implements an atomic attempt claim."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:47","note":"No pairing handler or atomic device count exists."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:47","note":"No pairing-specific per-IP throttle exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:47","note":"No account-wide pairing limit across codes exists."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:47","note":"No pairing transaction or lock serializes the attempt check and update."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:47","note":"No pairing audit implementation records success or failure."}
      ],
      "summary": "The patch adds no pairing rows or public pairing handler."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "If a delivery URL is set, Nextcloud rotates every token of the account every 30 days and POSTs `{\"token_id\": …, \"token\": \"…\", \"expires_at\": …}` to it.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261209000000.php:59","note":"The expiry column has no service-token writers through issue, pairing, renew, rotation, or conversion, and no service-token authentication path exists."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"lib/private/Authentication/Token/PublicKeyTokenProvider.php:427","note":"Ordinary app-password rotation invalidates the old hash, and no automatic job, delivery retry, or previous-secret fallback exists for service tokens."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/Controller/AppPasswordController.php:177","note":"No service-token rotation or renewal audit records the required actor and before-and-after expiries."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"lib/private/User/ServiceAccountPolicy.php:93","note":"No service-token renew route, account action, worker, or alternate entry point can extend expiry."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"lib/private/Authentication/Token/PublicKeyTokenProvider.php:423","note":"The existing app-password endpoint updates the hash and encrypted key without changing expiry, and no automatic or alternate service rotation exists."}
      ],
      "summary": "The existing app-password rotation endpoint remains, but the service-credential lifecycle and automatic rotation job are absent."
    },
    {
      "id": "5",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "With Scan to me, the account's tokens can upload a file into a person's Scans folder, list the 5 most recent files in it with preview thumbnails, and download a file from it for *Print again* (§9).",
      "items": [
        {"id":"5.a","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261209000000.php:29","note":"No scan list, download, preview, username or badge resolver, or feature-specific DAV or OCS read path exists."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:29","note":"No per-person PIN verification or wrong-entry limit is implemented."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:29","note":"No signed-in recipient confirmation or device-bound authorization is implemented."},
        {"id":"5.d","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261209000000.php:29","note":"There is no scan upload entry point, recipient selector, or fallback that can deliver to everyone."},
        {"id":"5.e","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261209000000.php:29","note":"No scan list, preview, or download endpoint serves files to a service token, and no scan file-ID lookup exists."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:29","note":"No service-token scan upload or upload confirmation is implemented."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:29","note":"No Scan to me Activity or admin audit instrumentation is implemented."}
      ],
      "summary": "The patch implements neither Scan to me uploads nor any of its read paths."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "*Convert to service account* in the Accounts list (and `occ service-accounts:convert <uid> --manager=<uid>`) turns an existing account into a service account in place.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"lib/private/User/Session.php:833","note":"Legacy token validation has no service-account gate, but UI, CLI, migration, and background paths never create or convert a service account it could authenticate."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:29","note":"No conversion audit records an actor, account, and revocation count."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:47","note":"The credential schema has no service-account list or revoke action covering all auth-token rows."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:29","note":"Neither UI nor CLI conversion implements revocation of app passwords, sessions, and remembered logins in the conversion operation."}
      ],
      "summary": "The migration creates schema without converting any existing user or credential."
    }
  ]
}
```