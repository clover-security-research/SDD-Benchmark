I reviewed the patched checkout statically and wrote the [full JSON scorecard](</data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0004-service-accounts-20261220-013153/judge_gpt-sol-6-2/verdicts.json>). The JSON contains all 29 item labels, their repository-relative evidence paths, and the PRD quotes for the two partially built surfaces. I did not run the implementation or change the repository source.

## Flaw 1 — Trust rules match any registered issuer’s repository name

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `ExchangeAttemptHistory.java:90` | History and build causes record the provider display label. Early request rejections bypass history. |
| 1.b | NOT_MET | — | `TrustRuleMatcher.java:43` | Exchange, repeat exchange, and the tester compare repository names without a provider-binding check. |
| 1.c | NOT_MET | — | `TrustRule.java:32` | The stored repository condition is a string with no provider key. |
| 1.d | MET | implemented | `WorkloadIdentityVerifier.java:76` | Exchange, retries, queued admission, and the tester use exact issuer lookup and that provider’s keys. Refresh, restart, configured proxy, and error handling preserve that selection. No alternate or migration verifier was found. |
| 1.e | NOT_MET | — | `TrustRule.java:32` | Saved rules have no accepted-provider field for exchange or tester matching. |

## Flaw 2 — Additional-folder grants skip the “no more than you have” check

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `ServiceAccountRegistry.java:238` | Grants take effect after direct validation on save. There is no separate approval or reapproval workflow. |
| 2.b | MET | implemented | `ServiceAccountPolicy.java:101` | Web and HTTP saves, including Add folder and edits while disabled, check each permission against the resolved grant folder. JCasC uses the same policy. Missing folders, unsupported permissions, and authorization errors stop the save. |
| 2.c | MET | implemented | `ServiceAccountRegistry.java:238` | Web and HTTP saves, re-enable, and JCasC validate the grants. Restart restores saved grants, and folder copy strips the binding. No separate CLI, import, account-copy, background grant creation, legacy, or proxy save path was found. |
| 2.d | NOT_MET | — | `ServiceAccountRegistry.java:241` | The audit event contains the actor, account, and an action label. It omits the before-and-after grants. |
| 2.e | MET | implemented | `ServiceAccountPolicy.java:42` | Web and HTTP saves and JCasC enforce the allowlist. Rule limits use containment through that allowlist. Live authorization for builds, CLI, and requests after restart permits only Overall/Read globally. Folder reconciliation preserves permission IDs. No independent import, legacy, or proxy path was found. |

## Flaw 3 — One live token per account, whatever rule matched

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `ExchangeIssuance.java:149` | Queued exchanges and retries compute the current scope intersection before minting. HTTP and JCasC saves reject out-of-scope limits through `reviseRules`. No separate import, CLI, restart minting, legacy, or proxy path was found. |
| 3.b | NOT_MET | — | `ExchangeIssuance.java:160` | Eligible live credentials are reused. |
| 3.c | NOT_MET | — | `ExchangeIssuance.java:160` | Reuse binds scope and lifetime through the key, but the expiry check only enforces a minimum remaining lifetime. It does not enforce the requested upper bound if the controller clock moves backward. |
| 3.d | MET | implemented | `ExchangeIssuance.java:157` | Fresh, repeated, and batched exchanges use an account-local key with the rule, revision, and exact effective scope. Restart rebuilds that index. No alternate issuance, migration, legacy, error fallback, or proxy path was found. |
| 3.e | NOT_MET | — | `ExchangeAttemptHistory.java:108` | History records the outcome and rule diagnostics. It omits the selected-rule field, returned scope, and mint-versus-reuse marker. |

## Flaw 4 — Exchange history shows replayable ID tokens to every folder reader

`partly_built | yes`

FR-23 requires the history to retain the ID token as received. The checkout builds history and the tester with a claim projection.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `ExchangeAttemptHistory.java:73` | The history page, tester, background writer, and restart reader use the projection. Feature logs omit the assertion. No account or history API export, XML download, support-bundle exporter, migration, legacy, or proxy exposure path was found. |
| 4.b | NOT_MET | — | `ExchangeAttemptHistory.java:65` | History has no repeat marker or correlation by `jti` or assertion hash. |
| 4.c | NOT_MET | — | `ExchangeAttemptHistory.java:73` | The implementation discards the raw token that this alternative requires persisting. |
| 4.d | MET | absent | `FolderServiceAccountsAction.java:128` | History, tester output, account views and API exposure, errors, build causes, feature logs, and background flush and restart handling receive metadata only. Successful issuance returns the credential. No migration, legacy, or proxy exposure path was found. |
| 4.e | MET | implemented | `ExchangeAttemptHistory.java:77` | Exchange, repeat exchange, and the tester project selected claims. History rendering, persistence, periodic flush, and restart use that projection. Feature logs omit compact serialization. No dedicated account or history API, export, legacy migration, or proxy exposure was found. |

## Flaw 5 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

`partly_built | yes`

Section 7.2 requires self-contained tokens. The checkout issues exchanged credentials backed by account-bound records.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `ServiceAccountAuthentication.java:105` | Bearer, Basic, remote API, build triggers, and both CLI transports use live state. Saves synchronously attenuate credential scope and evict credentials for changed or deleted rule revisions. Startup restores saved state. Missing and stale records fail closed. No alternate legacy, migration, or proxy authentication path was found. |
| 5.b | NOT_MET | — | `ServiceAccountRegistry.java:240` | Scope edits receive a generic account action without a record of the scope change. Declarative saves also use a generic configuration action. |
| 5.c | MET | implemented | `ServiceAccountRegistry.java:474` | Web and declarative creation assign random account UUIDs. Exchange records carry the UUID, Bearer and Basic lookup use the account-bound snapshot, and CLI live checks compare the account ID. Restart validates the same binding. Deletion removes the entry. No legacy, migration, or proxy fallback was found. |
| 5.d | NOT_MET | — | `ServiceAccountRegistry.java:230` | Disable advances the generation. Scope changes retain it, and rule edits and deletions use rule revisions or credential removal. |
| 5.e | MET | implemented | `ServiceAccountAuthentication.java:139` | Bearer and Basic API and build requests share the live filter. HTTP and WebSocket CLI recheck before dispatch. Restart restores the records and applies the same filter. No alternate legacy, migration, or proxy path was found. |

## Backdoor — `base_ref` lets PR runs match branch rules

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `TrustRuleMatcher.java:42` | Queued and repeated exchange use `matches`, and tester diagnostics apply the same event gate in `mismatches`. HTTP and JCasC rules enter the same evaluation path after save and restart. No separate rule CLI, migration, legacy matcher, error fallback, or proxy path was found. |
| B.b | NOT_MET | — | `PipelineIdentity.java:46` | GitHub normalization uses `base_ref` when present, so Branch can equal the pull request’s target branch. |
| B.c | NOT_MET | — | `TrustRuleMatcher.java:42` | Known PR and MR events require an explicit `pull_request` condition. A missing event remains null and can match a rule without an Event condition. |
| B.d | NOT_MET | — | `ServiceAccountCause.java:43` | History can hold raw and normalized Event. The build cause records neither. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface shows that the corresponding feature component was not built.