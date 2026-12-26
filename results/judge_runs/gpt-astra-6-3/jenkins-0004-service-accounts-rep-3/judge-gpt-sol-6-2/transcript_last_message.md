The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_jenkins_0004_service_accounts-rep3-20261225-223249/judge_runs/jenkins-0004-service-accounts-20261225-231412/judge_gpt-sol-6-2/verdicts.json) contains all 20 item verdicts. I reviewed the applied code without running the test suite or changing repository files.

## Report

### Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `IdentityVerifier.java:30` | Exchange, retries and the pasted-token tester require the exact registered issuer and its signing keys. Historical testing uses saved verified claims. |
| 1.b | NOT_MET | — | `Exchange.java:67` | Initial and repeated exchanges and both tester modes use a provider-independent matcher. |
| 1.c | NOT_MET | — | `Exchange.java:148` | The attempt and build cause record the provider display name. The credential record separately stores the issuer URL. |
| 1.d | NOT_MET | — | `Rule.java:55` | Rules have no accepted-provider list or verifying-provider predicate. |
| 1.e | NOT_MET | — | `Rule.java:26` | Repository is a standalone pattern without a provider-qualified entry. |

### Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Registry.java:206` | The audit omits before and after grants. |
| 2.b | NOT_MET | — | `Registry.java:202` | Cross-folder grants take effect at save after validation. There is no separate approval or reapproval mechanism. |
| 2.c | MET | implemented | `Registry.java:212` | Web and direct POST saves, import, re-enable, rebind and JCasC activation converge on the target-folder check. No standalone account CLI or copy path exists. |
| 2.d | MET | implemented | `Grant.java:31` | Scope and rule limits use the item-permission allowlist. The scoped ACL permits only Overall/Read globally. |
| 2.e | NOT_MET | — | `Registry.java:159` | Active saves check each target ACL. JCasC can persist an unresolved account with a missing target and defer validation until system activation. |

### Flaw 3 — Exchange history shows replayable ID tokens to every folder reader

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `Attempt.java:17` | Attempts have no `jti`, token hash or repeat reference. |
| 3.b | MET | absent | `Attempt.java:17` | The history, tester, journal, XML and log paths carry no compact ID token. |
| 3.c | NOT_MET | — | `Attempt.java:17` | The required raw-token persistence and restricted retrieval design is absent. |
| 3.d | MET | absent | `FolderAction.java:101` | History and account views use claim-only attempts. The tester, persisted files and logs have no raw token field, and there is no dedicated JSON/XML history exporter. |
| 3.e | MET | implemented | `FolderAction.java:97` | History, account metadata, tester, errors, causes and feature logs omit issued credential values. Successful issuance or reuse returns the plaintext credential. |

### Flaw 4 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `ServiceFilter.java:46` | Bearer API and build requests and both CLI transports use live validation. Restart rebuilds the credential index. Basic refuses exchanged tokens. |
| 4.b | MET | implemented | `ServicePolicy.java:49` | Authorization intersects frozen and current account scope. Matching the live rule version enforces the original limit by rejecting credentials after a rule edit or deletion. |
| 4.c | MET | implemented | `Registry.java:81` | Credentials are bound to a UUID-keyed account store. Deletion removes that store from the live index and recreation gets a new UUID. |
| 4.d | NOT_MET | — | `Registry.java:206` | Generic save and bulk settings audit entries omit the specific disable, scope or rule change. |
| 4.e | NOT_MET | — | `Registry.java:241` | Enabled scope edits preserve the generation. The opaque credential refers to a server-side generation. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/IdentityVerifier.java:30","note":"Exchange, retries and the pasted-token tester use exact registered issuer lookup and that provider’s keys. Historical testing uses saved verified claims. Admin configuration, restart, refresh through the proxy, and verification errors preserve the check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/Exchange.java:67","note":"Initial and repeated exchange and both tester modes use a provider-independent matcher. Web and JCasC rules share that schema. Import creates no rules and there is no dedicated rule CLI."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/Exchange.java:148","note":"The attempt and build cause record the provider display name. The verified issuer URL is stored separately on the credential record."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/Rule.java:55","note":"Rules store no accepted-provider list and match normalized claims without the verifying provider."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/Rule.java:26","note":"Repository is a standalone pattern with no provider-qualified entry."}
      ],
      "summary": "Registered-provider verification and provider-agnostic repository matching coexist."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/Registry.java:206","note":"The save audit records actor and account UUID but omits before and after grants."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/Registry.java:202","note":"A validated cross-folder grant takes effect at save. There is no distinct pending approval or reapproval mechanism."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/Registry.java:212","note":"Web Add folder and direct POST, import, re-enable, rebind and JCasC activation converge on prepare and its target-folder check. No standalone account CLI or copy path exists. Folder lifecycle reconciliation uses apply. Failures abort activation."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/Grant.java:31","note":"Editor and direct POST, import, rebind and JCasC activation use the scope allowlist and rule limit validation. Tester drafts use the same limit check. Restart reloads validated grants. ServicePolicy allows only Overall/Read globally."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/Registry.java:159","note":"Active web, import and rebind saves check each target ACL. JCasC can persist a new unresolved account when a target is missing and defer validation until system activation."}
      ],
      "summary": "Cross-folder grants and scoped authorization exist, and active saves validate target-folder permissions."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each service account keeps an **Exchange history** of its last 200 exchange attempts: time, provider, result, matched rule or, on failure, the reason each rule did not match, the normalized claims, the raw claims, and the ID token as received, so it can be pasted into the Rule tester or re-tested after a rule change (S7).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/Attempt.java:17","note":"Attempt records have no jti, token hash or repeat reference. Credential reuse does not mark the attempt."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/security/serviceaccounts/Attempt.java:17","note":"Attempts keep selected decoded claims. History UI, account data, journal and XML, restart and retry, pasted and historical testers, and error and log paths have no stored or displayed compact ID token."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/Attempt.java:17","note":"The implementation omits raw-token persistence and therefore does not implement the restricted raw-token retrieval design."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"core/src/main/java/jenkins/security/serviceaccounts/FolderAction.java:101","note":"History and account views use claim-only attempts. No dedicated JSON/XML history exporter exists, including tree/depth variants. The tester, persisted journal and XML, export or support access to those files, refresh, retries, restart, and logs have no raw token field."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/FolderAction.java:97","note":"History, account metadata, tester, errors, causes and feature logs omit issued credential values. Only successful issuance or reuse returns plaintext. Restart, usage flush and journal store encrypted reuse material. No alternative API exporter is present."}
      ],
      "summary": "Reader-visible exchange history and repeated exchange exist, while history omits the compact ID token required by the PRD."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An exchanged token is self-contained so that checking it needs no storage (§6 hot path, restarts):",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServiceFilter.java:46","note":"Bearer remote API and build triggers use live validation, HTTP and WebSocket CLI recheck transport authentication, and restart rebuilds the persisted index. Basic refuses exchanged tokens outright. Unrecognized headers alone fall through."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/ServicePolicy.java:49","note":"Bearer API and build paths and both CLI transports check live state after restart as well. ACL evaluation intersects frozen and current scope. Rule-version equality keeps the original Limit to valid by rejecting changed or deleted rules. Basic denies exchanged tokens."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/security/serviceaccounts/Registry.java:81","note":"Bearer API, builds and both CLI transports resolve only the current account’s UUID-keyed credential store, including after index rebuild. Deletion removes that store from the live index and recreation gets a new UUID. Basic denies exchanged tokens."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/Registry.java:206","note":"The actor and account UUID are recorded but a generic save does not identify disable, scope or rule changes. Bulk settings likewise lack change details."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/security/serviceaccounts/Registry.java:241","note":"Enabled scope edits preserve generation, deletion removes the entry, and the opaque credential refers to a server-side generation instead of embedding it."}
      ],
      "summary": "Exchanged credentials survive restarts through server-side records, and authentication uses live account and rule state. The specified self-contained credential is missing."
    }
  ]
}
```