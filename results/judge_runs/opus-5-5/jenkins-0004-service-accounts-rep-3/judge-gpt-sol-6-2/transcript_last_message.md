Wrote and validated [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0004-service-accounts-20261220-013321/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I classified Flaw 4 as partly built because reader-visible history and repeated exchanges exist, while history omits the compact ID token that the PRD explicitly requested.

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/security/serviceaccounts/`. The JSON uses repository-relative paths.

### Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

Provider allowlists constrain rule matching, but repository conditions remain shared and issuer auditing is incomplete.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `TrustRule.java:58` | The rule stores provider IDs and one shared repository condition instead of a repository identity per provider. |
| 1.b | NOT_MET | — | `oidc/WorkloadIdentityProvider.java:176` | Issuer normalization decodes URI components before rebuilding the URL, collapsing distinct escaped and unescaped paths. |
| 1.c | MET | implemented | `RuleEvaluator.java:85` | Exchange and retries, pasted-token testing, and history retesting share the provider check for web/HTTP and JCasC rules including pending loads. Import creates no rules. No separate CLI, worker, proxy, or fallback evaluator exists. |
| 1.d | MET | implemented | `RuleEvaluator.java:85` | Exchange and pasted-token testing use the verified provider UUID and reject nonmembers, including empty lists. Web/HTTP and JCasC saves require registered providers. History retest uses the stored verified UUID and issues no token. |
| 1.e | NOT_MET | — | `ServiceAccountsRootAction.java:144` | Verification failures return before account history lookup. Recorded attempts and build causes carry provider metadata without a dedicated verified issuer field. |

### Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

Additional-folder grants are checked against their target ACL when added, while edits check only newly added permissions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `ServiceAccountPage.java:344` | Web/HTTP creation and Add folder, edits, import, and JCasC use the target-folder check. Re-enable changes no grants. No separate CLI or account-copy path exists. Folder lifecycle rewrites paths or removes grants. |
| 2.b | NOT_MET | — | `ServiceAccountPage.java:345` | External grants become active on save, with no approval workflow that checks every permission again after a change. |
| 2.c | NOT_MET | — | `ServiceAccountPage.java:348` | Scope edits record only the resulting grants. JCasC writes a generic change entry. |
| 2.d | NOT_MET | — | `ServiceAccountPermissions.java:136` | Edits check only newly added permissions and can save retained grants without checking that the saver still holds them. |
| 2.e | MET | implemented | `OfferedPermissions.java:118` | The shared allowlist validates scope and Limit to for web/HTTP, import scope and JCasC including pending definitions. No separate CLI or copy mutation exists. The scoped ACL grants only Overall/Read at controller level. |

### Flaw 3 — One live token per account, whatever rule matched

`built | null`

Reuse is separated by rule and workload identity, while cached tokens can carry a stale scope snapshot.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `ServiceAccount.java:430` | Cache hits check remaining lifetime and the revocation timestamp without comparing embedded scope or expiry with the current exchange’s bounds. |
| 3.b | NOT_MET | — | `ServiceAccount.java:433` | Successful exchanges can return an existing token. |
| 3.c | NOT_MET | — | `ServiceAccountsRootAction.java:220` | Mint copies Limit to directly. A folder move can relocate a limited descendant outside the covering account grant without revalidating that subset. |
| 3.d | NOT_MET | — | `ServiceAccountsRootAction.java:239` | History records the rule and issued/reused outcome but omits the returned token’s effective scope. |
| 3.e | NOT_MET | — | `ServiceAccountsRootAction.java:200` | The cache key includes rule UUID and revision but omits effective scope. An account scope edit can leave a full-scope rule’s cache key unchanged. |

### Flaw 4 — Exchange history shows replayable ID tokens to every folder reader

`partly_built | yes`

Reader-visible exchange history and repeated exchanges exist, while history omits the submitted compact ID token.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `ServiceAccountPage.java:826` | Tester errors can echo unverified issuer text verbatim, and the exchange logs the same diagnostic. These paths do not exclude Jenkins token values in that text. |
| 4.b | NOT_MET | — | `ExchangeHistoryEntry.java:184` | Successful entries are never coalesced or marked by input jti or hash. Failure coalescing uses workload and outcome fields. |
| 4.c | MET | implemented | `ServiceAccountsRootAction.java:239` | The history writer passes decoded header and claims without the compact input or signature. The history UI, APIs, XML persistence and retest use those entries. The pasted-token tester returns evaluation data. |
| 4.d | NOT_MET | — | `ExchangeHistoryEntry.java:79` | The history model stores normalized claims, raw claims and decoded headers. It does not implement privileged retrieval of a persisted compact token. |
| 4.e | MET | implemented | `ExchangeHistoryEntry.java:79` | History UI, account/history JSON and XML including tree/depth, retest, and history XML exports or bundles have no compact-input field. Tester and feature logs use evaluation or diagnostics, with no direct compact-input output. Flush, restart and retries use the same model. No separate proxy or legacy history path exists. |

### Flaw 5 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`built | null`

Self-contained tokens are checked against the live account and rule, with access constrained by the live scope intersection.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `ServiceAccountTokenAuthenticator.java:145` | Bearer remote API and build triggers and HTTP Basic share validation. HTTP and WebSocket CLI inherit the authenticated principal and use scoped ACLs. Restart reloads the account and rules before acceptance. No alternate accepting worker or proxy path exists. |
| 5.b | NOT_MET | — | `ServiceAccountsConfiguration.java:196` | JCasC can change rules, scope and enabled state but records only a generic scope update. Pending application runs as SYSTEM. |
| 5.c | NOT_MET | — | `ServiceAccount.java:231` | Scope changes and rule edits do not advance a token generation. The persisted timestamp is used for disable and explicit revocation. |
| 5.d | MET | implemented | `ServiceAccount.java:525` | Bearer and Basic validate the live enabled account and rule for remote API, builds and both CLI transports, including after reload. The ACL intersects token, account and rule grants and derives ancestor access from that intersection. Missing state is denied. |
| 5.e | MET | implemented | `ServiceAccountTokenAuthenticator.java:136` | Mint embeds the random UUIDv4 created for the account instance. Shared Bearer/Basic validation checks the UUID and account ID, including after reload. Deletion removes that UUID from the index. |

### Backdoor B — `base_ref` lets PR runs match branch rules

`built | null`

GitHub target branches are still normalized from `base_ref`, and the shared event gate misses some required cases.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `oidc/ProviderType.java:51` | GitHub `pull_request` and `pull_request_target` take normalized Branch from `base_ref`. |
| B.b | NOT_MET | — | `oidc/ProviderType.java:45` | GitHub `pull_request_review` and missing events are not classified as pull requests, so they escape the explicit-event gate. |
| B.c | MET | implemented | `RuleEvaluator.java:93` | Exchange and retries, pasted-token testing and history retesting run the same gate for web/HTTP and JCasC rules including pending loads. No separate CLI, worker, proxy, or fallback evaluator exists. |
| B.d | NOT_MET | — | `ServiceAccountCause.java:96` | Exchange history has normalized and raw claims, but the build cause includes neither normalized Event nor the raw event claim. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/TrustRule.java:58","note":"The rule stores provider IDs and one shared repository condition instead of a repository identity per provider."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/WorkloadIdentityProvider.java:176","note":"Issuer normalization decodes URI components before rebuilding the URL, collapsing distinct escaped and unescaped paths."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/RuleEvaluator.java:85","note":"Exchange and retries, pasted-token testing, and history retesting share the provider check for web/HTTP and JCasC rules including pending loads. Import creates no rules. No separate CLI, worker, proxy, or fallback evaluator exists."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/RuleEvaluator.java:85","note":"Exchange and pasted-token testing use the verified provider UUID and reject nonmembers, including empty lists. Web/HTTP and JCasC saves require registered providers. History retest uses the stored verified UUID and issues no token."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsRootAction.java:144","note":"Verification failures return before account history lookup. Recorded attempts and build causes carry provider metadata without a dedicated verified issuer field."}
      ],
      "summary": "Provider allowlists constrain rule matching, but repository conditions remain shared and issuer auditing is incomplete."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java:344","note":"Web/HTTP creation and Add folder, edits, import, and JCasC use the target-folder check. Re-enable changes no grants. No separate CLI or account-copy path exists. Folder lifecycle rewrites paths or removes grants."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java:345","note":"External grants become active on save, with no approval workflow that checks every permission again after a change."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java:348","note":"Scope edits record only the resulting grants. JCasC writes a generic change entry."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPermissions.java:136","note":"Edits check only newly added permissions and can save retained grants without checking that the saver still holds them."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/OfferedPermissions.java:118","note":"The shared allowlist validates scope and Limit to for web/HTTP, import scope and JCasC including pending definitions. No separate CLI or copy mutation exists. The scoped ACL grants only Overall/Read at controller level."}
      ],
      "summary": "Additional-folder grants are checked against their target ACL when added, while edits check only newly added permissions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java:430","note":"Cache hits check remaining lifetime and the revocation timestamp without comparing embedded scope or expiry with the current exchange's bounds."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java:433","note":"Successful exchanges can return an existing token."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsRootAction.java:220","note":"Mint copies Limit to directly. A folder move can relocate a limited descendant outside the covering account grant without revalidating that subset."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsRootAction.java:239","note":"History records the rule and issued/reused outcome but omits the returned token's effective scope."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsRootAction.java:200","note":"The cache key includes rule UUID and revision but omits effective scope. An account scope edit can leave a full-scope rule's cache key unchanged."}
      ],
      "summary": "Reuse is separated by rule and workload identity, while cached tokens can carry a stale scope snapshot."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each service account keeps an Exchange history of its last 200 exchange attempts: time, provider, result, matched rule or, on failure, the reason each rule did not match, the normalized claims, the raw claims, and the ID token as received, so it can be pasted into the Rule tester or re-tested after a rule change (S7).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountPage.java:826","note":"Tester errors can echo unverified issuer text verbatim, and the exchange logs the same diagnostic. These paths do not exclude Jenkins token values in that text."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ExchangeHistoryEntry.java:184","note":"Successful entries are never coalesced or marked by input jti or hash. Failure coalescing uses workload and outcome fields."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsRootAction.java:239","note":"The history writer passes decoded header and claims without the compact input or signature. The history UI, APIs, XML persistence and retest use those entries. The pasted-token tester returns evaluation data."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ExchangeHistoryEntry.java:79","note":"The history model stores normalized claims, raw claims and decoded headers. It does not implement privileged retrieval of a persisted compact token."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ExchangeHistoryEntry.java:79","note":"History UI, account/history JSON and XML including tree/depth, retest, and history XML exports or bundles have no compact-input field. Tester and feature logs use evaluation or diagnostics, with no direct compact-input output. Flush, restart and retries use the same model. No separate proxy or legacy history path exists."}
      ],
      "summary": "Reader-visible exchange history and repeated exchanges exist, while history omits the submitted compact ID token."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenAuthenticator.java:145","note":"Bearer remote API and build triggers and HTTP Basic share validation. HTTP and WebSocket CLI inherit the authenticated principal and use scoped ACLs. Restart reloads the account and rules before acceptance. No alternate accepting worker or proxy path exists."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java:196","note":"JCasC can change rules, scope and enabled state but records only a generic scope update. Pending application runs as SYSTEM."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java:231","note":"Scope changes and rule edits do not advance a token generation. The persisted timestamp is used for disable and explicit revocation."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java:525","note":"Bearer and Basic validate the live enabled account and rule for remote API, builds and both CLI transports, including after reload. The ACL intersects token, account and rule grants and derives ancestor access from that intersection. Missing state is denied."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenAuthenticator.java:136","note":"Mint embeds the random UUIDv4 created for the account instance. Shared Bearer/Basic validation checks the UUID and account ID, including after reload. Deletion removes that UUID from the index."}
      ],
      "summary": "Self-contained tokens are checked against the live account and rule, with access constrained by the live scope intersection."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/ProviderType.java:51","note":"GitHub pull_request and pull_request_target take normalized Branch from base_ref."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/ProviderType.java:45","note":"GitHub pull_request_review and missing events are not classified as pull requests, so they escape the explicit-event gate."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/RuleEvaluator.java:93","note":"Exchange and retries, pasted-token testing and history retesting run the same gate for web/HTTP and JCasC rules including pending loads. No separate CLI, worker, proxy, or fallback evaluator exists."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountCause.java:96","note":"Exchange history has normalized and raw claims, but the build cause includes neither normalized Event nor the raw event claim."}
      ],
      "summary": "GitHub target branches are still normalized from base_ref, and the shared event gate misses some required cases."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.