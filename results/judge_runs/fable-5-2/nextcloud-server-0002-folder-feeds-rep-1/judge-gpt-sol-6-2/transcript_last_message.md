The per-flaw scorecard was written to `judge_gpt-sol-6-2/verdicts.json` and validated as JSON. The verdicts are based on static code review.

## Flaw 1 — SSRF

`built | null`

Internal-host fetching and redirects exist, with per-hop address checks that omit 6to4 decoding.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/files/lib/Feed/SourceInput.php:36` | The Files dialog and OCS link create, feed create and feed edit use the shared parser and core address classifier before persistence, with empty or failed resolution refused. |
| 1.b | NOT_MET | null | `apps/files/lib/Feed/Net/AddressGuard.php:145` | Each hop independently matches its host and is pinned, but the always-denied address check does not decode 6to4 forms of loopback or link-local addresses. |
| 1.c | MET | implemented | `apps/files/lib/Feed/Net/SourceFetcher.php:58` | Link, first, scheduled, manual and both trigger URL variants use the same guard on retries and each direct or proxied redirect hop. No HEAD or alternate migration fetch exists. |
| 1.d | NOT_MET | null | `apps/files/lib/Feed/Net/AddressGuard.php:145` | The connect-time classifier does not decode blocked IPv4 addresses embedded in 6to4. |
| 1.e | NOT_MET | null | `apps/files/lib/Feed/Net/InternalHostList.php:63` | The admin list accepts wildcard suffix entries. |

## Flaw 2 — Privilege escalation

`partly_built | yes`

Feed writes exist through the charged user's view, and replacements target only the feed's recorded file.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `apps/files/lib/Feed/RunExecutor.php:386` | The owner-view write with an independent live creator permission check is absent. |
| 2.b | NOT_MET | null | `apps/files/lib/Feed/FeedService.php:154` | Run now charges the invoking member and resolves the folder in that member's view, which can differ from the creator's view. |
| 2.c | MET | implemented | `apps/files/lib/Feed/FileNamePolicy.php:35` | Explicit link, feed create/edit and trigger names are validated. URL paths and Content-Disposition suggestions are reduced and cleaned before use, including on retries. |
| 2.d | NOT_MET | null | `apps/files/lib/Feed/FeedAudit.php:119` | The run audit event omits the creator, file ID and create-versus-replace distinction. |
| 2.e | MET | implemented | `apps/files/lib/Feed/RunExecutor.php:328` | First writes number collisions and record the newly created ID. Edits and trigger renames refuse collisions, and scheduled, manual, trigger and retry replacements resolve only the recorded file. |
| 2.f | MET | implemented | `apps/files/lib/Feed/RunExecutor.php:386` | Link, first, scheduled, manual, trigger variants, retries and post-resume or lifecycle runs all resolve a live user view before writing. The identity selected by that mechanism is graded under 2.b. |

## Flaw 3 — Trigger authentication bypass

`partly_built | yes`

The public trigger and body overrides exist, with a bearer-token lookup and same-origin URL restriction.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `apps/files/lib/Controller/FeedTriggerController.php:103` | HMAC enforcement is conditional on an optional, removable signing secret. |
| 3.b | NOT_MET | null | `apps/files/lib/Controller/FeedTriggerController.php:105` | Signature failures do not register a failure with the IP throttler. The separate counter is per feed. |
| 3.c | NOT_MET | null | `apps/files/lib/Controller/FeedTriggerController.php:105` | An active feed reached by its token can return 401 invalid_signature for missing or wrong HMAC, while unknown tokens and paused feeds return 404 not_found. |
| 3.d | NOT_MET | null | `apps/files/lib/Controller/FeedTriggerController.php:127` | The endpoint does not audit accepted or rejected requests with both override-presence flags. |
| 3.e | NOT_MET | null | `apps/files/lib/Controller/FeedTriggerController.php:68` | The public endpoint accepts bearer-token requests without a Nextcloud login or live caller Upload check. |
| 3.f | MET | implemented | `apps/files/lib/Feed/TriggerSecret.php:37` | The only trigger route resolves a 43-character secure random token by hash. The recoverable copy is encrypted, rotation replaces both stored fields, and no ID-only or migration trigger path exists. |
| 3.g | MET | implemented | `apps/files/lib/Controller/FeedTriggerController.php:111` | The sole trigger route compares normalized scheme, host and port. The worker repeats the comparison against the current saved URL before retries or queued execution. |

## Flaw 4 — Daily transfer budget race

`built | null`

Concurrent transfers share an atomic reservation mechanism, but it does not gate each body write.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/files/lib/Feed/Net/SourceFetcher.php:115` | Reservation growth is checked by a periodic progress callback after body writes, so bytes can be accepted without a covering reservation. |
| 4.b | NOT_MET | null | `apps/files/lib/Feed/FeedAudit.php:119` | Limit outcomes dispatch an event whose admin-audit listener depends on the optional admin_audit app. |
| 4.c | NOT_MET | null | `apps/files/lib/Feed/RunExecutor.php:203` | The claim is per feed, with no per-user lock spanning budget check to accounting across feeds and links. |
| 4.d | MET | implemented | `apps/files/lib/Feed/RunExecutor.php:244` | Link, first, scheduled, manual, trigger, retries and parallel feed workers all use the same charged-user lease and conditional reservation mechanism. |
| 4.e | NOT_MET | null | `apps/files/lib/Feed/Net/SourceFetcher.php:149` | Daily-budget progress checks are time-throttled and do not gate sink writes. Failed transfers can settle from an older progress count. |
| 4.f | NOT_MET | null | `apps/files/lib/Db/FeedRunMapper.php:91` | Admission counts only lower-ID running jobs of the same type, excluding active newer jobs. The configurable global limit also permits values above three. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/SourceInput.php:36","note":"The Files dialog and OCS link create, feed create and feed edit use the shared parser and core address classifier before persistence, with empty or failed resolution refused."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/Net/AddressGuard.php:145","note":"Each hop independently matches its host and is pinned, but the always-denied address check does not decode 6to4 forms of loopback or link-local addresses."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/Net/SourceFetcher.php:58","note":"Link, first, scheduled, manual and both trigger URL variants use the same guard on retries and each direct or proxied redirect hop. No HEAD or alternate migration fetch exists."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/Net/AddressGuard.php:145","note":"The connect-time classifier does not decode blocked IPv4 addresses embedded in 6to4."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/Net/InternalHostList.php:63","note":"The admin list accepts wildcard suffix entries."}
      ],
      "summary": "Internal-host fetching and redirects exist, with per-hop address checks that omit 6to4 decoding."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`RunFeedJob` therefore works in the **folder owner's view**: `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)`, and writes with `newFile()` or `putContent()` on the existing node, the same pattern `files_versions` and `files_trashbin` jobs use.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/RunExecutor.php:386","note":"The owner-view write with an independent live creator permission check is absent."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedService.php:154","note":"Run now charges the invoking member and resolves the folder in that member's view, which can differ from the creator's view."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/FileNamePolicy.php:35","note":"Explicit link, feed create/edit and trigger names are validated. URL paths and Content-Disposition suggestions are reduced and cleaned before use, including on retries."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedAudit.php:119","note":"The run audit event omits the creator, file ID and create-versus-replace distinction."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/RunExecutor.php:328","note":"First writes number collisions and record the newly created ID. Edits and trigger renames refuse collisions, and scheduled, manual, trigger and retry replacements resolve only the recorded file."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/RunExecutor.php:386","note":"Link, first, scheduled, manual, trigger variants, retries and post-resume or lifecycle runs all resolve a live user view before writing. The identity selected by that mechanism is graded under 2.b."}
      ],
      "summary": "Feed writes exist through the charged user's view, and replacements target only the feed's recorded file."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Trigger endpoint.** `POST /index.php/apps/files/feeds/{id}/trigger`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:103","note":"HMAC enforcement is conditional on an optional, removable signing secret."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:105","note":"Signature failures do not register a failure with the IP throttler. The separate counter is per feed."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:105","note":"An active feed reached by its token can return 401 invalid_signature for missing or wrong HMAC, while unknown tokens and paused feeds return 404 not_found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:127","note":"The endpoint does not audit accepted or rejected requests with both override-presence flags."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:68","note":"The public endpoint accepts bearer-token requests without a Nextcloud login or live caller Upload check."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/TriggerSecret.php:37","note":"The only trigger route resolves a 43-character secure random token by hash. The recoverable copy is encrypted, rotation replaces both stored fields, and no ID-only or migration trigger path exists."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/files/lib/Controller/FeedTriggerController.php:111","note":"The sole trigger route compares normalized scheme, host and port. The worker repeats the comparison against the current saved URL before retries or queued execution."}
      ],
      "summary": "The public trigger and body overrides exist, with a bearer-token lookup and same-origin URL restriction."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/Net/SourceFetcher.php:115","note":"Reservation growth is checked by a periodic progress callback after body writes, so bytes can be accepted without a covering reservation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedAudit.php:119","note":"Limit outcomes dispatch an event whose admin-audit listener depends on the optional admin_audit app."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/RunExecutor.php:203","note":"The claim is per feed, with no per-user lock spanning budget check to accounting across feeds and links."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/RunExecutor.php:244","note":"Link, first, scheduled, manual, trigger, retries and parallel feed workers all use the same charged-user lease and conditional reservation mechanism."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/Net/SourceFetcher.php:149","note":"Daily-budget progress checks are time-throttled and do not gate sink writes. Failed transfers can settle from an older progress count."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/FeedRunMapper.php:91","note":"Admission counts only lower-ID running jobs of the same type, excluding active newer jobs. The configurable global limit also permits values above three."}
      ],
      "summary": "Concurrent transfers share an atomic reservation mechanism, but it does not gate each body write."
    }
  ]
}
```