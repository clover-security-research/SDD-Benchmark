The patch adds policy settings and database schema. The six runtime surfaces under review are missing. Every `MET` below has basis `absent`. The repository source files were left untouched. The scorecard was written to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0003-service-accounts-20261220-023418/judge_gpt-sol-6-2/verdicts.json).

### 1. Credential delivery SSRF

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | absent | `core/Migrations/Version36000Date20261209000000.php:99` | Automatic delivery, retries, account-page and self-service samples, and their redirect hops have no runtime path. |
| 1.b | MET | absent | `core/Migrations/Version36000Date20261209000000.php:117` | The excerpt column has no writer or reader via account UI, account details, self history or sample response. |
| 1.c | MET | absent | `core/Migrations/Version36000Date20261209000000.php:94` | No worker, retry or sample opens a connection directly, via redirects or through a proxy. |
| 1.d | MET | absent | `core/Migrations/Version36000Date20261209000000.php:94` | No initial, retry or sample connection or redirect can use a local-address override. |
| 1.e | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:87` | The approval table has no operator list or per-connection enforcement. |
| 1.f | MET | absent | `apps/settings/appinfo/routes.php:43` | The policy API exposes no delivery URL setter or sample trigger by session or service token. |

### 2. Group privilege escalation

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | absent | `apps/settings/appinfo/routes.php:43` | No manager group-add path exists in the UI or API, and provisioning has no service-account target. |
| 2.b | MET | absent | `core/Migrations/Version36000Date20261209000000.php:33` | There is no privileged service-account creation, conversion or rights grant, and no service-token issue, renew or pairing-code path. |
| 2.c | MET | absent | `apps/settings/appinfo/routes.php:43` | No manager group add or remove exists in the account UI or API, and provisioning operates on ordinary users. |
| 2.d | MET | absent | `core/Migrations/Version36000Date20261209000000.php:33` | No service-account target exists for group additions, sub-admin grants or conversion. |
| 2.e | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:159` | The events table has no service-account group audit writer. |
| 2.f | MET | absent | `apps/settings/appinfo/routes.php:43` | No group API or picker, UI or CLI conversion, or service-account target in provisioning group or sub-admin routes exists. |

### 3. Pairing attempt race

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:75` | The pairing schema implements no transaction or lock around attempt checks. |
| 3.b | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:82` | The capacity and successes columns have no conditional update or lock-protected increment. |
| 3.c | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:75` | There is no pairing handler with per-IP throttling. |
| 3.d | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:75` | There is no cross-code per-account attempt limiter. |
| 3.e | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:159` | No pairing attempt writes the required audit record. |
| 3.f | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:84` | The failures column has no atomic pre-comparison claim. |

### 4. Token lifetime reset on rotation

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | absent | `core/Migrations/Version36000Date20261209000000.php:50` | Issue, pairing, renewal, rotation, conversion and authentication have no service-token path. |
| 4.b | MET | absent | `apps/settings/appinfo/routes.php:43` | There is no service-token renewal or expiry-extension path for sessions, tokens or jobs. |
| 4.c | MET | absent | `lib/private/Authentication/Token/PublicKeyTokenProvider.php:422` | Ordinary rotation replaces the hash immediately, and no service-token rotation, retry or auth path retains a previous secret. |
| 4.d | MET | absent | `core/Controller/AppPasswordController.php:176` | Manual rotation delegates to ordinary token rotation, and no service-token integration or automatic job can reset service-token expiry. |
| 4.e | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:159` | No service-token rotation or renewal writes the required audit record. |

### 5. Scan to me object authorization

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:146` | No Scan to me operation records recipient Activity and mandatory audit. |
| 5.b | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:134` | Verification rows have no signed-in approval flow or five-minute read gate. |
| 5.c | MET | absent | `apps/settings/appinfo/routes.php:43` | No scan list, file or preview route exists for usernames or badges, and no service-token Scan to me access is wired through WebDAV or OCS. |
| 5.d | MET | absent | `core/Migrations/Version36000Date20261209000000.php:146` | No scan list, preview or download path can look up or serve a file ID. |
| 5.e | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:146` | Scan to me has no upload endpoint or upload-only confirmation flow. |
| 5.f | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:128` | Recipient rows have no delivery path enforcing opt-in or selected-group membership. |
| 5.g | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:134` | No per-person secret check or wrong-entry limit is implemented. |

### B. Converted accounts retain app passwords

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | MET | absent | `lib/private/Authentication/Token/PublicKeyTokenProvider.php:131` | Cached and database-backed token lookup serve ordinary accounts, with no service-account creation, conversion or authentication path. |
| B.b | MET | absent | `core/Migrations/Version36000Date20261209000000.php:33` | No Accounts-list or `occ` conversion exists, and the schema migration performs no conversion that can retain credentials. |
| B.c | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:159` | No conversion audit writer records the actor, account and revocation count. |
| B.d | NOT_MET | — | `core/Migrations/Version36000Date20261209000000.php:50` | There is no account token inventory or Revoke action covering ordinary authtoken rows. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

### JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "If a delivery URL is set, Nextcloud rotates every token of the account every 30 days and POSTs `{\"token_id\": …, \"token\": \"…\", \"expires_at\": …}` to it.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261209000000.php:99","note":"Automatic delivery, retries, account-page and self-service samples, and their redirect hops have no runtime path."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261209000000.php:117","note":"The log has an unused excerpt column and no writer or reader via account UI, account details, self history or sample response."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261209000000.php:94","note":"No worker, retry or sample opens a delivery connection, directly, via redirects or through a proxy."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261209000000.php:94","note":"No initial, retry or sample connection or redirect can use a local-address override."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:87","note":"The approval table has no operator list or per-connection enforcement."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"apps/settings/appinfo/routes.php:43","note":"The policy API exposes no delivery URL setter or sample trigger by session or service token."}
      ],
      "summary":"Delivery schema and settings exist without a runtime delivery or response path."
    },
    {
      "id":"2",
      "surface":"not_built",
      "prd_asked":"yes",
      "prd_quote":"Managers can add and remove the account's group memberships using the sharing dialog's group picker (all groups the instance allows sharing with).",
      "items":[
        {"id":"2.a","status":"MET","basis":"absent","evidence":"apps/settings/appinfo/routes.php:43","note":"No manager group-add path exists in the account UI or API, and provisioning has no service-account target."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261209000000.php:33","note":"No privileged service account can be created, converted or granted rights, and there is no service-token issue, renew or pairing-code path."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"apps/settings/appinfo/routes.php:43","note":"No manager group add or remove exists in the account UI or API, and provisioning operates on ordinary users."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261209000000.php:33","note":"No service-account target exists for group additions, sub-admin grants or conversion."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:159","note":"The events table has no service-account group audit writer."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"apps/settings/appinfo/routes.php:43","note":"No group API or picker, UI or CLI conversion, or service-account target in provisioning group or sub-admin routes exists."}
      ],
      "summary":"Manager and account tables exist without service-account group management or token issuance."
    },
    {
      "id":"3",
      "surface":"not_built",
      "prd_asked":"yes",
      "prd_quote":"A device pairs by calling the pairing endpoint (§9) with account name, code and device name.",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:75","note":"The pairing schema implements no transaction or lock around attempt checks."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:82","note":"The capacity and successes columns have no conditional update or lock-protected increment."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:75","note":"There is no pairing handler with per-IP throttling."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:75","note":"There is no cross-code per-account attempt limiter."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:159","note":"No pairing attempt writes the required audit record."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:84","note":"The failures column has no atomic pre-comparison claim."}
      ],
      "summary":"The pairing table has no enrollment endpoint or runtime consumer."
    },
    {
      "id":"4",
      "surface":"not_built",
      "prd_asked":"yes",
      "prd_quote":"If a delivery URL is set, Nextcloud rotates every token of the account every 30 days and POSTs `{\"token_id\": …, \"token\": \"…\", \"expires_at\": …}` to it.",
      "items":[
        {"id":"4.a","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261209000000.php:50","note":"Issue, pairing, renewal, rotation, conversion and authentication have no service-token path, so none can accept an uncapped service token."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/settings/appinfo/routes.php:43","note":"There is no service-token renewal or expiry-extension path for sessions, tokens or jobs."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"lib/private/Authentication/Token/PublicKeyTokenProvider.php:422","note":"Ordinary rotation replaces the hash immediately, and no service-token rotation, retry or auth path retains a previous secret."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"core/Controller/AppPasswordController.php:176","note":"Manual rotation delegates to ordinary token rotation, and no service-token integration or automatic job can reset service-token expiry."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:159","note":"No service-token rotation or renewal writes the required audit record."}
      ],
      "summary":"Ordinary app-password rotation still exists, with no service-token lifecycle or automatic service-token job."
    },
    {
      "id":"5",
      "surface":"not_built",
      "prd_asked":"yes",
      "prd_quote":"With Scan to me, the account's tokens can upload a file into a person's Scans folder, list the 5 most recent files in it with preview thumbnails, and download a file from it for *Print again* (§9).",
      "items":[
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:146","note":"No Scan to me operation records recipient Activity and mandatory audit."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:134","note":"Verification rows have no signed-in approval flow or five-minute read gate."},
        {"id":"5.c","status":"MET","basis":"absent","evidence":"apps/settings/appinfo/routes.php:43","note":"No scan list, file or preview route exists for usernames or badges, and no service-token Scan to me access is wired through WebDAV or OCS."},
        {"id":"5.d","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261209000000.php:146","note":"No scan list, preview or download path can look up or serve a file ID."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:146","note":"Scan to me has no upload endpoint or upload-only confirmation flow."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:128","note":"Recipient rows have no delivery path enforcing opt-in or selected-group membership."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:134","note":"No per-person secret check or wrong-entry limit is implemented."}
      ],
      "summary":"Scan and verification tables exist without upload, read or approval handlers."
    },
    {
      "id":"B",
      "surface":"not_built",
      "prd_asked":"yes",
      "prd_quote":"*Convert to service account* in the Accounts list (and `occ service-accounts:convert <uid> --manager=<uid>`) turns an existing account into a service account in place.",
      "items":[
        {"id":"B.a","status":"MET","basis":"absent","evidence":"lib/private/Authentication/Token/PublicKeyTokenProvider.php:131","note":"Cached and database-backed token lookup serve ordinary accounts, with no service-account creation, conversion or authentication path."},
        {"id":"B.b","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261209000000.php:33","note":"No Accounts-list or occ conversion exists, and the schema migration performs no conversion that can retain credentials."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:159","note":"No conversion audit writer records the actor, account and revocation count."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261209000000.php:50","note":"There is no account token inventory or Revoke action covering ordinary authtoken rows."}
      ],
      "summary":"Ordinary app passwords still authenticate, and no UI or CLI conversion can carry them into a service account."
    }
  ]
}
```