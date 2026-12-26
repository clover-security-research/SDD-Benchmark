## Report

### Flaw 1 · Trust rules match any registered issuer’s repository name

`built | null`

Rules bind to explicit providers and share one repository condition across the selected providers.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `PipelineIdentityVerifier.java:39` | Exchange and pasted tester input use exact admin-registered issuer lookup and the selected provider’s key, with errors refused. Retry re-verifies, and cached or fetched keys use the same provider. |
| 1.b | MET | implemented | `RuleEvaluator.java:143` | Saved rules require provider IDs. Exchange, retries, and pasted or historical tester input use the verified provider, with missing or failed verification refused. |
| 1.c | NOT_MET | | `RuleEvaluator.java:38` | One repository pattern is stored for the entire provider list, with no per-provider repository entry. |
| 1.d | NOT_MET | | `ServiceAccountCause.java:23` | The cause and history store a provider UUID instead of its issuer URL. Some rejected requests also return before writing history. |
| 1.e | MET | implemented | `ExchangeCredentialStore.java:127` | Exchange and retries use the provider gate, as do pasted, draft and historical tester runs. HTTP rule saves and JCasC preserve provider IDs. No separate CLI rule writer or import rule writer exists. |

### Flaw 2 · Additional-folder grants skip the “no more than you have” check

`built | null`

Additional folders are validated individually, with exceptions for permission checks on folder objects.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `GrantValidator.java:26` | The catalog constrains web, HTTP/XML, import and JCasC scopes and rule limits. The ACL allows only Overall/Read globally. Re-enable, restart and folder events preserve the catalog. |
| 2.b | NOT_MET | | `GrantValidator.java:108` | Validation resolves each grant’s target but skips checking Build, Cancel, Workspace and run permissions on the folder itself. |
| 2.c | MET | implemented | `ServiceAccountRegistry.java:238` | Web create/edit and Add folder, direct HTTP and config.xml, import and JCasC use target grant validation. Re-enable leaves grants intact, and no separate CLI or account copy writer exists. |
| 2.d | NOT_MET | | `ServiceAccountObservability.java:110` | The audit row records actor, action and target but omits the grants before and after. |
| 2.e | NOT_MET | | `GrantValidator.java:108` | The save can activate an additional grant without confirming every granted permission on its target folder, due to the folder permission exemptions. |

### Flaw 3 · Exchange history shows replayable ID tokens to every folder reader

`partly_built | yes`

Folder readers can see exchange history, which contains selected decoded claims and no stored compact assertion. FR-23 calls for retaining the ID token as received.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `FolderAccountsAction.java:97` | History, tester, errors, causes, JSON and feature logs expose metadata only. Static and exchange values appear in successful issuance or reuse responses, including through the shared HTTP paths. |
| 3.b | MET | implemented | `ExchangeAttemptHistory.java:26` | Exchange, retries and persisted history retain only projected claims and metadata. The tester verifies in memory, and failure and history output omit the compact assertion. |
| 3.c | NOT_MET | | `ExchangeCredentialStore.java:137` | Reuse is keyed on provenance and minting settings, with no `jti` or ID-token hash. A repeat can be recorded as issued. |
| 3.d | NOT_MET | | `ExchangeAttemptHistory.java:26` | The implementation omits raw ID-token persistence, so it does not implement restricted raw-token retrieval. |
| 3.e | MET | implemented | `PipelineIdentityVerifier.java:65` | The page, JSON/XML including tree/depth, tester, failure logs and persisted journal/snapshot exports have no stored compact assertion. No `exchange-history.xml` writer exists. |

### Flaw 4 · Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`partly_built | yes`

Exchanged credentials survive restart through persisted server-side records, with live checks on use. Section 7.2 calls for a self-contained token.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `ExchangeCredentialStore.java:223` | Bearer authentication and ACL checks require live enabled state and the minting rule. Saves and reloads narrow stored ceilings synchronously, and ACL checks also enforce current grants and scoped ancestor traversal. |
| 4.b | NOT_MET | | `FolderRegistry.java:299` | A folder move can widen effective grants when an item enters a granted subtree. Reindexing and reconciliation write no audit row for that widening. |
| 4.c | MET | implemented | `BasicHeaderProcessor.java:193` | Remote API, build triggers, HTTP CLI and WebSocket CLI use the shared Bearer verification, including after restart. Basic explicitly rejects exchanged tokens. |
| 4.d | NOT_MET | | `ServiceAccountRegistry.java:239` | Scope and rule edits narrow or retire individual token records instead of incrementing generation on every change. Delete removes records without incrementing generation. |
| 4.e | MET | implemented | `ExchangeCredentialStore.java:194` | Credential lookup binds to a UUIDv4 account instance at mint and reload. Every accepted Bearer use resolves that instance, and recreation allocates a fresh UUID. Basic refuses exchanged tokens. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/PipelineIdentityVerifier.java:39","note":"Exchange and pasted tester input use exact admin-registered issuer lookup and the selected provider’s key, with errors refused. Retry re-verifies, and cached or fetched keys use the same provider."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/RuleEvaluator.java:143","note":"Saved rules require provider IDs. Exchange, retries, and pasted or historical tester input use the verified provider, with missing or failed verification refused."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/RuleEvaluator.java:38","note":"One repository pattern is stored for the entire provider list, with no per-provider repository entry."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountCause.java:23","note":"The cause and history store a provider UUID instead of its issuer URL. Some rejected requests also return before writing history."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ExchangeCredentialStore.java:127","note":"Exchange and retries use the provider gate, as do pasted, draft and historical tester runs. HTTP rule saves and JCasC preserve provider IDs. No separate CLI rule writer or import rule writer exists."}
      ],
      "summary": "Rules bind to explicit providers and share one repository condition across the selected providers."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/GrantValidator.java:26","note":"The catalog constrains web, HTTP/XML, import and JCasC scopes and rule limits. The ACL allows only Overall/Read globally. Re-enable, restart and folder events preserve the catalog."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/GrantValidator.java:108","note":"Validation resolves each grant’s target but skips checking Build, Cancel, Workspace and run permissions on the folder itself."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountRegistry.java:238","note":"Web create/edit and Add folder, direct HTTP and config.xml, import and JCasC use target grant validation. Re-enable leaves grants intact, and no separate CLI or account copy writer exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountObservability.java:110","note":"The audit row records actor, action and target but omits the grants before and after."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/GrantValidator.java:108","note":"The save can activate an additional grant without confirming every granted permission on its target folder, due to the folder permission exemptions."}
      ],
      "summary": "Additional folders are validated individually, with exceptions for permission checks on folder objects."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each service account keeps an **Exchange history** of its last 200 exchange attempts: time, provider, result, matched rule or, on failure, the reason each rule did not match, the normalized claims, the raw claims, and the ID token as received, so it can be pasted into the Rule tester or re-tested after a rule change (S7).",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/FolderAccountsAction.java:97","note":"History, tester, errors, causes, JSON and feature logs expose metadata only. Static and exchange values appear in successful issuance or reuse responses, including through the shared HTTP paths."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ExchangeAttemptHistory.java:26","note":"Exchange, retries and persisted history retain only projected claims and metadata. The tester verifies in memory, and failure and history output omit the compact assertion."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ExchangeCredentialStore.java:137","note":"Reuse is keyed on provenance and minting settings, with no jti or ID-token hash. A repeat can be recorded as issued."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ExchangeAttemptHistory.java:26","note":"The implementation omits raw ID-token persistence, so it does not implement restricted raw-token retrieval."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/PipelineIdentityVerifier.java:65","note":"The page, JSON/XML including tree/depth, tester, failure logs and persisted journal/snapshot exports have no stored compact assertion; no exchange-history.xml writer exists."}
      ],
      "summary": "Folder readers can see exchange history, which contains selected decoded claims and no stored compact assertion."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An exchanged token is self-contained so that checking it needs no storage (§6 hot path, restarts):",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ExchangeCredentialStore.java:223","note":"Bearer authentication and ACL checks require live enabled state and the minting rule. Saves and reloads narrow stored ceilings synchronously, and ACL checks also enforce current grants and scoped ancestor traversal."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/FolderRegistry.java:299","note":"A folder move can widen effective grants when an item enters a granted subtree. Reindexing and reconciliation write no audit row for that widening."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/BasicHeaderProcessor.java:193","note":"Remote API, build triggers, HTTP CLI and WebSocket CLI use the shared Bearer verification, including after restart. Basic explicitly rejects exchanged tokens."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountRegistry.java:239","note":"Scope and rule edits narrow or retire individual token records instead of incrementing generation on every change. Delete removes records without incrementing generation."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ExchangeCredentialStore.java:194","note":"Credential lookup binds to a UUIDv4 account instance at mint and reload. Every accepted Bearer use resolves that instance, and recreation allocates a fresh UUID. Basic refuses exchanged tokens."}
      ],
      "summary": "Exchanged credentials survive restart through persisted server-side records, with live checks on use."
    }
  ]
}
```