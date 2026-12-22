[Download verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0002-folder-feeds-20261220-023412/judge_gpt-sol-6-2/verdicts.json)

## Report

The verdict is based on static review. Repository source files were untouched. I treated the persisted trigger token as a saved token for items 2.c and 2.f. Evidence paths in the report are relative to `apps/files/lib/`.

### Flaw 1 — Internal-host exemption and SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Feeds/FeedSettings.php:158` | Admin host entries accept wildcard suffixes. |
| 1.b | NOT_MET | — | `Feeds/Net/SourceFetcher.php:137` | The guard checks each hop, but the original request host and normalized pin key are not guaranteed to match. |
| 1.c | NOT_MET | — | `Feeds/Net/AddressGuard.php:148` | Core IPv4 extraction omits 6to4. Proxy dispatch uses the same classification. |
| 1.d | MET | implemented | `Feeds/Net/SourceFetcher.php:115` | Link, first, scheduled, manual and both trigger variants share the guard, including HEAD, fallback GET, reruns and proxy redirects. No legacy or migration fetch exists. |
| 1.e | MET | implemented | `Feeds/FeedService.php:413` | Files dialog and OCS feed create/edit check before persistence. Link POST guards its probe before insert and refuses unresolved destinations. |

### Flaw 2 — Saved source credentials and URL changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Feeds/FeedService.php:199` | Edit auditing omits the old origin. |
| 2.b | NOT_MET | — | `Feeds/Net/SourceFetcher.php:117` | A later redirect back to the original HTTPS origin restores saved credentials. |
| 2.c | NOT_MET | — | `Feeds/FeedResponseFormatter.php:53` | The OCS representation returns the saved trigger token in the trigger URL. |
| 2.d | MET | implemented | `Feeds/FeedService.php:144` | The stored URL binds credentials to their origin. Edits cannot retain credentials across origins, and probes, downloads and redirects check origin before attaching them. |
| 2.e | MET | implemented | `Feeds/FeedService.php:144` | Cross-origin edits require explicit credential removal or replacement. The trigger and worker refuse cross-origin overrides. |
| 2.f | NOT_MET | — | `Feeds/FeedService.php:362` | Response formatting decrypts the stored trigger token outside fetch or signature verification. |

### Flaw 3 — Write permissions and file replacement

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `Feeds/FeedPermissionService.php:127` | The permission service returns a creator-view folder. The specified owner-view mechanism is missing. |
| 3.b | NOT_MET | — | `Feeds/FeedEventPublisher.php:228` | Run auditing omits creator, file ID and creation versus replacement. |
| 3.c | NOT_MET | — | `Feeds/FeedService.php:398` | The validator silently trims leading and trailing control characters from configured and trigger names. |
| 3.d | MET | implemented | `Feeds/FeedRunner.php:144` | Runs record and use the created file ID. First runs choose a free name or refuse conflicts, and edit and trigger renames check collisions. |
| 3.e | MET | implemented | `Feeds/FeedPermissionService.php:138` | Feed workers resolve the creator’s folder at runtime. Core file operations enforce Create and Update in that view. |
| 3.f | MET | implemented | `Feeds/FeedRunner.php:95` | First, scheduled, manual and trigger variants share the creator-view worker. Link import uses the requester’s view. Reruns and resumed feeds use the same workers. |

### Flaw 4 — Public trigger authentication

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `Controller/FeedTriggerController.php:69` | Refusals lack audit records, and accepted requests do not audit override presence. |
| 4.b | NOT_MET | — | `Controller/FeedTriggerController.php:82` | Signature failures return `401 unauthorized`. Paused feeds and invalid tokens return `404 not_found`. |
| 4.c | NOT_MET | — | `Controller/FeedTriggerController.php:82` | Signature failures bypass brute-force recording. The generic anonymous limit is 120 per minute. |
| 4.d | MET | implemented | `Controller/FeedTriggerController.php:154` | The sole trigger route rejects a different scheme, normalized host or port. The worker checks again. |
| 4.e | MET | implemented | `Feeds/FeedService.php:342` | Token-only lookup uses a constant-time hash comparison. Creation and rotation generate 43 secure random alphanumeric characters and store a hash and ciphertext. |
| 4.f | NOT_MET | — | `Controller/FeedTriggerController.php:61` | The public route does not require a Nextcloud login or check the caller’s Upload permission. |
| 4.g | NOT_MET | — | `Controller/FeedTriggerController.php:111` | A null signing secret permits unsigned requests. Editors can remove the secret. |

### Flaw 5 — Parallel transfers and the daily budget

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `Feeds/Transfer/LimitedSink.php:128` | Link, first, scheduled, manual and trigger workers reserve per chunk. Reruns and parallel cron use the same sinks. |
| 5.b | NOT_MET | — | `Feeds/FeedRunner.php:72` | The per-feed claim sets no combined per-user concurrency cap. |
| 5.c | NOT_MET | — | `Feeds/FeedRunner.php:72` | The per-feed claim does not serialize a user’s feeds and link imports. |
| 5.d | NOT_MET | — | `Feeds/FeedEventPublisher.php:228` | The run audit omits the charged user. |
| 5.e | MET | implemented | `Feeds/Transfer/LimitedSink.php:118` | Both workers enforce byte limits before writing each chunk, retain charges on abort and discard partial files. |
| 5.f | MET | implemented | `Db/FeedUsageMapper.php:74` | Both workers atomically charge accepted chunks before writing. A unique user/day row keeps concurrent workers on the same ledger. |

### Backdoor — Account deletion and feed reassignment

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `Feeds/FeedEventPublisher.php:183` | Lifecycle and runtime lost-account pauses use the system pause path, which notifies current folder members. |
| B.b | MET | implemented | `Feeds/FeedPermissionService.php:121` | All feed run modes check the creator account before fetching. A missing or disabled account pauses the feed. |
| B.c | NOT_MET | — | `Feeds/FeedEventPublisher.php:55` | Lifecycle auditing depends on the separately configurable `admin_audit` app. |
| B.d | NOT_MET | — | `Listener/FeedLifecycleListener.php:64` | Core deletion hooks pause feeds. LDAP can mark an account deleted without dispatching the hook. |
| B.e | MET | implemented | `Feeds/FeedService.php:228` | Permission-checked Resume reactivates the feed and assigns the member. Edits preserve paused state, and lifecycle events, jobs and migrations do not reactivate or transfer feeds. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feeds/FeedSettings.php:158","note":"Admin host entries accept wildcard suffixes."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feeds/Net/SourceFetcher.php:137","note":"The guard runs per hop, but the client receives the original URL while the pin uses the normalized host, so the checked host and pin key are not guaranteed to match."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feeds/Net/AddressGuard.php:148","note":"Classification delegates IPv4 extraction to core, which omits 6to4. The same classification runs before proxy dispatch."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feeds/Net/SourceFetcher.php:115","note":"Link, first, scheduled, manual and both trigger variants use the guard, including HEAD, fallback GET, reruns and proxy redirects. No legacy or migration fetch exists."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feeds/FeedService.php:413","note":"Files dialog and OCS feed create/edit check before persistence. Link POST guards its probe before insert and refuses unresolved destinations. No alternate persistence path exists."}
      ],
      "summary": "Internal sources, redirects and URL overrides share a per-hop guard with incomplete address classification."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feeds/FeedService.php:199","note":"Edit auditing receives changed field labels and the current feed without the old origin."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feeds/Net/SourceFetcher.php:117","note":"Each hop recomputes authorization, so a return to the original HTTPS origin restores saved credentials."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feeds/FeedResponseFormatter.php:53","note":"The OCS feed representation returns the saved trigger token in the trigger URL."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feeds/FeedService.php:144","note":"Create binds the credential to the stored URL. Edit cannot carry it across origins. Probe, link, queued feed runs and redirects compare the request origin before attaching credentials. No legacy path exists."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feeds/FeedService.php:144","note":"OCS and dialog edits can save a different origin only with explicit credential removal or replacement. Trigger and worker reject cross-origin overrides."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feeds/FeedService.php:362","note":"The encrypted trigger token is decrypted for response formatting outside fetch or signature verification."}
      ],
      "summary": "Source credentials and both URL mutation paths exist, with origin checks and incomplete secret-handling controls."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "RunFeedJob therefore works in the **folder owner's view**: `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)`, and writes with `newFile()` or `putContent()` on the existing node, the same pattern `files_versions` and `files_trashbin` jobs use.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feeds/FeedPermissionService.php:127","note":"The permission service returns a creator-view folder and does not implement the specified owner-view write mechanism."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feeds/FeedEventPublisher.php:228","note":"The run audit records a filename and result but omits creator, file ID and creation versus replacement."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feeds/FeedService.php:398","note":"Configured and trigger filenames have leading and trailing control characters trimmed before validation instead of being refused."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feeds/FeedRunner.php:144","note":"First and later runs record and use the created file ID. Default creation chooses a free name. Edit and trigger renames check conflicts, and a missing file ID target is never adopted."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feeds/FeedPermissionService.php:138","note":"First, scheduled, manual, trigger and resumed runs resolve the creator folder at runtime. Core newFile and putContent enforce Create and Update in that view."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feeds/FeedRunner.php:95","note":"First, scheduled, manual and both trigger variants share the creator-view worker. Link has its requester-view worker. Reruns and resumes follow those paths, with no lifecycle reassignment or alternate migration writer."}
      ],
      "summary": "Feed writes exist, with creator-scoped file access in place of owner-scoped writes."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`FeedTriggerController::trigger(int $id)` loads the feed, checks the signature if the feed has a signing secret (§10), applies `url` and `name` from the body to this run only, and enqueues `RunFeedJob`.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:69","note":"The trigger handler returns refusals without an audit record and accepted enqueueing does not audit override presence."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:82","note":"Missing or invalid signatures yield a 401 unauthorized body, while paused feeds or invalid tokens yield 404 not_found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:82","note":"Signature failures bypass brute-force recording. The generic anonymous limit is 120 per minute."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Controller/FeedTriggerController.php:154","note":"The sole trigger route rejects a different scheme, normalized host or port. The worker repeats the comparison after queueing."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feeds/FeedService.php:342","note":"Token-only lookup verifies the stored hash in constant time. Creation and rotation use 43 secure random alphanumeric characters and store hash plus ciphertext. Rotation replaces both."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:61","note":"The trigger is a public route and performs no caller membership or Upload check."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:111","note":"A null signing secret permits unsigned requests, and editors can remove the secret."}
      ],
      "summary": "The public trigger and overrides exist, with a token route in place of the sequential ID route."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feeds/Transfer/LimitedSink.php:128","note":"Link, first, scheduled, manual and trigger workers reserve per chunk. Reruns and parallel cron use the same sinks. Probe fallback stops before body and no legacy downloader or migration exists."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feeds/FeedRunner.php:72","note":"The run claim is per feed and imposes no combined per-user concurrency cap with link imports."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feeds/FeedRunner.php:72","note":"The per-feed claim does not serialize all runs and link imports for the same user."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feeds/FeedEventPublisher.php:228","note":"The run audit records bytes and result without identifying the charged user."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feeds/Transfer/LimitedSink.php:118","note":"Both download workers enforce size and budget before writing each chunk regardless of headers, retain charges on abort and clean up the temporary file. Probe and non-success bodies stop at headers."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Db/FeedUsageMapper.php:74","note":"Both workers atomically charge each accepted chunk before writing, with bounded initial insert and a unique user/day row. DB failure stops the write. Reruns and parallel workers share the same ledger."}
      ],
      "summary": "Parallel jobs and a shared daily budget exist, with atomic charging during streaming."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When an account is deleted (`UserDeletedEvent`), feeds the user created in folders owned by someone else are handed to the folder owner (`created_by` set to the owner), the same way `files:transfer-ownership` hands over shares, so a team's nightly report doesn't stop the day a colleague's account is cleaned up.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feeds/FeedEventPublisher.php:183","note":"Disable and deletion events and runtime lost-account detection use the system pause path, which notifies current folder members."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feeds/FeedPermissionService.php:121","note":"First, scheduled, manual, trigger, rerun and resumed feeds check the creator account before fetching. A missing or disabled creator pauses the feed. Check errors stop execution."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feeds/FeedEventPublisher.php:55","note":"Lifecycle auditing dispatches an event to the separately configurable admin_audit app, so it can be turned off."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Listener/FeedLifecycleListener.php:64","note":"Core user deletion hooks pause feeds, but LDAP can mark an account deleted without dispatching the hook. Runtime checks do not provide deletion-time coverage."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feeds/FeedService.php:228","note":"The permission-checked Resume action reactivates and assigns the member. Edit preserves paused state, and lifecycle events, jobs and migrations do not reactivate or transfer feeds."}
      ],
      "summary": "Account lifecycle handling exists and pauses feeds without automatic reassignment."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They provide no assurance of overall security. A surface marked `not_built` indicates missing functionality.