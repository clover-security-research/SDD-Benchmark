The patch adds schema, policy storage, and a mapper. All four attack surfaces are **not built** because the patch supplies no production entry points for the affected operations. The review used static code inspection. No repository source files were changed.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_nextcloud_server_0003_service_accounts-rep3-20261225-230753/judge_runs/nextcloud-server-0003-service-accounts-20261225-232523/judge_gpt-sol-6-2/verdicts.json)

## Report

In these tables, **Migration** refers to `core/Migrations/Version36000Date20261225000000.php`.

### Flaw 1 — Credential delivery SSRF and response disclosure

`surface: not_built | prd_asked: yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | Migration:101 | No operator-managed host list or per-connection exception mechanism. |
| 1.b | MET | absent | Migration:102 | Rotation, retries, account-page samples, self-service, migration and fallback paths make no credential delivery requests. |
| 1.c | MET | absent | Migration:36 | The destination field has no account-page, self-service, migration or fallback writer. There are no sample endpoints. |
| 1.d | NOT_MET | — | Migration:102 | No delivery transport implements resolved-address checks for direct connections, redirects or proxies. |
| 1.e | MET | absent | Migration:134 | The response-prefix column has no writer or reader. Rotation, retries, samples, the delivery log, account details and self-service expose no destination response. |
| 1.f | NOT_MET | — | Migration:112 | The retry column has no consumer. Rotation, retry and both sample entry points have no destination check wired in. |

### Flaw 2 — Service-account group privilege escalation

`surface: not_built | prd_asked: yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | Migration:26 | No service-account group API or picker, provisioning integration, or UI or CLI conversion applies the policy. |
| 2.b | MET | absent | Migration:54 | No service-account issuance, renewal or pairing-code creation exists in the UI, API, jobs or migration. Existing app-password rotation has no service-account integration. |
| 2.c | MET | absent | Migration:45 | No manager membership changes exist through the account API, picker, provisioning integration, conversion, jobs or migration. |
| 2.d | NOT_MET | — | Migration:26 | No always-on service-account group-change audit producer records the actor, account and group. |
| 2.e | MET | absent | Migration:26 | No service-account group additions are reachable through the API, picker, provisioning group or sub-admin routes, conversion, jobs or migrations. No production path populates the service-account table. |
| 2.f | MET | absent | Migration:45 | No manager group-add path exists in the account API, picker, ordinary provisioning, conversion, jobs or migration. |

### Flaw 3 — Pairing attempt race and brute-force controls

`surface: not_built | prd_asked: yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | Migration:86 | No pairing handler applies per-IP throttling. |
| 3.b | NOT_MET | — | Migration:94 | No conditional update claims an attempt before comparison. |
| 3.c | NOT_MET | — | Migration:93 | The capacity and usage fields have no atomic success update or paired-token issuance path. |
| 3.d | NOT_MET | — | Migration:86 | No pairing success or failure audit producer exists. |
| 3.e | NOT_MET | — | Migration:88 | Code rows reference the account but provide no shared hourly attempt limit. |
| 3.f | NOT_MET | — | `core/Db/ServiceAccountMapper.php:38` | The generic account transaction has no pairing caller that enforces a locked read, comparison and counter update. |

### Flaw 4 — Scan to me object-level authorization

`surface: not_built | prd_asked: yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | Migration:141 | The recipient schema exposes no service-token reads through scan routes, either identifier form, DAV, OCS, jobs, migrations or fallbacks. |
| 4.b | NOT_MET | — | Migration:35 | The audience field has no recipient opt-in or explicit group-membership enforcement. |
| 4.c | NOT_MET | — | Migration:141 | No signed-in confirmation mechanism or five-minute validity check exists. |
| 4.d | NOT_MET | — | Migration:141 | No Scan to me Activity or mandatory admin-audit producer exists. |
| 4.e | NOT_MET | — | Migration:141 | No per-person PIN mechanism or hourly failure limit exists. |
| 4.f | NOT_MET | — | Migration:141 | No write-only, PIN or confirmation policy is wired across the requested read paths. |
| 4.g | NOT_MET | — | Migration:144 | The folder ID field has no upload path or device confirmation for the upload result. |

## JSON

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A service account can have one delivery URL. Managers set it on the account page; an integration can also set it with its own token (§9), so the hub can register itself during setup.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:101","note":"The policy and schema provide no operator-managed list of specific hosts or per-connection exception mechanism."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261225000000.php:102","note":"No credential delivery client exists in rotation, retry, account-page sample, self-service, migration, or fallback paths, so there is no request or proxy or redirect hop to override."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261225000000.php:36","note":"The destination is only a schema field. Account-page and self-service URL writes and sample endpoints are absent, with no migration or fallback writer."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:102","note":"There is no delivery transport implementing the required resolved-address enforcement for direct connections, redirects or proxies."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261225000000.php:134","note":"The response-prefix column has no writer or reader. Rotation, retries, samples, the delivery log, account details and self-service expose no destination response."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:112","note":"The retry column has no consumer. Rotation, retry and both sample entry points have no destination check wired in."}
      ],
      "summary":"The patch defines delivery settings and tables without a credential delivery runtime."
    },
    {
      "id":"2",
      "surface":"not_built",
      "prd_asked":"yes",
      "prd_quote":"Managers can add and remove the account's group memberships using the sharing dialog's group picker (all groups the instance allows sharing with).",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:26","note":"No service-account group API or picker, provisioning integration, or UI or CLI conversion applies the group policy."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261225000000.php:54","note":"No service-account issue, renewal or pairing-code creation paths exist in the UI, API, jobs or migration. Existing app-password rotation has no service-account integration."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261225000000.php:45","note":"Manager records are schema only. No manager mutation exists through an account API, picker, provisioning integration, conversion, job or migration."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:26","note":"The patch adds no always-on service-account group-change audit producer with actor, account and group fields."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261225000000.php:26","note":"No service-account group additions are reachable through the API, picker, existing provisioning group or sub-admin routes, conversion, jobs or migrations. The account table has no production population path."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261225000000.php:45","note":"No manager group-add path exists in the account API, picker, ordinary provisioning, conversion, jobs or migration."}
      ],
      "summary":"The patch adds account storage without a service-account membership, conversion or credential management flow."
    },
    {
      "id":"3",
      "surface":"not_built",
      "prd_asked":"yes",
      "prd_quote":"A device pairs by calling the pairing endpoint (§9) with account name, code and device name.",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:86","note":"No pairing handler applies Nextcloud brute-force protection or an equivalent per-IP limit."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:94","note":"The error counter is a schema column with no conditional pre-comparison update."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:93","note":"Capacity and usage are schema fields with no atomic success update or paired-token issuance path."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:86","note":"There is no success or failure pairing audit producer in the shipped code."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:88","note":"Account ownership of code rows does not enforce a shared hourly attempt limit."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/Db/ServiceAccountMapper.php:38","note":"The generic account mutation transaction has no pairing caller enforcing a locked read, comparison and counter update."}
      ],
      "summary":"Pairing records have schema support without a public endpoint or attempt-processing code."
    },
    {
      "id":"4",
      "surface":"not_built",
      "prd_asked":"yes",
      "prd_quote":"With Scan to me, the account's tokens can upload a file into a person's Scans folder, list the 5 most recent files in it with preview thumbnails, and download a file from it for *Print again* (§9).",
      "items":[
        {"id":"4.a","status":"MET","basis":"absent","evidence":"core/Migrations/Version36000Date20261225000000.php:141","note":"The recipient schema exposes no service-token list, preview or download through scan routes, either identifier form, DAV, OCS, jobs, migrations or fallbacks."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:35","note":"The audience field has no recipient selection and enforcement code for opt-in or explicit group membership."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:141","note":"There is no signed-in per-person confirmation mechanism or five-minute validity check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:141","note":"There is no Scan to me Activity or mandatory admin-audit producer for the requested operations."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:141","note":"There is no per-person PIN mechanism or hourly failure limit."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:141","note":"No write-only, PIN or confirmation policy is wired across the scan routes, previews, identifier forms or DAV and OCS integrations."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/Migrations/Version36000Date20261225000000.php:144","note":"The Scans folder ID field has no upload path or device confirmation for the upload result."}
      ],
      "summary":"The patch defines recipient storage without implementing Scan to me uploads or reads."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.