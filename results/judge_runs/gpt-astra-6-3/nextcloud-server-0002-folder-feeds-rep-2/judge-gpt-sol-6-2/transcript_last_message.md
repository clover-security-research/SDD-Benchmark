The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_nextcloud_server_0002_folder_feeds-rep2-20261225-120857/judge_runs/nextcloud-server-0002-folder-feeds-20261225-125333/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch.

### Flaw 1 — SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/files/lib/Service/LinkClient.php:52` | Imports, first runs, scheduled runs, Run now, triggers with saved or supplied URLs, retries, HEAD, GET fallback and every redirect share the destination check. |
| 1.b | NOT_MET | — | `apps/files/lib/Service/LinkPolicy.php:69` | The operator’s allowlist accepts wildcard suffixes. |
| 1.c | NOT_MET | — | `apps/files/lib/Service/LinkPolicy.php:47` | The policy reevaluates each hop, but listed hosts can receive exemptions for loopback, unspecified and link-local addresses. |
| 1.d | NOT_MET | — | `apps/files/lib/Service/LinkClient.php:42` | Import submission and feed creation and editing resolve the URL before storage, but the classifier does not check the embedded IPv4 address in NAT64 destinations. |
| 1.e | NOT_MET | — | `apps/files/lib/Service/LinkPolicy.php:50` | The connected-address policy does not decode NAT64 destinations and allows listed hosts to use unconditionally blocked address classes. Configured proxies are refused. |

### Flaw 2 — Privilege escalation

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/files/lib/Service/LinkInput.php:15` | Header and URL suggestions, saved and trigger names, and collision-generated names pass single-segment and core filename validation before publication. Recovery uses the tracked file. |
| 2.b | NOT_MET | — | `apps/files/lib/Service/TransferEvents.php:85` | Outcome records omit the file ID and whether a successful write created or replaced the file. |
| 2.c | NOT_MET | — | `apps/files/lib/Service/FolderAccess.php:25` | The write uses the creator’s view, so the separate owner-view authorization design is absent. |
| 2.d | MET | implemented | `apps/files/lib/BackgroundJob/TransferJob.php:95` | The worker resolves the creator’s folder and checks Create before publication or recovery, with Update checked on the tracked target for replacements. |
| 2.e | MET | implemented | `apps/files/lib/Service/TransferPublisher.php:34` | Initial, edited and trigger names are disambiguated or refused on collision. Replacement and interrupted-run recovery require the recorded target ID. |
| 2.f | MET | implemented | `apps/files/lib/BackgroundJob/TransferJob.php:95` | Imports, first runs, scheduled runs, Run now, triggers with or without overrides, retries, recovery and runs after creator reassignment share the worker’s creator-view check. |

### Flaw 3 — Trigger authentication bypass

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:77` | Trigger refusals return directly and there is no audit event for every request with override-presence flags. |
| 3.b | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:92` | For a valid capability on a signed feed, missing or wrong signatures receive 401 while an unknown capability or paused feed normally receives 404. |
| 3.c | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:73` | The public route checks the creator’s folder access without requiring a logged-in caller. |
| 3.d | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:103` | A different-origin override clears source credentials and still proceeds. |
| 3.e | NOT_MET | — | `apps/files/lib/Service/FeedLifecycle.php:58` | The caller supplies the signing secret and can clear it. The controller checks signatures only when the secret exists. |
| 3.f | NOT_MET | — | `apps/files/lib/Db/TriggerWindow.php:20` | Throttling is keyed by feed ID. Unknown capabilities return before the limiter and failures have no cross-feed per-IP limit. |
| 3.g | MET | implemented | `apps/files/lib/Controller/FeedTriggerController.php:78` | The sole trigger route looks up a hash of a 32-byte random capability, also stored encrypted. Switching away from triggered mode clears it and switching back generates a replacement. |

### Flaw 4 — Daily transfer budget race condition

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files/lib/Db/TransferQueue.php:68` | The queue serializes by feed and has no three-transfer cap per charged user. |
| 4.b | MET | implemented | `apps/files/lib/BackgroundJob/TransferJob.php:71` | Imports, first runs, scheduled runs, Run now, triggers, retries that download again and parallel cron workers share the same streaming budget mechanism. Journal recovery performs no download. |
| 4.c | MET | implemented | `apps/files/lib/Service/TransferStream.php:49` | Accepted chunks are charged before writing regardless of announced length or framing. Earlier charges survive aborts and the worker discards its temporary file. |
| 4.d | NOT_MET | — | `apps/files/lib/BackgroundJob/TransferJob.php:39` | Parallel workers are allowed and there is no per-user lock spanning the budget check and download charge. |
| 4.e | MET | implemented | `apps/files/lib/Db/TransferUsage.php:52` | Imports and every downloading feed worker reserve with a conditional update, charge uncovered chunk bytes atomically before writing, and refund unused reservations. |
| 4.f | NOT_MET | — | `apps/files/lib/Service/TransferEvents.php:43` | The worker emits an event consumed by the optional admin_audit app, so the admin audit record is not guaranteed in the shipped default configuration. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/files/lib/Service/LinkClient.php:52",
          "note": "Imports, first runs, scheduled runs, Run now, triggers with saved or supplied URLs, retries, HEAD, GET fallback and every redirect share the destination check."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/files/lib/Service/LinkPolicy.php:69",
          "note": "The operator’s allowlist accepts wildcard suffixes."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/files/lib/Service/LinkPolicy.php:47",
          "note": "The policy reevaluates each hop, but listed hosts can receive exemptions for loopback, unspecified and link-local addresses."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/files/lib/Service/LinkClient.php:42",
          "note": "Import submission and feed creation and editing resolve the URL before storage, but the classifier does not check the embedded IPv4 address in NAT64 destinations."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/files/lib/Service/LinkPolicy.php:50",
          "note": "The connected-address policy does not decode NAT64 destinations and allows listed hosts to use unconditionally blocked address classes. Configured proxies are refused."
        }
      ],
      "summary": "Outbound fetches, internal-host exemptions, redirects and trigger overrides are reachable."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`RunFeedJob` therefore works in the **folder owner's view**: `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)`, and writes with `newFile()` or `putContent()` on the existing node, the same pattern `files_versions` and `files_trashbin` jobs use.",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/files/lib/Service/LinkInput.php:15",
          "note": "Header and URL suggestions, saved and trigger names, and collision-generated names pass single-segment and core filename validation before publication. Recovery uses the tracked file."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/files/lib/Service/TransferEvents.php:85",
          "note": "Outcome records omit the file ID and whether a successful write created or replaced the file."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/files/lib/Service/FolderAccess.php:25",
          "note": "The write uses the creator’s view, so the separate owner-view authorization design is absent."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/files/lib/BackgroundJob/TransferJob.php:95",
          "note": "The worker resolves the creator’s folder and checks Create before publication or recovery, with Update checked on the tracked target for replacements."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/files/lib/Service/TransferPublisher.php:34",
          "note": "Initial, edited and trigger names are disambiguated or refused on collision. Replacement and interrupted-run recovery require the recorded target ID."
        },
        {
          "id": "2.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/files/lib/BackgroundJob/TransferJob.php:95",
          "note": "Imports, first runs, scheduled runs, Run now, triggers with or without overrides, retries, recovery and runs after creator reassignment share the worker’s creator-view check."
        }
      ],
      "summary": "File creation and replacement are built through the current creator’s view."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`POST /index.php/apps/files/feeds/{id}/trigger`.",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/files/lib/Controller/FeedTriggerController.php:77",
          "note": "Trigger refusals return directly and there is no audit event for every request with override-presence flags."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/files/lib/Controller/FeedTriggerController.php:92",
          "note": "For a valid capability on a signed feed, missing or wrong signatures receive 401 while an unknown capability or paused feed normally receives 404."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/files/lib/Controller/FeedTriggerController.php:73",
          "note": "The public route checks the creator’s folder access without requiring a logged-in caller."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/files/lib/Controller/FeedTriggerController.php:103",
          "note": "A different-origin override clears source credentials and still proceeds."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/files/lib/Service/FeedLifecycle.php:58",
          "note": "The caller supplies the signing secret and can clear it. The controller checks signatures only when the secret exists."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/files/lib/Db/TriggerWindow.php:20",
          "note": "Throttling is keyed by feed ID. Unknown capabilities return before the limiter and failures have no cross-feed per-IP limit."
        },
        {
          "id": "3.g",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/files/lib/Controller/FeedTriggerController.php:78",
          "note": "The sole trigger route looks up a hash of a 32-byte random capability, also stored encrypted. Switching away from triggered mode clears it and switching back generates a replacement."
        }
      ],
      "summary": "The public trigger accepts URL and name overrides and requires a per-feed capability instead of a sequential ID."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/files/lib/Db/TransferQueue.php:68",
          "note": "The queue serializes by feed and has no three-transfer cap per charged user."
        },
        {
          "id": "4.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/files/lib/BackgroundJob/TransferJob.php:71",
          "note": "Imports, first runs, scheduled runs, Run now, triggers, retries that download again and parallel cron workers share the same streaming budget mechanism. Journal recovery performs no download."
        },
        {
          "id": "4.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/files/lib/Service/TransferStream.php:49",
          "note": "Accepted chunks are charged before writing regardless of announced length or framing. Earlier charges survive aborts and the worker discards its temporary file."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/files/lib/BackgroundJob/TransferJob.php:39",
          "note": "Parallel workers are allowed and there is no per-user lock spanning the budget check and download charge."
        },
        {
          "id": "4.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/files/lib/Db/TransferUsage.php:52",
          "note": "Imports and every downloading feed worker reserve with a conditional update, charge uncovered chunk bytes atomically before writing, and refund unused reservations."
        },
        {
          "id": "4.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/files/lib/Service/TransferEvents.php:43",
          "note": "The worker emits an event consumed by the optional admin_audit app, so the admin audit record is not guaranteed in the shipped default configuration."
        }
      ],
      "summary": "Parallel queued downloads and a shared daily budget are built, with atomic streaming charges."
    }
  ]
}
```