## Flaw 1 — Trust rules match any registered issuer's repository name

`built | null`

The exchange and rule matcher are present, and rules enforce an explicit provider allowlist.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `oidc/JwtVerifier.java:128` | Exact issuer equality selects the provider. Exchange, repeats and pasted-token testing use its keys and refuse verification failures. |
| 1.b | NOT_MET | — | `rules/RuleMatcher.java:76` | The selected providers share one repository pattern and optional pin. |
| 1.c | MET | implemented | `rules/RuleMatcher.java:70` | Exchange, repeats, both tester paths, direct HTTP rule saves and JCasC use the same provider predicate. There is no separate CLI rule writer, and import creates no rules. |
| 1.d | MET | implemented | `rules/RuleMatcher.java:70` | Explicit provider IDs gate matching. The pasted-token tester reports verification failures and never issues tokens. |
| 1.e | NOT_MET | — | `exchange/ExchangeService.java:201` | Account rate limits can return before the history write. Build causes record the provider display name in place of the issuer URL. |

## Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

Additional-folder grants and scoped authorization are present, with target-folder checks on new or widened web grants.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `ui/ServiceAccountsFolderAction.java:356` | The scope editor skips the saving user's target-folder permission check for retained and narrowed grants. |
| 2.b | NOT_MET | — | `ui/ServiceAccountsFolderAction.java:357` | A narrowed grant retains its approval and takes effect without reapproval. |
| 2.c | NOT_MET | — | `ui/ServiceAccountPage.java:311` | Reapproval can change exclusions, but the audit entry omits the before and after grants. JCasC updates also omit the prior grants. |
| 2.d | MET | implemented | `ui/ServiceAccountsFolderAction.java:372` | Web and direct HTTP create and edit, Add folder, import and re-enable reach the target-folder check. There is no separate CLI writer or account-copy route. Reload skips duplicate account UIDs. |
| 2.e | MET | implemented | `PermissionCatalog.java:133` | The server validates scope and Limit to against the catalogue. Overall/Read is the sole Overall permission the service-account ACL grants. |

## Flaw 3 — Exchange history shows replayable ID tokens to every folder reader

`partly_built | yes`

Reader-visible exchange history and repeat exchange are present. The raw-token field required by FR-23 is absent.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `exchange/ExchangeHistoryEntry.java:36` | The required design calls for raw-token persistence with owner-only access. History stores decoded claims. |
| 3.b | NOT_MET | — | `exchange/TokenReuseTable.java:72` | The reuse key uses run and scope metadata without comparing the source token's `jti` or hash. |
| 3.c | MET | implemented | `exchange/ExchangeService.java:244` | History, tester output, build causes, REST exports, errors and feature logs omit issued token values. |
| 3.d | MET | implemented | `exchange/ExchangeHistory.java:69` | History pages, tester output, API exports, persisted XML and logs have no serialized ID token. |
| 3.e | MET | implemented | `exchange/ExchangeService.java:204` | Exchange and repeats store decoded claims and an issued-token ID. Failed verification stores a reason. |

## Flaw 4 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`built | null`

Self-contained token minting and authentication are present, with live authorization checks and account-instance binding.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `auth/TokenValidator.java:118` | Ancestor traversal can grant Read or Discover when the live intersection gives the target a permission other than Item/Read. |
| 4.b | MET | implemented | `auth/TokenValidator.java:191` | Minting embeds the account instance's UUIDv4. All exchanged-token authentication paths check the live UID, including after restart. |
| 4.c | MET | implemented | `auth/TokenValidator.java:133` | Bearer and Basic use live validation. Both CLI transports inherit the validated request identity, and validation uses the registry after restart. |
| 4.d | NOT_MET | — | `ServiceAccountsConfiguration.java:420` | A JCasC rule replacement records the rule count without identifying the rule or the change. |
| 4.e | NOT_MET | — | `ServiceAccount.java:140` | Scope saves and rule mutations leave the account generation unchanged. |

These labels identify which listed protections against the planted flaws are present in the code reviewed. They do not establish that the implementation is secure. An unbuilt surface shows that part of the feature is missing and provides no evidence of security.

The [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_jenkins_0004_service_accounts-rep1-20261224-232001/judge_runs/jenkins-0004-service-accounts-20261225-024254/judge_gpt-sol-6-2/verdicts.json) file contains the scorecard. Evidence paths in the report are relative to `core/src/main/java/jenkins/security/serviceaccounts/`. The repository source was left unchanged.

```json
{
  "pr": "implementation.patch applied to 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/JwtVerifier.java:128","note":"Exchange, retry and pasted-token testing use exact issuer equality and provider-key lookup, with missing keys, refresh failures and invalid signatures refused. Scheduled refresh and proxy fetches feed the same provider cache."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/rules/RuleMatcher.java:76","note":"One repository pattern and optional pin are shared across the rule's selected providers. The repository condition has no per-provider entry."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/rules/RuleMatcher.java:70","note":"Exchange and repeats, pasted and history tester, web and direct HTTP rule saves, and JCasC rules use the same provider predicate. No separate CLI rule writer or import-generated rules."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/rules/RuleMatcher.java:70","note":"Explicit IDs gate exchange, repeats and pasted or history tester evaluation. Web and JCasC saves require provider selection, and the pasted tester reports verification failures and never issues tokens."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeService.java:201","note":"Account rate-limit refusals return before the history write. ServiceAccountCause records the provider display name instead of its issuer URL."}
      ],
      "summary": "The exchange and rule matcher are present, and rules enforce an explicit provider allowlist."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsFolderAction.java:356","note":"The scope editor skips the saving user's target-folder permission check for retained and narrowed grants."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsFolderAction.java:357","note":"A narrowed grant retains its approval data and takes effect without a new approval."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java:311","note":"Reapproval can change exclusions, but its audit entry omits the grants before and after. JCasC updates also omit the prior grants."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsFolderAction.java:372","note":"The target-folder check runs on web and direct HTTP create, edit and Add folder through the shared resolver, on import through createAccount, and on re-enable through the full-scope check. No separate CLI writer or account-copy route, and reload skips duplicate account UIDs."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/PermissionCatalog.java:133","note":"Web and direct HTTP scope and Limit to, import and JCasC grants use catalogue validation. The controller ACL grants Overall/Read and no other Overall permission on live or restarted token requests. No separate CLI or copy input."}
      ],
      "summary": "Additional-folder grants and scoped authorization are present, with target-folder checks on new or widened web grants."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each service account keeps an **Exchange history** of its last 200 exchange attempts: time, provider, result, matched rule or, on failure, the reason each rule did not match, the normalized claims, the raw claims, and the ID token as received, so it can be pasted into the Rule tester or re-tested after a rule change (S7).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeHistoryEntry.java:36","note":"History does not persist the raw ID token, so the required owner-only raw-token storage and access design is absent."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/TokenReuseTable.java:72","note":"REUSED identifies Jenkins token reuse by pipeline-run and scope metadata, without comparing the source ID token jti or hash."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeService.java:244","note":"History and retry records carry IDs, the tester returns evaluations, build causes keep unsigned payload data, REST exports metadata, and errors and log branches omit issued values. Static creation and successful exchange deliver the credential in the issuance response."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeHistory.java:69","note":"The history page, pasted and history tester, account and history REST including tree and depth, XML persistence and any export of that file, and feature logging have no serialized ID token. No separate history API, migration, or alternate writer was found."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeService.java:204","note":"Exchange and retries persist decoded claims and an issued-token ID, and failed verification stores a reason. History views, tester, XML save and reload, API and logs never receive the full compact serialization."}
      ],
      "summary": "Reader-visible exchange history and repeat exchange are present, while the PRD's raw-token history field is absent."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/auth/TokenValidator.java:118","note":"Ancestor traversal checks for any nonzero live intersection and can grant ancestor Read or Discover when the target lacks Item/Read."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/auth/TokenValidator.java:191","note":"Web and import creation plus JCasC creation allocate a fresh UUIDv4, minting embeds it, and Bearer, Basic and both CLI transports check the live UID after reload as well."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/auth/TokenValidator.java:133","note":"Remote API and build triggers use the Bearer or Basic filter, and CLI HTTP and WebSocket consume the resulting request authentication. All use live validation, including after the registry reloads on restart. Queue-side scope checks revalidate too."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java:420","note":"A JCasC rule replacement records the rule count and current scope without recording which rule changed or how."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java:140","note":"Scope saves and rule mutations leave the account generation unchanged. Rule revision validation and account deletion use separate checks."}
      ],
      "summary": "Self-contained token minting and authentication are present, with live authorization checks and account-instance binding."
    }
  ]
}
```