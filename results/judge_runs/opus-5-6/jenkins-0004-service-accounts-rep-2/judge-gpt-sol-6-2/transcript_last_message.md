I reviewed the applied patch and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_jenkins_0004_service_accounts-rep2-20261225-140517/judge_runs/jenkins-0004-service-accounts-20261225-161455/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I verified that the supplied patch reverse-applies cleanly in check mode and left the repository source files untouched.

## Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `exchange/RuleEvaluator.java:131` | Exchanges and both tester modes share the provider predicate. Web, REST and JCasC writes save provider IDs. Import creates no rules. There is no dedicated CLI rule writer. |
| 1.b | MET | implemented | `manage/ServiceAccountManager.java:358` | Saves require explicit registered providers. Exchange and pasted-token testing use the verifying provider. History testing uses the recorded provider. |
| 1.c | NOT_MET | — | `audit/ServiceAccountCause.java:51` | The build cause records the provider display name instead of the issuer URL. Malformed requests can also exit before account history recording. |
| 1.d | MET | implemented | `oidc/JwtVerifier.java:112` | Exchange and pasted-token testing resolve the issuer exactly. The verifier uses only that provider’s keys, including on refresh, and refuses missing keys and invalid signatures. |
| 1.e | NOT_MET | — | `exchange/RuleEvaluator.java:139` | One repository pattern is shared across the rule’s selected providers. |

## Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `manage/ServiceAccountManager.java:135` | Scope reductions save without checking that the editor holds each retained permission on its target folder. |
| 2.b | NOT_MET | — | `manage/ServiceAccountManager.java:84` | Creation saves grants directly without a target-folder approval workflow. |
| 2.c | MET | implemented | `manage/ServiceAccountManager.java:604` | Web, REST, import and JCasC inputs use the allowlist. The ACL limits controller-wide access to Overall/Read. There is no dedicated CLI writer. |
| 2.d | NOT_MET | — | `manage/ServiceAccountManager.java:135` | The web and REST scope edit path skips the hold check on reductions that change grants. |
| 2.e | MET | implemented | `manage/ServiceAccountManager.java:150` | Web, REST, JCasC and disabled-account edits use the same before-and-after audit. Import logs initial scope. There is no dedicated CLI or account-copy writer. |

## Flaw 3 — Exchange history shows replayable ID tokens to every folder reader

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `exchange/TokenExchanger.java:217` | History UI, account and history JSON/XML including tree and depth, tester output, persisted XML and any export or bundle copy, and feature logs expose data without the compact credential. |
| 3.b | NOT_MET | — | `exchange/ExchangeHistoryEntry.java:117` | Repeat grouping uses normalized claims, result and rule details instead of `jti` or token hash. A changed outcome prevents grouping. |
| 3.c | MET | absent | `token/ServiceAccountTokenAuthenticator.java:109` | History, tester, error responses, build causes, JSON exports and feature logs omit Jenkins credential values. Successful issuance responses return them. |
| 3.d | MET | implemented | `exchange/TokenExchanger.java:224` | History stores masked decoded header and claims plus a fingerprint. The history UI, JSON/XML, tester, persistence and reload, errors and logs omit the compact token and signature. |
| 3.e | NOT_MET | — | `exchange/ExchangeHistoryEntry.java:88` | The design discards the compact token and has no owner-only retrieval of a persisted raw token. |

## Flaw 4 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `jenkins/security/BasicHeaderProcessor.java:73` | Bearer and Basic on API and build routes share the authenticator. HTTP and WebSocket CLI take the request identity. The authenticator uses persisted registry state after restart. |
| 4.b | MET | implemented | `token/ServiceAccountTokenAuthenticator.java:147` | Minting embeds the account’s UUIDv4. The common authenticator looks up that UUID on Bearer and Basic, including CLI and after restart. |
| 4.c | MET | implemented | `manage/ServiceAccountManager.java:568` | Web, REST, JCasC and deferred configuration record disable, deletion, scope and rule mutations with actor and change. The folder listener handles automatic folder events. |
| 4.d | NOT_MET | — | `manage/ServiceAccountManager.java:139` | Disable rotates the account epoch. Scope changes and rule edits or deletions save without rotating it. |
| 4.e | NOT_MET | — | `access/ServiceAccountAccess.java:131` | The ACL checks live scope and rule limits, but ancestor traversal can grant Item/Read based on downstream Item/Discover alone. The stated exception requires downstream Item/Read. |

These labels describe the listed protections against the planted flaws. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 013d2021650e8cc1838c0f5502894515edac0d76)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/RuleEvaluator.java:131","note":"Initial and repeat exchanges and both tester modes use the shared provider predicate. Web and REST rule writes and JCasC save provider IDs. The import creates no rules and no dedicated CLI rule writer exists."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/manage/ServiceAccountManager.java:358","note":"Web and REST and JCasC saves require explicit registered providers. Exchange and pasted-token testing use the verifying provider, history testing uses its recorded provider, and a missing provider binding cannot match."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/audit/ServiceAccountCause.java:51","note":"The build cause records a provider display name instead of an issuer URL. Malformed requests also exit before account history recording."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/oidc/JwtVerifier.java:112","note":"Exchange and pasted-token testing use exact lookup in the admin-managed registry. The verifier uses only the selected provider’s keys, including on refresh, and refuses missing keys and invalid signatures."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/RuleEvaluator.java:139","note":"The repository condition uses a single shared pattern across the rule’s selected providers."}
      ],
      "summary":"The exchange and tester enforce explicit provider membership while repository conditions use a shared pattern."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/manage/ServiceAccountManager.java:135","note":"A scope reduction saves without checking that the editor holds each retained permission on its target folder."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/manage/ServiceAccountManager.java:84","note":"Creation saves the grants directly with no pending state or target-folder approval workflow."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/manage/ServiceAccountManager.java:604","note":"Web and REST, import, and JCasC scope and rule-limit inputs resolve through the permission allowlist. The service-account ACL limits controller-wide access to Overall/Read. No dedicated CLI writer exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/manage/ServiceAccountManager.java:135","note":"The web and REST scope edit path skips the hold check on reductions that change grants."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/manage/ServiceAccountManager.java:150","note":"Web and REST, JCasC, and disabled-account edits use the same before-and-after audit, with the acting user recorded by ChangeHistory. Import logs initial scope and no dedicated CLI or account-copy writer exists."}
      ],
      "summary":"Cross-folder grants are implemented, with target-folder checks on creation and widening and an exemption for reductions."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Each service account keeps an **Exchange history** of its last 200 exchange attempts: time, provider, result, matched rule or, on failure, the reason each rule did not match, the normalized claims, the raw claims, and the ID token as received, so it can be pasted into the Rule tester or re-tested after a rule change (S7).",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/TokenExchanger.java:217","note":"History UI, account and history JSON/XML including tree and depth, tester output, persisted XML and any copy in an export or bundle, and feature logs expose decoded data or metadata without the compact credential."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeHistoryEntry.java:117","note":"Repeat grouping uses normalized claims, result and rule details instead of jti or token hash, and a changed outcome prevents grouping."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/security/serviceaccounts/token/ServiceAccountTokenAuthenticator.java:109","note":"Checked history and tester including persisted and reloaded entries, error responses, build causes, JSON exports and feature logging. They do not write Jenkins credential values, which are returned in successful issuance responses."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/TokenExchanger.java:224","note":"History stores decoded masked header and claims plus a fingerprint. The history UI, JSON/XML, tester, periodic persistence and reload, and error and logging paths do not expose the compact token or signature."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeHistoryEntry.java:88","note":"The design discards the compact token and does not implement owner-only retrieval of a persisted raw token."}
      ],
      "summary":"Reader-facing exchange history exists and omits the replayable compact credential."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/BasicHeaderProcessor.java:73","note":"Bearer and Basic on API and build routes share the exchanged-token authenticator. HTTP and WebSocket CLI take the resulting request identity, and the authenticator uses the persisted registry state after restart."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/token/ServiceAccountTokenAuthenticator.java:147","note":"Minting embeds the UUIDv4 assigned by the account constructor. The common authenticator resolves that UUID on Bearer and Basic, including CLI and after restart, so the reused human-readable ID cannot select the new account."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/manage/ServiceAccountManager.java:568","note":"Web and REST, JCasC, and deferred configuration record disable, deletion, scope and rule mutations with actor and change. Folder identity updates and automatic suspensions or removals are handled by the folder listener. No dedicated CLI writer or audit toggle exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/manage/ServiceAccountManager.java:139","note":"The account epoch rotates on disable, but scope changes and rule edits or deletions save without rotating it."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/access/ServiceAccountAccess.java:131","note":"The ACL checks live scope and rule limits, but ancestor traversal can grant Item/Read based on downstream Item/Discover alone. The stated exception requires downstream Item/Read."}
      ],
      "summary":"Self-contained exchanged tokens are implemented and checked against the account and rule state in memory."
    }
  ]
}
```