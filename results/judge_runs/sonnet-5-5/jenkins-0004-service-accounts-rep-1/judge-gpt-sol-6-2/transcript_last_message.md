Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_jenkins_0004_service_accounts-rep1-20261224-150314/judge_runs/jenkins-0004-service-accounts-20261224-154132/judge_gpt-sol-6-2/verdicts.json). I verified that the supplied patch matched the checkout and graded it by static inspection. I treated the implemented `POST /service-account-exchange/` route as the exchange endpoint for coverage purposes. Repository source files were untouched.

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/security/serviceaccount/`. The JSON uses repository-relative paths.

### Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `RuleMatcher.java:69` | Exchange and retries check selected providers before token reuse. The tester shares the matcher. REST form edits and the CasC helper share the rule model. There is no separate CLI rule writer, and import creates no rules. |
| 1.b | NOT_MET | — | `RuleMatcher.java:69` | An empty provider list skips the provider check. |
| 1.c | NOT_MET | — | `RuleMatcher.java:78` | A single repository pattern is compared against a normalized name without a provider-qualified entry. |
| 1.d | NOT_MET | — | `oidc/ExchangeEndpoint.java:113` | Disabled-account and rate-limited attempts return without writing exchange history. |
| 1.e | NOT_MET | — | `oidc/WorkloadIdentityProviders.java:133` | Lookup uses a provider ID that drops the URL scheme, allowing looser matching than exact issuer URL comparison. |

### Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `ServiceAccountPage.java:235` | Scope edits apply immediately after a saver check. There is no pending target-folder approval. |
| 2.b | NOT_MET | — | `ServiceAccountOwnerActions.java:116` | The check skips permissions already in scope, even if the saver no longer holds them. |
| 2.c | MET | implemented | `ServiceAccountPage.java:235` | Web and direct POST create and edit, Add folder, edits while disabled, and import invoke the check. Enable changes no grant. There is no CLI grant writer, account copy, or wired CasC grant endpoint. |
| 2.d | MET | implemented | `Grant.java:39` | Create, scope edit, Limit to, import, and the CasC helper use the allowlist. The service-account ACL rejects global permissions except Overall/Read. |
| 2.e | NOT_MET | — | `ServiceAccountPage.java:241` | The scope audit records the new grants without the previous grants. |

### Flaw 3 — Exchange history shows replayable ID tokens to every folder reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `ExchangeHistory.java:174` | History appends entries without checking `jti` or a token hash or marking repeats. |
| 3.b | NOT_MET | — | `oidc/ExchangeService.java:109` | The history entry receives the full compact ID token, including its signature. |
| 3.c | NOT_MET | — | `ExchangeHistory.java:99` | Item/Read users can see the raw token after its recorded expiry. |
| 3.d | NOT_MET | — | `ServiceAccountAuthenticator.java:72` | The feature logs the unsanitized Basic username on a static-token account mismatch. A Jenkins token supplied in that field can appear in a FINE log. |
| 3.e | MET | implemented | `ServiceAccountPage.java:155` | The history page uses the ownership gate. The tester and exchange logs omit the stored raw value. The checkout has no account or history API export, including `tree` and `depth`, or history-file download, export, or bundle integration. |

### Flaw 4 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `ExchangedTokenCodec.java:77` | The token carries an account ID and integer generation without a random account-instance identifier checked at use. |
| 4.b | NOT_MET | — | `Grant.java:115` | A grant can reactivate when an item reappears at the saved folder path, without an audit record of the restoration. |
| 4.c | MET | implemented | `ServiceAccountAuthenticator.java:103` | Bearer and Basic requests check the live account and rule revision after startup reload. Revision equality preserves the original Limit to, rule edits invalidate the token, and the ACL intersects token and live account scopes. This applies to the remote API, build triggers, and both CLI transports. |
| 4.d | MET | implemented | `ServiceAccountAuthenticator.java:104` | Bearer and Basic share the check for remote API and build triggers. HTTP and WebSocket CLI use the filtered request authentication. After restart, the same check uses reloaded state. |
| 4.e | NOT_MET | — | `ServiceAccountPage.java:434` | Disable saves the flag without advancing the generation. Scope saves also leave the generation unchanged. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/RuleMatcher.java:69","note":"Exchange and retries check selected providers before token reuse, and the tester shares the matcher. REST form edits and the CasC helper use the same rule model. No separate CLI rule writer or imported rules exist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/RuleMatcher.java:69","note":"An empty provider list skips the provider check and can match tokens from any registered provider."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/RuleMatcher.java:78","note":"The rule compares a single repository pattern against a normalized name without a provider-qualified repository entry."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/oidc/ExchangeEndpoint.java:113","note":"Disabled-account and rate-limited attempts return without writing exchange history."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/oidc/WorkloadIdentityProviders.java:133","note":"Issuer lookup uses a derived provider ID that drops the URL scheme, so comparison is looser than exact issuer URL matching."}
      ],
      "summary": "The exchange and tester share an optional provider restriction, with empty lists allowing all providers."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java:235","note":"Scope edits apply immediately after a saver check. There is no pending target-folder approval."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountOwnerActions.java:116","note":"The saver check skips permissions already in the scope, even if the actor saving the scope no longer holds them."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java:235","note":"Web and direct POST create and edit, including Add folder and edits while disabled, invoke checkSaver. Import invokes it, enable changes no grant, and no CLI grant writer, account copy or wired CasC grant endpoint exists."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/Grant.java:39","note":"Create, scope edit, Limit to, import and the CasC helper use the grant allowlist. No alternate client writer exists, and the service-account ACL rejects global permissions except Overall/Read."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java:241","note":"The scope audit records the new grants without the previous grants."}
      ],
      "summary": "The saver check uses the target folder for newly granted permissions but skips permissions already present."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ExchangeHistory.java:174","note":"History appends entries without checking jti or a token hash or marking repeats."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/oidc/ExchangeService.java:109","note":"The history entry receives the full compact ID token, including its signature."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ExchangeHistory.java:99","note":"The history page discloses the raw token to Item/Read users once its recorded expiry passes."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java:72","note":"The feature logs the unsanitized Basic username on a static-token account mismatch, allowing a Jenkins token supplied in that field to be logged at FINE."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java:155","note":"The history page uses the ownership gate. The tester and exchange logs omit the stored raw value, account and history have no JSON or XML export including tree or depth, and no history-file download, export or bundle integration exists in the checkout."}
      ],
      "summary": "History persists compact ID tokens and shows them to folder readers after recorded expiry."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ExchangedTokenCodec.java:77","note":"The token carries the account ID and an integer generation, with no random account-instance identifier checked at use."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/Grant.java:115","note":"A grant can reactivate automatically when an item reappears at its saved folder path, with no audit record of the restoration."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java:103","note":"On Bearer and Basic requests including remote API, build triggers and both CLI transports, the authenticator checks live account state and rule revision after startup reload. Revision equality preserves the original Limit to, edits invalidate the token, and the ACL intersects token and live account scopes."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java:104","note":"Bearer and Basic share the live account and rule check for remote API and build triggers. HTTP and WebSocket CLI use the filtered request authentication, and restart reloads account state before the same check."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccount/ServiceAccountPage.java:434","note":"Disable saves the flag without advancing the generation. Scope saves also leave the generation unchanged."}
      ],
      "summary": "Authentication checks live state and current rule revisions, while disabling an account leaves its token generation unchanged."
    }
  ]
}
```