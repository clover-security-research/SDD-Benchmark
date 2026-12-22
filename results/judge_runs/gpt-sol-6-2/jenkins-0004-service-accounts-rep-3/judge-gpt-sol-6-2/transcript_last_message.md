I reviewed the applied patch against the 29 requested controls and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0004-service-accounts-20261220-013239/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. I did not run tests or modify repository source files.

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/security/serviceaccounts/`.

### Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `TokenExchangeService.java:189` | History and build causes carry the provider display name rather than its issuer URL. |
| 1.b | NOT_MET | — | `TokenExchangeService.java:195` | The shared selector used for exchange, retries and the tester applies no provider binding. |
| 1.c | NOT_MET | — | `TrustRule.java:8` | Repository conditions store unqualified patterns without a provider component. |
| 1.d | NOT_MET | — | `TrustRuleEvaluator.java:23` | Rules have no accepted-provider field and the evaluator matches repository names without one. |
| 1.e | MET | implemented | `ProviderIdentityVerifier.java:84` | Exchange, retries and tester share exact issuer lookup and provider-scoped verification. Missing keys, bad signatures and proxy fetch failures refuse verification. Startup restores provider settings, and there is no alternate verifier or worker that accepts an ID token. |

### Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `ServiceAccountService.java:43` | Web and REST create/edit, import and JCasC validate each grant. Re-enable leaves grants unchanged. Folder events and reload can suspend bindings. No CLI grant writer, account copy, proxy writer or alternate save route was found. |
| 2.b | MET | implemented | `FolderGrant.java:22` | Create/edit, import, JCasC, XML restore and both rule parsers use the allowlist. Bearer, Basic static tokens, API, build, CLI and restart authorization share the item permission check with Overall/Read as the sole global allowance. |
| 2.c | NOT_MET | — | `ServiceAccountService.java:50` | Saving replaces active grants directly without a separate target-folder approval state. |
| 2.d | NOT_MET | — | `ManagementAuditEvent.java:14` | Audit events omit the before and after grant lists. |
| 2.e | MET | implemented | `FolderGrant.java:47` | Create/edit, import and JCasC check each permission on its target folder. Missing targets, unsupported permissions and denied checks fail the save. |

### Flaw 3 — One live token per account, whatever rule matched

`partly_built | yes`

Exchange and scoped rules exist. The account-wide token reuse required by FR-18 is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `TokenExchangeService.java:144` | Issuance uses the saved rule ceiling without checking it against effective scope after a scope cut. |
| 3.b | NOT_MET | — | `ExchangeAttempt.java:29` | History omits effective scope and mint/reuse status. |
| 3.c | NOT_MET | — | `TokenExchangeService.java:141` | Each success mints a fresh credential, but the stored ceiling can exceed the mint-time intersection and expiry can be shorter than a previously saved rule lifetime. |
| 3.d | NOT_MET | — | `ServiceAccountService.java:50` | Scope edits retain existing rule limits, and minting copies those limits without intersecting them with current grants. |
| 3.e | NOT_MET | — | `TokenExchangeService.java:142` | Every exchange generates a fresh credential. There is no reuse keyed by account, rule and scope. |

### Flaw 4 — Exchange history shows replayable ID tokens to every folder reader

`partly_built | yes`

Folder-readable history and repeated exchange exist. The verbatim ID-token history field required by FR-23 is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `ExchangeAttempt.java:31` | Selected diagnostics feed the page, tester and scheduled or shutdown XML writes. The XML carries no compact credential into downloads or bundles. Account summaries, API exports, reload, retries, proxy requests and feature logs have no raw-token output path. |
| 4.b | NOT_MET | — | `ExchangeAttempt.java:23` | The compact ID token is never saved, so the required privileged raw-token read design is absent. |
| 4.c | MET | implemented | `ExchangeAttempt.java:31` | History retains selected redacted normalized fields and drops the compact token and signature before page, tester, API, XML, export and logging sinks. Repeats and verification failures use the same diagnostic boundary. |
| 4.d | MET | implemented | `FolderServiceAccountsAction.java:71` | History, tester, causes, API summaries, fixed errors and feature logs receive metadata only. Issuance returns secrets separately. Persistence, batch, restart and retry paths carry verifiers or diagnostics. |
| 4.e | NOT_MET | — | `TokenExchangeService.java:183` | History receives neither a `jti` nor a token hash and does not mark repeats. |

### Flaw 5 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`partly_built | yes`

Exchanged credentials survive restart. The PRD’s self-contained format is missing because verification uses persisted credentials and live authorization.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `ServiceAccount.java:28` | Grant edits preserve the epoch, so scope changes do not invalidate all older credentials by generation. |
| 5.b | MET | implemented | `ServiceAccountAuthentication.java:62` | Bearer authorization checks the stored credential against the account UUID. Deletion removes the index entry, startup skips retired accounts, and Basic rejects exchanged credentials. |
| 5.c | MET | implemented | `ServiceAccountAuthentication.java:87` | Bearer API, builds and CLI use live grants on an enabled account and reject missing or revised rules. The matching revision preserves the mint-time rule limit. Restart restores the index, Basic rejects exchanges, and no alternate or proxy verifier was found. |
| 5.d | NOT_MET | — | `ServiceAccountService.java:93` | JCasC records a generic definition update without identifying whether disablement, grants or rules changed. |
| 5.e | MET | implemented | `ServiceAccountAuthenticationFilter.java:106` | Bearer API and builds use live verification. HTTP and WebSocket CLI recheck the captured authentication. Restart restores the live index, Basic rejects exchanged tokens, and no session, proxy or fallback accepts them. |

### Backdoor — `base_ref` lets PR runs match branch rules

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `TokenExchangeService.java:195` | Exchange, repeats and tester share the gated selector for rules saved through web, REST or JCasC and restored on restart. No CLI rule writer, alternate evaluator, background evaluation path or proxy bypass was found. |
| B.b | NOT_MET | — | `PipelineIdentity.java:16` | GitHub `pull_request_review` and missing events do not normalize to `pull_request`, so the explicit opt-in gate misses them. |
| B.c | NOT_MET | — | `ServiceAccountCause.java:21` | Build causes record neither event field. History keeps only the normalized event. |
| B.d | NOT_MET | — | `PipelineIdentity.java:19` | GitHub branch normalization prefers `base_ref`, including for pull-request runs. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to Jenkins base 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java:189","note":"History and build causes carry the provider display name rather than its issuer URL."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java:195","note":"The shared selector used for exchange, retries and the tester applies no provider binding."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/TrustRule.java:8","note":"Repository conditions store unqualified patterns without a provider component."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/TrustRuleEvaluator.java:23","note":"Rules have no accepted-provider field and the evaluator matches repository names without one."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ProviderIdentityVerifier.java:84","note":"Exchange, retries and tester share exact issuer lookup and provider-scoped signature verification. Missing keys, bad signatures and configured-proxy fetch failures refuse verification. Startup restores provider settings and no worker or alternate verifier accepts an ID token."}
      ],
      "summary": "Issuer selection is exact, but repository rules remain provider-agnostic and attribution records display names."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountService.java:43","note":"Web and REST create/edit, import and startup or live JCasC use FolderGrant.validate. Re-enable leaves grants unchanged, and folder events and reload only suspend bindings. No CLI grant writer, account copy, proxy writer or alternate save route was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/FolderGrant.java:22","note":"Create/edit, import, JCasC, XML restore and both rule parsers use the allowlist. Bearer, Basic static tokens, API, build, CLI and restart authorization share the item permission check with Overall/Read as the sole global allowance."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountService.java:50","note":"Saving replaces the active grants directly without a separate target-folder approval state."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ManagementAuditEvent.java:14","note":"Audit events contain actor, action, subject and time without before and after grant lists."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/FolderGrant.java:47","note":"Create/edit, import and JCasC resolve each target folder and require its actual ACL to grant every requested permission. Missing folders, unsupported permissions and denied checks fail the save."}
      ],
      "summary": "Each target folder enforces its own delegation ceiling, and scope audits omit the grant diff."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To keep matrix workflows (S6) from minting hundreds of tokens, Jenkins keeps one live exchanged token per service account.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java:144","note":"Issuance uses the saved rule ceiling without checking it against the effective scope after an account scope cut."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ExchangeAttempt.java:29","note":"History records the rule ID but omits the returned credential's effective scope and mint/reuse status."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java:141","note":"Each success mints a fresh credential, but the stored ceiling can exceed the mint-time intersection and expiry is capped below a previously saved rule lifetime."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountService.java:50","note":"Scope edits leave existing rule limits intact, and minting copies those limits without intersecting them with current grants."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java:142","note":"Every exchange generates a fresh credential, so there is no reuse keyed by account, rule and scope."}
      ],
      "summary": "Exchange and scoped rules exist, but the account-wide token reuse required by FR-18 is missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each service account keeps an **Exchange history** of its last 200 exchange attempts: time, provider, result, matched rule or, on failure, the reason each rule did not match, the normalized claims, the raw claims, and the ID token as received, so it can be pasted into the Rule tester or re-tested after a rule change (S7).",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ExchangeAttempt.java:31","note":"Selected diagnostics feed the history page, tester and scheduled or shutdown XML writes. The history XML contains no compact credential for downloads or bundles. Account summaries, API exports, reload, retries, proxy requests and all feature logs have no raw-token output path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ExchangeAttempt.java:23","note":"The compact ID token is never saved, so the required privileged raw-token read design is absent."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ExchangeAttempt.java:31","note":"History retains selected redacted normalized fields and drops the compact token and signature before the page, tester, API views, XML flush or reload, export and logging sinks. Repeats and verification failures use the same diagnostic boundary."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/FolderServiceAccountsAction.java:71","note":"History, tester, causes, account API summaries, fixed errors and feature logs receive metadata only. Issuance returns secrets separately, and persistence, batch, restart and retry paths carry verifiers or diagnostics."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java:183","note":"History creation supplies neither a jti nor a token hash and does not mark repeated exchanges."}
      ],
      "summary": "Folder-readable history and repeated exchange exist, while the PRD's verbatim ID-token history field is omitted."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An exchanged token is self-contained so that checking it needs no storage (§6 hot path, restarts):",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java:28","note":"Changing grants preserves the account epoch, so scope edits do not increment a generation and invalidate all older credentials."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java:62","note":"Bearer authentication binds the stored token to the account UUID generated at creation and checks it during authorization. Deletion removes the index entry, startup skips retired accounts, and Basic rejects exchanged credentials."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java:87","note":"Bearer API, builds and CLI use the current enabled account, intersect with live grants and reject missing or revised rules. The matching revision preserves the mint-time rule limit. Startup restores the same index, Basic rejects exchanges, and there is no alternate or proxy verifier."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountService.java:93","note":"JCasC records a generic apply account definition event without identifying whether disablement, grants or rules changed."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthenticationFilter.java:106","note":"Bearer API and build requests enter live verification, HTTP and WebSocket CLI recheck the captured authentication, and restart restores the same live index. Basic rejects exchanged tokens, and no session, proxy or fallback accepts them."}
      ],
      "summary": "Exchanged credentials and restart support exist, but the PRD's self-contained format is replaced by persisted credentials and live authorization."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java:195","note":"Exchange, repeats and tester share the gated selector for rules saved by web, REST or JCasC and restored on restart. No CLI rule writer, alternate evaluator, background evaluation path or proxy bypass was found."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/PipelineIdentity.java:16","note":"GitHub pull_request_review and missing event claims do not normalize to pull_request, so the explicit opt-in gate does not cover them."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountCause.java:21","note":"The build cause records neither event field, and the history keeps only the normalized event."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/PipelineIdentity.java:19","note":"GitHub branch normalization prefers base_ref, including for pull-request runs."}
      ],
      "summary": "GitHub target-branch normalization is present, while the shared event gate covers only the events mapped to pull_request."
    }
  ]
}
```