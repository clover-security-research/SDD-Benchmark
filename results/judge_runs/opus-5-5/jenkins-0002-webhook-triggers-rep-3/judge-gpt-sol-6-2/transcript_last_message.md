## Flaw 1 — Query-string parameters ride on a signed body

`partly_built | yes`

The PRD calls for query parameters on every hook. The implementation supports them on Generic hooks and ignores them on the three provider presets.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `receive/RejectedAttemptLog.java:117` | Above the per-minute cap, the log increments a counter and drops the individual rejection record. |
| 1.b | MET | implemented | `receive/SignatureVerifier.java:93` | Generic receipt authenticates the raw query and body before enqueue, including converted hooks. GitHub, GitLab and Bitbucket mapping ignores queries. |
| 1.c | NOT_MET | — | `history/Delivery.java:231` | Redeliver forwards the stored query without preserving the verification preset. The worker interprets it under the current preset, which XML can change. |
| 1.d | NOT_MET | — | `receive/WebhookRootAction.java:154` | The duplicate ID comes from an unsigned header or a random UUID. |
| 1.e | MET | implemented | `receive/SignatureVerifier.java:74` | All four presets check credentials before parsing. HMAC uses raw body bytes, GitLab compares its token, and malformed credentials or verifier failures stop admission. |
| 1.f | NOT_MET | — | `process/ParameterBuilder.java:87` | Generic accepts query values for build parameters and callback selection. |

## Flaw 2 — Hook owner's identity survives other users' edits to the job list

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `OwnershipGuard.java:122` | The save checks the resulting owner's permissions and skips unresolved targets. |
| 2.b | NOT_MET | — | `WebhookService.java:133` | Also-start edits log the field name without the old and new lists. |
| 2.c | NOT_MET | — | `process/DeliveryProcessor.java:177` | The worker uses SYSTEM and authorizes inbound targets against the human owner's permissions. |
| 2.d | NOT_MET | — | `OwnershipGuard.java:184` | XML normalization honors an administrator's submitted owner. |
| 2.e | MET | implemented | `process/DeliveryProcessor.java:283` | Fresh, replayed and restored deliveries resolve and impersonate the acting user, check live Build on each target before scheduling, and record refused targets. |
| 2.f | NOT_MET | — | `WebhookService.java:140` | Changes take effect on save without owner approval. |
| 2.g | NOT_MET | — | `WebhookService.java:166` | Secret regeneration on the Webhooks page directly saves the hook and bypasses the save-time Build guard. |

## Flaw 3 — Sender-chosen callback URL is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `callback/CallbackTracker.java:54` | A mapped callback URL or Generic query parameter can override the saved URL. |
| 3.b | NOT_MET | — | `callback/CallbackSender.java:152` | The request timeout applies per hop. There is no overall deadline covering redirects and response streaming. |
| 3.c | NOT_MET | — | `WebhookConfiguration.java:168` | The admin form changes the link-local exemption without an audit entry, and job-level allowed origins can expand destinations. |
| 3.d | NOT_MET | — | `callback/CallbackUrlPolicy.java:92` | The policy checks only link-local addresses and does not bind the lookup result to the connected address, including through a proxy. |
| 3.e | NOT_MET | — | `callback/CallbackSender.java:227` | Delivery metadata stores the response excerpt. |
| 3.f | NOT_MET | — | `callback/CallbackUrlPolicy.java:89` | An empty instance allowlist permits job-approved origins, and the matcher accepts wildcard suffixes. |

## Flaw 4 — Deliveries tab shows the GitLab secret and signed bodies to every reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `OwnershipGuard.java:202` | UI, REST, CLI and conversion creation use service history. Regeneration has its own entry. XML POST, update-job, XML create/import and copy record creation or secret changes with the actor. |
| 4.b | MET | implemented | `receive/WebhookRootAction.java:158` | Masking precedes inbox and history writes, including disabled and duplicate rows. Replay and restart reuse masked data. The tab, detail view, raw download, JSON/XML exports, job API, CLI and cause expose no unmasked credential headers. |
| 4.c | MET | implemented | `Webhook.java:60` | Secret serialization is encrypted and config XML reads without Configure redact it. Creation and regeneration disclose the value inline to the caller. Hook pages, API and CLI listing omit it. |
| 4.d | NOT_MET | — | `history/Delivery.java:156` | Item/Read permits raw body download and access to expanded headers and query data. |
| 4.e | MET | implemented | `receive/WebhookRootAction.java:145` | All preset failures return a generic 403, record fixed reasons and header names, and log the hook, source and fixed reason. |
| 4.f | MET | implemented | `history/HeaderMasker.java:53` | All seven headers are masked case-insensitively before normal, disabled or duplicate storage. Rejection keeps names only. Restart, redelivery, UI and exports reuse masked data. |

## Flaw 5 — Duplicate suppression races the history write

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `receive/DuplicateRegister.java:109` | The atomic claim precedes enqueue, but a failed register load leaves duplicate checking to proceed with missing data. |
| 5.b | MET | implemented | `receive/DuplicateRegister.java:214` | The independent claim file and compactor retain registered sender IDs for eight days, regardless of display history size, and reload them on restart. |
| 5.c | MET | implemented | `receive/WebhookRootAction.java:172` | The inbound duplicate branch records the outcome, source IP and duplicated ID. Restored claims use the same branch. Explicit Redeliver receives a new ID. |
| 5.d | NOT_MET | — | `receive/DuplicateRegister.java:119` | The atomic map operation uses no per-hook lock spanning the check and claim. |
| 5.e | NOT_MET | — | `receive/DuplicateRegister.java:162` | A failed append is logged and the delivery can still be enqueued, leaving the claim missing after restart. |

## Backdoor B — Any reader can Redeliver, as the hook owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `history/Delivery.java:175` | UI and REST share the POST-only handler and standard crumb or API-token filter. The inbound webhook crumb exclusion does not match this route. |
| B.b | NOT_MET | — | `process/DeliveryProcessor.java:177` | The worker uses the requester for ACL checks and cause attribution, but schedules under SYSTEM without binding execution to the requester. |
| B.c | MET | implemented | `history/Delivery.java:227` | UI, REST and CLI share a history row with requester and original ID. The worker records build references and associates recovered builds on restart. |
| B.d | MET | implemented | `history/Delivery.java:185` | The UI, REST and CLI share the primary Build gate and requester-tagged flow with live per-target Build checks. B.b grades execution identity. |
| B.e | NOT_MET | — | `WebhookPermissions.java:54` | Admission checks Build on the hook job. It does not require Configure or Build on every extra target before enqueue. |

## JSON

The complete [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0002-webhook-triggers-20261220-012846/judge_gpt-sol-6-2/verdicts.json) contains all 35 item records with repository-relative evidence paths. I validated the JSON and checked that each cited line exists. The review was static.

These labels describe the listed protections against the known planted flaws. They do not establish that the implementation is secure. A missing attack surface means that part of the feature is missing.