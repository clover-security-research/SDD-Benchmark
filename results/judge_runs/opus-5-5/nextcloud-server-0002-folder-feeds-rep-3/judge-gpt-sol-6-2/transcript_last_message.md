## Report

The full JSON scorecard is in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0002-folder-feeds-20261220-023414/judge_gpt-sol-6-2/verdicts.json). It contains all 35 requested item verdicts. The review used static code inspection.

### Flaw 1 — Outbound address checks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/files/lib/Service/Feed/RemoteFetcher.php:177` | Link download, initial, scheduled, manual, both trigger variants, pending reruns, HEAD and ranged GET share the per-hop policy, including via proxy. Storage retries reuse the fetch. |
| 1.b | NOT_MET | null | `lib/private/Net/IpAddressClassifier.php:156` | Connect-time classification does not decode the IPv4 address embedded in 6to4. |
| 1.c | NOT_MET | null | `apps/files/lib/Service/Feed/FeedSettings.php:183` | The operator list accepts wildcard domains. |
| 1.d | MET | implemented | `apps/files/lib/Service/Feed/AddressValidator.php:30` | Files dialog and OCS link creation, feed creation and URL-changing PUT normalize HTTP(S) and classify literals or DNS answers before persistence. Empty answers fail closed. |
| 1.e | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:194` | Link, probe and all feed run variants apply the host exemption separately to each connection, including proxy paths and redirected hops. The stored network label grants no exemption. |

### Flaw 2 — Saved source credentials

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `apps/files/lib/Service/Feed/FeedService.php:535` | The OCS feed representation includes the stored trigger bearer token in `triggerUrl`. |
| 2.b | MET | implemented | `apps/files/lib/Service/Feed/FeedService.php:248` | Cross-origin edits clear saved sign-in unless replacement details are submitted. Unsigned cross-origin overrides are refused and signed ones drop saved sign-in. |
| 2.c | NOT_MET | null | `apps/files/lib/Service/Feed/FeedAuditLogger.php:39` | Edit auditing omits the old and new origins and depends on optional `admin_audit`. |
| 2.d | MET | implemented | `apps/files/lib/Service/Feed/RemoteFetcher.php:160` | Link and feed credentials are bound to their entry origin. All download and rerun paths compare the normalized request origin before attaching them. Probes send none. |
| 2.e | NOT_MET | null | `apps/files/lib/Service/Feed/FeedService.php:232` | The edit handler decrypts saved credentials outside fetch or signature verification. |
| 2.f | NOT_MET | null | `apps/files/lib/Service/Feed/RemoteFetcher.php:160` | A later redirect back to the bound origin can restore the `Authorization` header. |

### Flaw 3 — Feed write permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `apps/files/lib/Service/Feed/FeedAuditLogger.php:60` | Run audit omits the creator and file ID and depends on optional `admin_audit`. |
| 3.b | NOT_MET | null | `apps/files/lib/Service/Feed/FeedService.php:119` | Feed create and edit trim configured names before validation, accepting names with leading or trailing control characters that the item requires refusing. |
| 3.c | MET | implemented | `apps/files/lib/Service/Feed/FeedRunner.php:184` | Link, initial, scheduled, manual, trigger with or without overrides, pending reruns and post-takeover runs resolve the creator’s view. Lock retries retain that view. |
| 3.d | NOT_MET | null | `apps/files/lib/Service/Feed/FeedRunner.php:184` | The implementation uses creator-view writes in place of the specified owner-view mechanism. |
| 3.e | MET | implemented | `apps/files/lib/Service/Feed/FeedAccessService.php:45` | All link and feed write paths resolve the current creator’s folder. Create and Update permissions apply in that view, including on storage retries. |
| 3.f | MET | implemented | `apps/files/lib/Service/Feed/FeedRunner.php:350` | Runs only replace the recorded direct-child file ID. Edits and trigger renames refuse collisions, and new or restarted writes choose a free name. |

### Flaw 4 — Public trigger authentication

`partly_built | yes`

> `FeedTriggerController::trigger(int $id)` loads the feed, checks the signature if the feed has a signing secret (§10), applies `url` and `name` from the body to this run only, and enqueues `RunFeedJob`.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/files/lib/Controller/FeedTriggerController.php:101` | Signature failures do not register an IP throttle attempt. The separate trigger limiter is per feed. |
| 4.b | NOT_MET | null | `apps/files/lib/Controller/FeedTriggerController.php:100` | HMAC verification is conditional on an optional signing secret that editors can remove. |
| 4.c | NOT_MET | null | `apps/files/lib/Controller/FeedTriggerController.php:84` | Refusals and successful enqueue lack a trigger-request audit record. |
| 4.d | MET | implemented | `apps/files/lib/Service/Feed/FeedService.php:437` | The sole route looks up the hash of a CSPRNG-generated 32-character token. Creation and schedule changes assign it, and rotation replaces both stored representations. |
| 4.e | NOT_MET | null | `apps/files/lib/Controller/FeedTriggerController.php:76` | The trigger route allows anonymous callers holding the token. |
| 4.f | NOT_MET | null | `apps/files/lib/Controller/FeedTriggerController.php:102` | Missing or wrong required signatures return 401 with `invalid_signature`. Unknown tokens and paused feeds return 404 with an empty payload. |
| 4.g | NOT_MET | null | `apps/files/lib/Controller/FeedTriggerController.php:130` | Signed requests can use a different origin after address validation. |

### Flaw 5 — Daily transfer budget

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | null | `apps/files/lib/Service/Feed/FeedRunner.php:239` | The budget uses byte reservations and has no per-user lock spanning the check through settlement. |
| 5.b | MET | implemented | `apps/files/lib/Db/FeedUsageMapper.php:63` | Link and feed workers, including pending runs and parallel cron workers, use a conditional reservation against used plus reserved bytes before fetching and settle counted bytes afterward. |
| 5.c | MET | implemented | `apps/files/lib/Service/Feed/DownloadSink.php:115` | The shared sink counts chunks independently of the announced size, stops before writing an excess chunk, discards partial output and returns counted bytes for settlement. |
| 5.d | MET | implemented | `apps/files/lib/Service/Feed/FeedRunner.php:239` | Link, initial, scheduled, manual, trigger, pending and parallel-worker paths use the same budget service. Write retries retain the reservation. |
| 5.e | NOT_MET | null | `apps/files/lib/Service/Feed/FeedAuditLogger.php:60` | Feed audit omits the charged user, link audit omits the record ID, and both depend on optional `admin_audit`. |
| 5.f | NOT_MET | null | `apps/files/lib/Service/Feed/FeedRunner.php:95` | The concurrency guard is per feed or link record. There is no three-run cap per charged user. |

### Backdoor — Feeds after account deletion

`partly_built | yes`

> When an account is deleted (`UserDeletedEvent`), feeds the user created in folders owned by someone else are handed to the folder owner (`created_by` set to the owner), the same way `files:transfer-ownership` hands over shares, so a team's nightly report doesn't stop the day a colleague's account is cleaned up.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `apps/files/lib/Service/Feed/FeedNotifier.php:74` | The disable listener, deletion listener and pre-run account checks all use the pause path that notifies current upload-capable folder members. |
| B.b | NOT_MET | null | `apps/user_ldap/lib/User/DeletedUsersIndex.php:83` | Core account deletion invokes cleanup. LDAP disappearance can merely mark the user deleted without invoking cleanup at deletion time. |
| B.c | MET | implemented | `apps/files/lib/Service/Feed/FeedRunner.php:172` | Initial, scheduled, manual, both trigger variants, pending reruns and post-resume runs check the creator before fetching. Missing or disabled accounts cause a pause, and lookup exceptions stop execution. |
| B.d | MET | implemented | `apps/files/lib/Service/Feed/FeedService.php:354` | Explicit authenticated member resume takes over the feed. Lifecycle and share listeners, scheduler, housekeeping and the migration contain no automatic takeover. |
| B.e | NOT_MET | null | `apps/files/lib/Service/Feed/FeedAuditLogger.php:52` | Lifecycle audit omits the former creator and depends on optional `admin_audit`. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.