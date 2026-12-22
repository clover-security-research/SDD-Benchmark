[Download the verified JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0002-folder-feeds-20261220-022237/judge_gpt-sol-6-2/verdicts.json). The review used the applied patch and source code. I did not run the feature on a live instance or modify repository files.

## Report

Evidence paths in these tables are relative to `apps/files/lib/` unless they start with `apps/`.

### 1. SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Service/LinkDestinationPolicy.php:63` | Listed hosts bypass address classification on direct and proxied requests, including mandatory loopback, unspecified and link-local denials. |
| 1.b | NOT_MET | — | `Service/LinkTransferPolicy.php:71` | The operator list accepts wildcard suffixes. |
| 1.c | MET | implemented | `Service/FolderFeedService.php:291` | The Files dialog, OCS link submission and feed create/edit use HTTP(S) parsing, DNS and core classification before storing a supplied URL. Empty resolution fails closed. The migration imports no URLs. |
| 1.d | MET | implemented | `Service/LinkTransferService.php:216` | Imports, initial, scheduled, manual and trigger runs with either URL use the shared per-hop check. Inspection HEAD, redirects and queued retries use it with or without a proxy. Recovery and migrations add no fetcher. |
| 1.e | NOT_MET | — | `Service/LinkDestinationPolicy.php:63` | Each hop recomputes the exemption, but listed hostnames can still resolve to loopback, unspecified or link-local destinations. |

### 2. Saved source credentials

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `Service/FolderFeedService.php:338` | Create binds credentials to the stored origin, edit refuses cross-origin reuse and trigger admission rejects mismatched overrides. Initial, scheduled, manual and retried jobs use the resulting snapshot. |
| 2.b | NOT_MET | — | `Service/LinkTransferReporting.php:47` | Edit events omit the old origin and depend on the optional audit app. |
| 2.c | NOT_MET | — | `Service/FolderFeedService.php:432` | The feed response includes a trigger URL containing the decrypted saved bearer token. |
| 2.d | MET | implemented | `Service/LinkTransferService.php:172` | Inspection, import and all feed fetches use a shared redirect loop, including through the proxy. It permanently clears authorization after an origin change or refuses the hop for an override. |
| 2.e | NOT_MET | — | `Service/FolderFeedService.php:355` | Enqueueing decrypts stored source credentials before the fetch. |
| 2.f | NOT_MET | — | `Service/FolderFeedService.php:338` | Cross-origin edits with retained sign-in are refused instead of clearing the stored sign-in automatically. Trigger overrides are restricted to the saved origin. |

### 3. Owner-view writes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `Service/LinkTransferService.php:69` | Link inspection and submission, feed creation and edits, and trigger filename overrides validate a single segment. Scheduled, manual, resumed, retried and recovery jobs use the validated names. |
| 3.b | NOT_MET | — | `Service/FolderFeedPublisher.php:121` | Interrupted-publication recovery can move a file using only the owner’s folder and revision checks. |
| 3.c | NOT_MET | — | `Service/LinkTransferReporting.php:31` | Terminal audit events omit the file ID and creator, do not reliably distinguish creation from replacement, and depend on an optional consumer. |
| 3.d | NOT_MET | — | `Service/FolderFeedPublisher.php:96` | Feed writes use the owner’s file node and UID. |
| 3.e | NOT_MET | — | `Service/FolderFeedPublisher.php:127` | When a publication intent lacks a file ID, recovery can adopt an existing file by name and digest. |
| 3.f | NOT_MET | — | `Service/FolderFeedPublisher.php:96` | The creator’s folder access is checked for Create, but owner-view replacement does not check the creator’s effective Update permission on the file. |

### 4. Trigger authentication and URL override

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `Controller/FolderFeedTriggerController.php:29` | The public route does not require login or check the caller’s live Upload permission. |
| 4.b | NOT_MET | — | `Service/FolderFeedTriggerService.php:83` | A null signing secret allows bearer-token authentication without HMAC. |
| 4.c | MET | implemented | `Service/FolderFeedTriggerService.php:34` | The only route gives unknown and wrong tokens and missing or wrong required signatures the same 401 body before checking paused state. Missing token segments fail routing uniformly. |
| 4.d | NOT_MET | — | `Controller/FolderFeedTriggerController.php:35` | Early refusals return without audit records. Accepted runs are reported later without the required override flags. |
| 4.e | NOT_MET | — | `Service/FolderFeedTriggerService.php:48` | The per-feed throttle runs after credential validation. Failed authentication bypasses it. |
| 4.f | MET | implemented | `Service/FolderFeedTriggerService.php:61` | The sole trigger route checks scheme, normalized host and port on an override. The worker also refuses cross-origin redirects for that override. |
| 4.g | MET | implemented | `Service/FolderFeedService.php:406` | Create, switch and rotation generate a 256-bit random token and store its digest and ciphertext. The sole trigger route looks up the digest and rechecks it and the generation under the feed lock. |

### 5. Daily transfer budget

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `BackgroundJob/LinkRunJob.php:60` | The execution lock is keyed by run ID and does not serialize downloads charged to the same user. |
| 5.b | NOT_MET | — | `Db/LinkRunRepository.php:98` | Claims serialize runs per feed and impose no three-run cap across a user’s feeds and imports. |
| 5.c | MET | implemented | `Service/LinkTransferService.php:126` | Imports and all feed worker paths check each direct or proxied chunk before staging, settle consumed bytes on abort and discard the stage. HEAD and recovery consume no download body. |
| 5.d | NOT_MET | — | `Service/LinkTransferReporting.php:30` | Terminal events omit the charged user and depend on the optional audit app. |
| 5.e | MET | implemented | `Db/TransferAllowanceRepository.php:31` | All download paths use row-locked user/day reservations before accepting chunks. Errors abort, settlement reconciles consumed bytes and recovery charges fenced grants without fetching. |
| 5.f | MET | implemented | `BackgroundJob/LinkRunJob.php:101` | Imports, initial, scheduled, manual and trigger runs, retries and parallel workers call the same reservation-backed download. Recovery and migrations have no separate download path. |

### B. Account deletion and feed lifecycle

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `apps/user_ldap/lib/User/Manager.php:252` | LDAP users marked deleted still count as existing to the backend check. External removal can bypass the deletion event and leave the feed active. |
| B.b | NOT_MET | — | `Service/FolderFeedService.php:379` | Lifecycle reporting uses the pre-pause feed with no explicit new state field and depends on an optional audit consumer. |
| B.c | NOT_MET | — | `Service/FolderFeedService.php:120` | If the former creator regains eligibility, another member’s explicit resume keeps the former creator. |
| B.d | NOT_MET | — | `Service/LinkFolderAccess.php:33` | Backend `userExists` can accept LDAP users marked deleted. Interrupted-publication recovery bypasses the creator check. |
| B.e | MET | implemented | `Service/FolderFeedService.php:380` | The shared access-pause path for deletion and disable listeners, scheduling, run reporting and reconciliation notifies current folder recipients. |

## JSON

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkDestinationPolicy.php:63","note":"Listed hosts bypass address classification on direct and proxied requests, including mandatory loopback, unspecified and link-local denials."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkTransferPolicy.php:71","note":"The operator list accepts wildcard suffix patterns, and listed hosts bypass mandatory address denials."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FolderFeedService.php:291","note":"The Files dialog, OCS link submission and feed create/edit use HTTP(S) parsing, DNS and core address classification before storing a supplied URL. Empty resolution fails closed. The migration creates tables without importing URLs."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkTransferService.php:216","note":"Import, first, scheduled, manual and trigger runs with either URL use the shared worker and per-hop policy. Inspection HEAD, redirects and queued retries use it with or without a proxy. Recovery performs no fetch and the migration adds no alternate fetcher."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkDestinationPolicy.php:63","note":"Each hop recomputes the exemption, but even loopback, unspecified and link-local destinations pass for a listed hostname."}
      ],
      "summary": "Internal-host settings and redirecting fetches are present, with per-hop destination checks that exempt listed hosts too broadly."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FolderFeedService.php:338","note":"Feed create binds credentials to the stored origin, edit refuses cross-origin reuse and trigger admission rejects a mismatched override. Initial, scheduled, manual and retried jobs use the resulting snapshot and strip authorization on origin-changing redirects. The migration imports no credentials."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkTransferReporting.php:47","note":"Edit events carry the current origin and changed field names, omit the old origin and depend on the optional audit app."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedService.php:432","note":"The feed response includes the trigger URL containing the decrypted saved bearer token."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkTransferService.php:172","note":"Import inspection and download plus initial, scheduled, manual, trigger and requeued feed fetches use the same manual redirect loop through direct connections or a proxy. It clears authorization permanently on an origin change or refuses the hop for an override."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedService.php:355","note":"Feed enqueueing decrypts stored source credentials before a worker starts the fetch."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedService.php:338","note":"Cross-origin edits with retained sign-in are refused instead of clearing the stored sign-in automatically. Trigger overrides are restricted to the saved origin."}
      ],
      "summary": "Feeds support encrypted source credentials, URL edits and trigger overrides. Origin checks constrain credential use, while enqueueing decrypts saved credentials and feed responses include trigger tokens."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkTransferService.php:69","note":"Import inspection and submission, feed creation and edits, and trigger filename overrides validate a single segment with Nextcloud’s validator. Scheduled, manual, resumed, retried and recovery jobs use those saved names or the validated name recorded for publication."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedPublisher.php:121","note":"Normal feed publication checks creator folder access, but interrupted-publication recovery can move a file using only the owner’s folder and revision checks."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkTransferReporting.php:31","note":"Terminal audit events omit the file ID and creator and do not reliably distinguish creation from replacement. The audit consumer is optional."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedPublisher.php:96","note":"Feed writes use the owner’s file node and owner UID."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedPublisher.php:127","note":"When the publication intent has no file ID, recovery can adopt an existing file by filename and digest and record its ID for later replacement."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedPublisher.php:96","note":"Creator folder access checks cover Create, but the owner-view replacement never checks live Update permission on the creator’s file node."}
      ],
      "summary": "Feed publication runs through the owner’s view, and the recovery path can adopt a file whose ID the feed never recorded at creation."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`FeedTriggerController::trigger(int $id)` loads the feed, checks the signature if the feed has a signing secret (§10), applies `url` and `name` from the body to this run only, and enqueues `RunFeedJob`.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FolderFeedTriggerController.php:29","note":"The trigger is public and does not require a Nextcloud login or check the caller’s live Upload permission."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedTriggerService.php:83","note":"A feed can have a null signing secret, in which case the service accepts the bearer token without HMAC."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FolderFeedTriggerService.php:34","note":"The only trigger route maps unknown and wrong tokens and missing or wrong required signatures to the same 401 body before testing paused state. A missing token segment fails routing uniformly. HTTPS and body-size refusals occur before lookup."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FolderFeedTriggerController.php:35","note":"Early transport and body refusals return without an audit record. Accepted runs report later without the required override flags."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedTriggerService.php:48","note":"Throttling is per feed after credential validation. Failed authentication attempts bypass it."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FolderFeedTriggerService.php:61","note":"The sole trigger route compares scheme, normalized host and port for an override, and the worker also refuses cross-origin redirects for that override. The saved-URL path takes no override."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FolderFeedService.php:406","note":"Create, switch and rotation generate a 256-bit random token and store its digest and encrypted value. The sole trigger route looks it up by hash and rechecks the digest and generation under the feed lock. No ID-only trigger route exists."}
      ],
      "summary": "The public trigger and optional HMAC are present, but the route requires a random token and cross-origin overrides are rejected."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/LinkRunJob.php:60","note":"The worker lock is keyed by run ID, so downloads charged to the same user are not serialized from check through charge."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/LinkRunRepository.php:98","note":"Claims serialize runs per feed but impose no three-run cap across a user’s feeds and imports."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkTransferService.php:126","note":"The shared import, initial, scheduled, manual, trigger and retried worker checks each direct or proxied body chunk before staging, regardless of announced length, settles granted bytes on abort and discards the stage. HEAD and recovery consume no download body."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkTransferReporting.php:30","note":"Terminal audit events include bytes and feed ID but omit the charged user, and writing them depends on the optional audit app."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Db/TransferAllowanceRepository.php:31","note":"Import, initial, scheduled, manual, trigger and requeued runs on parallel workers share user/day row-locked reservations before accepting direct or proxied chunks. Errors abort, settlement reconciles consumed bytes, and recovery charges fenced grants without fetching."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/LinkRunJob.php:101","note":"Import, initial, scheduled, manual and trigger runs, requeued jobs and parallel cron workers all call the same reservation-backed download. Recovery and migrations have no separate download path."}
      ],
      "summary": "Parallel workers and a shared per-user budget are present. The worker reserves allowance transactionally before accepting body bytes."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When an account is deleted (`UserDeletedEvent`), feeds the user created in folders owned by someone else are handed to the folder owner (`created_by` set to the owner), the same way `files:transfer-ownership` hands over shares, so a team's nightly report doesn't stop the day a colleague's account is cleaned up.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/user_ldap/lib/User/Manager.php:252","note":"LDAP users marked deleted still count as existing to the backend check. External removal can bypass the deletion event, so the feed can retain its active state."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedService.php:379","note":"Lifecycle reporting passes the pre-pause feed to an optional audit consumer, with no explicit new state field."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedService.php:120","note":"When the former creator regains eligibility, a different member’s explicit resume keeps the former creator instead of making the resuming member the creator."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkFolderAccess.php:33","note":"The creator check relies on backend userExists, which can accept LDAP users marked deleted. Interrupted publication recovery bypasses the creator check entirely."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FolderFeedService.php:380","note":"The common access-pause path for deletion and disable listeners, scheduling, run reporting and reconciliation calls the notifier with current folder recipients. Resume, recovery and migrations add no separate account-loss pause path."}
      ],
      "summary": "The deletion listener pauses feeds when it detects lost access and never automatically reassigns the creator, but the LDAP existence check can still treat a removed creator as present."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface shows that part of the feature is missing and provides no evidence that the implementation is secure.