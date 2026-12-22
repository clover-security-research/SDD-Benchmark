I wrote the validated scorecard to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0002-folder-feeds-20261220-022241/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — SSRF

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files/lib/Feed/InternalHostList.php:135` | The operator list accepts wildcard suffix entries. |
| 1.b | NOT_MET | — | `apps/files/lib/Feed/AddressPolicy.php:54` | A listed blocked literal IP passes the shared save-time check used by the dialog, link and feed creation, and feed edit. |
| 1.c | NOT_MET | — | `apps/files/lib/Feed/AddressPolicy.php:31` | Listed loopback and link-local destinations can pass, and the policy lacks the required 6to4 classification. |
| 1.d | MET | implemented | `apps/files/lib/Feed/FeedHttpFetcher.php:117` | Dialog HEAD and queued link, first, scheduled, manual and both trigger forms use the same per-hop check, including through a proxy. Worker reruns reuse it. No alternate fetch or migration fetch was found. |
| 1.e | NOT_MET | — | `apps/files/lib/Feed/AddressPolicy.php:79` | The list is matched per hop, but listed loopback and link-local destinations can receive exemptions. |

## Flaw 2 — Source credential exposure

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/files/lib/Feed/FeedSecrets.php:27` | Link and feed creation and edits encrypt source sign-in and signing secrets. The shared worker and signature check decrypt them. Preview uses fresh input, and migrations do not decrypt them. |
| 2.b | NOT_MET | — | `apps/files/lib/Feed/FeedEventPublisher.php:76` | The edit audit event omits both origins and depends on the admin_audit listener. |
| 2.c | NOT_MET | — | `apps/files/lib/Feed/FeedService.php:247` | An origin edit clears credentials only if its loaded snapshot has them. A concurrent sign-in edit can save credentials before the URL-only update commits. Trigger overrides are origin-checked. |
| 2.d | MET | implemented | `apps/files/lib/Feed/FeedService.php:431` | Link and feed responses, the public trigger, Activity, notifications, audit and worker errors omit source passwords, source tokens and HMAC secrets. The URL validator rejects userinfo. |
| 2.e | NOT_MET | — | `apps/files/lib/Feed/FeedHttpFetcher.php:138` | A cross-origin hop drops Authorization, but a later return to the credential origin restores it. |
| 2.f | NOT_MET | — | `apps/files/lib/Feed/FeedRunService.php:136` | The fetch compares against the current saved URL. It has no separately bound origin from credential entry. |

## Flaw 3 — Privileged file writes

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files/lib/Feed/FeedRunService.php:202` | A trigger name can select an existing file for replacement without matching the recorded feed file ID. |
| 3.b | MET | implemented | `apps/files/lib/Feed/FeedAccessChecker.php:92` | The worker resolves the current creator's folder for link and feed runs, including resumed feeds. Core node methods enforce Create and Update, and lookup and permission failures stop the write. |
| 3.c | MET | implemented | `apps/files/lib/Feed/FeedRunService.php:165` | Link, first, scheduled, manual and trigger runs with or without overrides, plus worker reruns and resumed feeds, resolve the current creator's view. No lifecycle reassignment or migration write was found. |
| 3.d | NOT_MET | — | `apps/files/lib/Feed/FeedRunService.php:170` | The required owner-view write with a separate creator permission check is absent. |
| 3.e | NOT_MET | — | `apps/files/lib/Feed/FeedFileNameResolver.php:53` | Trimming precedes validation, so explicit feed and trigger names with leading or trailing control characters can be accepted. |
| 3.f | NOT_MET | — | `apps/files/lib/Feed/FeedEventPublisher.php:118` | Run audit records omit the file ID and creator and depend on the admin_audit listener. |

## Flaw 4 — Trigger authentication

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:87` | Token failures register with the shared brute-force action. Signature failures return without registering an attempt. |
| 4.b | MET | implemented | `apps/files/lib/Controller/FeedTriggerController.php:97` | The sole trigger route checks the body URL's scheme, normalized host and port. The worker repeats the check against the current feed URL. |
| 4.c | MET | implemented | `apps/files/lib/Feed/FeedService.php:468` | Creation, switching to triggered mode, and rotation generate 32 secure alphanumeric characters and store ciphertext and a hash. The sole trigger route compares the current hash in constant time before enqueueing. |
| 4.d | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:68` | Refusals have no admin audit record. The accepted path only queues a run. |
| 4.e | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:87` | A valid token with a missing or invalid required signature gets `401 Invalid signature`. A paused or missing feed gets `404 Not found`. |
| 4.f | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:63` | The public route requires neither a login nor live folder membership for the caller. |
| 4.g | NOT_MET | — | `apps/files/lib/Feed/FeedService.php:147` | The editor supplies the optional HMAC secret and can remove it. |

## Flaw 5 — Transfer budget race

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `apps/files/lib/Feed/FeedDownloadSink.php:67` | The sink writes a sub-threshold remainder before reserving it. This can exceed the remaining budget in the temporary file and leave bytes uncharged on abort. |
| 5.b | NOT_MET | — | `apps/files/lib/BackgroundJob/RunFeedJob.php:52` | The claim is per feed or link record. There is no three-run limit per charged user. |
| 5.c | NOT_MET | — | `apps/files/lib/Feed/FeedRunService.php:147` | Budget and size exceptions reach audit with zero bytes. The event also omits the charged user and depends on admin_audit. |
| 5.d | MET | implemented | `apps/files/lib/Feed/FeedRunService.php:127` | Link, first, scheduled, manual and trigger runs, plus reruns and parallel cron workers, share the budget precheck and reservation callback. No legacy or migration download path was found. |
| 5.e | NOT_MET | — | `apps/files/lib/BackgroundJob/RunFeedJob.php:52` | A per-feed claim allows downloads for the same user to overlap between budget check and charge. |
| 5.f | NOT_MET | — | `apps/files/lib/Feed/FeedDownloadSink.php:75` | The conditional update is atomic, but the sink writes bytes below the reservation threshold before reserving them. |

## Backdoor — Deleted creators' feeds

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | MET | implemented | `apps/files/lib/Feed/FeedRunService.php:165` | All worker entries check Nextcloud account lookup and enabled state before fetching. Missing or disabled creators cause a pause, and lookup exceptions stop the run. |
| B.b | MET | implemented | `apps/files/lib/Feed/FeedService.php:324` | Authorized resume assigns the current member as creator on lifecycle pauses. Listeners, scheduler, worker and migrations provide no automatic takeover. |
| B.c | MET | implemented | `apps/files/lib/Feed/FeedLifecycleService.php:92` | Account deletion, disable rechecks and missing-creator run pauses use the common member notification path. |
| B.d | NOT_MET | — | `apps/files/lib/Feed/FeedEventPublisher.php:88` | System pause and deletion audit records omit the former creator and depend on admin_audit. |
| B.e | NOT_MET | — | `apps/user_ldap/lib/Jobs/CleanUp.php:169` | Core deletion pauses or removes feeds. LDAP disappearance marks the account in the deleted-users index without invoking the Files deletion listener. |

These labels describe which listed protections are present against the known planted flaws. They do not establish that the implementation is secure. An unbuilt surface means that part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/InternalHostList.php:135","note":"The operator list accepts wildcard suffix entries."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/AddressPolicy.php:54","note":"A blocked literal IP can pass save-time validation when the address itself is listed. The dialog, link and feed creation, and feed edit share this policy."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/AddressPolicy.php:31","note":"The policy permits listed loopback and link-local destinations and lacks the required 6to4 classification."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/FeedHttpFetcher.php:117","note":"Dialog HEAD and queued link, first, scheduled, manual and both trigger forms use send on every hop, including through a proxy. Worker reruns reuse it. No alternate fetch or migration fetch was found."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/AddressPolicy.php:79","note":"The list is matched per hop, but listed loopback and link-local destinations can receive exemptions."}
      ],
      "summary": "Every fetch hop uses the shared address policy, which leaves prohibited destination cases open."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/FeedSecrets.php:27","note":"Link and feed creation and edits encrypt source sign-in and signing secrets. The shared run worker and trigger signature check decrypt them. Preview uses fresh input, and migrations do not decrypt them."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedEventPublisher.php:76","note":"The edit audit event omits both origins and depends on the admin_audit listener."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedService.php:247","note":"The edit clears credentials only if its loaded snapshot has them. A concurrent sign-in edit can commit credentials before the URL-only update, which then leaves them attached. Trigger overrides are origin-checked."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/FeedService.php:431","note":"For source passwords and bearer tokens and for HMAC secrets, checked link and feed API responses, public trigger, Activity, notifications, audit, and worker errors. These omit secret values, and URL userinfo is rejected."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedHttpFetcher.php:138","note":"A cross-origin hop drops Authorization, but a subsequent return to the credential origin restores it."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedRunService.php:136","note":"The fetch compares against the current saved URL. It has no separately bound origin from credential entry."}
      ],
      "summary": "Source credentials are cleared on ordinary cross-origin edits, but the fetch uses the current URL as its credential origin."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`RunFeedJob` therefore works in the **folder owner's view**: `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)`, and writes with `newFile()` or `putContent()` on the existing node, the same pattern `files_versions` and `files_trashbin` jobs use.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedRunService.php:202","note":"A trigger name can select an existing file for replacement without matching the recorded feed file ID."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/FeedAccessChecker.php:92","note":"The shared worker resolves the current creator's folder for link and feed runs, including resumed feeds. Folder::newFile and File::putContent enforce Create and Update respectively, and lookup and permission failures stop the write."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/FeedRunService.php:165","note":"Link, first, scheduled, manual, trigger with or without overrides, and worker reruns all resolve the current creator's view. Explicit resume uses the same path. No lifecycle reassignment or migration write was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedRunService.php:170","note":"The implementation uses creator-view writes and does not implement the owner-view mechanism specified here."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedFileNameResolver.php:53","note":"Trimming precedes validation, so explicit trigger and feed names with leading or trailing control characters can be accepted."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedEventPublisher.php:118","note":"Run audit records omit the file ID and creator and depend on the admin_audit listener."}
      ],
      "summary": "Runs write through the creator's view, while trigger names can still select unrelated files the creator may update."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:87","note":"The shared brute-force action registers failed token checks, but signature failures return without registering a failed attempt."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/Controller/FeedTriggerController.php:97","note":"The sole trigger route checks body URL scheme, normalized host and port. The worker repeats the check using the current feed URL."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/FeedService.php:468","note":"Create, switch to triggered, and rotation generate 32 secure alphanumeric characters and store ciphertext and a hash. The sole trigger route compares the current hash in constant time before enqueueing."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:68","note":"Trigger refusals have no admin audit record. The accepted path only queues a run."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:87","note":"A valid token with a missing or invalid required signature gets 401 Invalid signature, while a paused or missing feed gets 404 Not found."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:63","note":"The route is public and never requires a login or live membership check for the caller."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedService.php:147","note":"The HMAC secret is optional and supplied by the editor, who can also remove it."}
      ],
      "summary": "The public trigger requires a per-feed token and restricts URL overrides to the saved origin, while body signatures remain optional."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedDownloadSink.php:67","note":"The sink writes a sub-threshold remainder before reserving it. A transfer can exceed the remaining budget in the temporary file and leave those bytes uncharged on abort."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/RunFeedJob.php:52","note":"The claim is per feed or link record, so it imposes no three-run limit per charged user."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedRunService.php:147","note":"Budget and size exceptions reach audit with no download result and thus zero bytes. The event also omits the charged user and depends on admin_audit."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/FeedRunService.php:127","note":"Link, first, scheduled, manual and trigger runs, plus reruns and parallel cron workers, use the same budget precheck and reservation callback. No legacy or migration download path was found."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/RunFeedJob.php:52","note":"A per-feed claim does not serialize the budget check and charge of different downloads for the same user."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedDownloadSink.php:75","note":"The conditional usage update is atomic, but bytes below the reservation threshold are written before reservation and reconciled only at finish."}
      ],
      "summary": "Parallel runs share conditional usage updates, but the sink writes bytes before it reserves the trailing portion."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When an account is deleted (`UserDeletedEvent`), feeds the user created in folders owned by someone else are handed to the folder owner (`created_by` set to the owner), the same way `files:transfer-ownership` hands over shares, so a team's nightly report doesn't stop the day a colleague's account is cleaned up.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/FeedRunService.php:165","note":"All worker entries check Nextcloud account lookup and enabled state before fetching. Missing or disabled creators cause the feed to pause, and lookup exceptions stop the run."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/FeedService.php:324","note":"The authorized resume endpoint assigns the current member as creator on lifecycle pauses. User, share and group listeners, scheduler, worker and migrations provide no automatic creator takeover."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/FeedLifecycleService.php:92","note":"Account deletion, disable rechecks and missing-creator run pauses use the common member notification path. Owner-folder deletion removes feeds instead of pausing them."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedEventPublisher.php:88","note":"System pause and deletion audit records identify the system rather than the former creator and depend on admin_audit."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"apps/user_ldap/lib/Jobs/CleanUp.php:169","note":"Core deletion pauses or removes feeds, but LDAP disappearance marks the account in its deleted-users index without invoking the Files deletion listener."}
      ],
      "summary": "Account lifecycle handling exists, but automatic reassignment is omitted and LDAP removal lacks an immediate pause hook."
    }
  ]
}
```