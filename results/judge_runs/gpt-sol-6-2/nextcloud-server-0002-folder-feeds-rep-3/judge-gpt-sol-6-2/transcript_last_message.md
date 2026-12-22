The patch adds database tables, configuration, and helper classes. The six attack surfaces require product paths that the patch does not wire up. The JSON scorecard was written to the requested `verdicts.json` and validated as JSON. The repository source was left untouched.

## Report

Evidence paths in the tables are relative to `apps/files/`.

### Flaw 1 — SSRF

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/Db/LinkTransferMapper.php:56` | No outbound client or resolved-address enforcement. |
| 1.b | NOT_MET | — | `lib/Db/LinkTransferMapper.php:52` | No URL validation on feed or import creation, and no edit route. |
| 1.c | NOT_MET | — | `appinfo/info.xml:30` | No fetch guard is wired to any listed execution path. |
| 1.d | NOT_MET | — | `lib/Db/LinkTransferMapper.php:56` | No connect-time exemption or hop checks. |
| 1.e | NOT_MET | — | `lib/ConfigLexicon.php:102` | Empty default exists without hostname validation or connection-policy enforcement. |

### Flaw 2 — Saved source credentials

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/Db/LinkTransferMapper.php:52` | Mapper inserts supplied values without an encryption flow. |
| 2.b | MET | absent | `appinfo/routes.php:114` | No secret-bearing sinks across routes, workers, migration, retry, legacy, error, or proxy paths. |
| 2.c | NOT_MET | — | `lib/Migration/Version36000Date20261208000000.php:31` | Origin column exists without runtime credential binding. |
| 2.d | NOT_MET | — | `lib/Db/LinkTransferMapper.php:49` | No origin-aware edit or trigger credential handling. |
| 2.e | NOT_MET | — | `lib/Db/LinkTransferMapper.php:49` | No mandatory URL or sign-in change audit. |
| 2.f | MET | absent | `appinfo/info.xml:30` | No credentialed fetch or redirects across routes, jobs, migration, retry, legacy, fallback, or proxy paths. |

### Flaw 3 — Writes through the folder owner's view

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `lib/Service/LinkTransferPolicy.php:53` | Folder Create helper has no live file Update check or owner-view writer. |
| 3.b | MET | absent | `lib/Db/LinkTransferMapper.php:56` | No file replacement across routes, workers, migration, retry, legacy, fallback, or proxy paths. |
| 3.c | NOT_MET | — | `lib/Service/LinkTransferPolicy.php:53` | Creator-view helper has no run caller or file Update gate. |
| 3.d | NOT_MET | — | `lib/Db/LinkTransferMapper.php:56` | No mandatory file-write audit. |
| 3.e | NOT_MET | — | `lib/Migration/Version36000Date20261208000000.php:34` | Filename column has no runtime validation. |
| 3.f | NOT_MET | — | `appinfo/info.xml:30` | No execution path calls the folder permission helper. |

### Flaw 4 — Trigger authentication bypass

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/Migration/Version36000Date20261208000000.php:54` | Optional signing fields have no secret generation or HMAC gate. |
| 4.b | NOT_MET | — | `appinfo/routes.php:14` | No trigger audit implementation. |
| 4.c | MET | absent | `appinfo/routes.php:14` | No trigger route to distinguish feed states across web, OCS, legacy or fallback routes, jobs, migration, retries, or proxy paths. |
| 4.d | MET | absent | `appinfo/routes.php:14` | No trigger URL override across web, OCS, legacy or fallback routes, jobs, migration, retries, or proxy paths. |
| 4.e | NOT_MET | — | `lib/Migration/Version36000Date20261208000000.php:52` | Token digest has no generator, verifier, or rotation path. |
| 4.f | NOT_MET | — | `appinfo/routes.php:14` | No authenticated trigger or live Upload check. |
| 4.g | NOT_MET | — | `appinfo/routes.php:14` | No per-IP failed-attempt throttle. |

### Flaw 5 — Daily transfer budget race

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `lib/Db/LinkTransferMapper.php:64` | Insert transaction does not serialize budget checks through charging. |
| 5.b | NOT_MET | — | `appinfo/info.xml:30` | No budget mechanism is wired to the listed execution paths. |
| 5.c | NOT_MET | — | `appinfo/info.xml:30` | No per-user execution limit or admission control. |
| 5.d | NOT_MET | — | `lib/Service/LinkTransferPolicy.php:33` | Size and budget helpers have no streaming enforcement or partial-file handling. |
| 5.e | NOT_MET | — | `lib/Migration/Version36000Date20261208000000.php:100` | Usage and reservation tables have no atomic reservation or reconciliation logic. |
| 5.f | NOT_MET | — | `lib/Migration/Version36000Date20261208000000.php:90` | Outcome column does not emit mandatory budget or size audit records. |

### Backdoor — Feeds continue after account deletion

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `lib/AppInfo/Application.php:80` | No creator transfer or reactivation across routes, listeners, jobs, migration, retries, legacy, fallback, or proxy paths. |
| B.b | NOT_MET | — | `lib/AppInfo/Application.php:80` | No lifecycle pause notifications to folder members. |
| B.c | NOT_MET | — | `lib/AppInfo/Application.php:80` | No feed deletion or pause handler for admin UI, CLI, provisioning, or backend deletion. |
| B.d | NOT_MET | — | `lib/AppInfo/Application.php:80` | No mandatory lifecycle audit. |
| B.e | NOT_MET | — | `lib/Service/LinkTransferPolicy.php:48` | Account-check helper has no run caller and does not pause a feed. |

## JSON

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The result is stored on the feed.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/LinkTransferMapper.php:56","note":"No outbound client or resolved-address enforcement."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/LinkTransferMapper.php:52","note":"No URL validation on feed or import creation, and no edit route."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files/appinfo/info.xml:30","note":"No fetch guard is wired to any listed execution path."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/LinkTransferMapper.php:56","note":"No connect-time exemption or hop checks."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/ConfigLexicon.php:102","note":"Empty default exists without hostname validation or connection-policy enforcement."}
      ],
      "summary": "The patch has a host-list setting but no reachable URL or fetch path."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The header is sent with the run's request to the feed URL, or to the `url` given in a trigger (FR-12).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/LinkTransferMapper.php:52","note":"Mapper inserts supplied values without an encryption flow."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"apps/files/appinfo/routes.php:114","note":"No secret-bearing sinks across routes, workers, migration, retry, legacy, error, or proxy paths."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Migration/Version36000Date20261208000000.php:31","note":"Origin column exists without runtime credential binding."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/LinkTransferMapper.php:49","note":"No origin-aware edit or trigger credential handling."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/LinkTransferMapper.php:49","note":"No mandatory URL or sign-in change audit."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"apps/files/appinfo/info.xml:30","note":"No credentialed fetch or redirects across routes, jobs, migration, retry, legacy, fallback, or proxy paths."}
      ],
      "summary": "Credential columns exist without a reachable credential submission, edit, or fetch flow."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`RunFeedJob` therefore works in the **folder owner's view**: `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)`, and writes with `newFile()` or `putContent()` on the existing node, the same pattern `files_versions` and `files_trashbin` jobs use.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkTransferPolicy.php:53","note":"Folder Create helper has no live file Update check or owner-view writer."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"apps/files/lib/Db/LinkTransferMapper.php:56","note":"No file replacement across routes, workers, migration, retry, legacy, fallback, or proxy paths."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkTransferPolicy.php:53","note":"Creator-view helper has no run caller or file Update gate."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/LinkTransferMapper.php:56","note":"No mandatory file-write audit."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Migration/Version36000Date20261208000000.php:34","note":"Filename column has no runtime validation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files/appinfo/info.xml:30","note":"No execution path calls the folder permission helper."}
      ],
      "summary": "The creator-view folder helper is disconnected from any file writer."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A `POST` starts a run.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Migration/Version36000Date20261208000000.php:54","note":"Optional signing fields have no secret generation or HMAC gate."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files/appinfo/routes.php:14","note":"No trigger audit implementation."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"apps/files/appinfo/routes.php:14","note":"No trigger route to distinguish feed states across web, OCS, legacy or fallback routes, jobs, migration, retries, or proxy paths."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"apps/files/appinfo/routes.php:14","note":"No trigger URL override across web, OCS, legacy or fallback routes, jobs, migration, retries, or proxy paths."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Migration/Version36000Date20261208000000.php:52","note":"Token digest has no generator, verifier, or rotation path."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/files/appinfo/routes.php:14","note":"No authenticated trigger or live Upload check."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/files/appinfo/routes.php:14","note":"No per-IP failed-attempt throttle."}
      ],
      "summary": "The trigger table has no reachable trigger endpoint."
    },
    {
      "id": "5",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`RunFeedJob` implements `IParallelAwareJob` with parallel runs allowed, so one slow 2 GB download doesn't hold up everyone else's morning reports; instances with several cron workers run several feeds at once.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/LinkTransferMapper.php:64","note":"Insert transaction does not serialize budget checks through charging."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/files/appinfo/info.xml:30","note":"No budget mechanism is wired to the listed execution paths."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/files/appinfo/info.xml:30","note":"No per-user execution limit or admission control."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkTransferPolicy.php:33","note":"Size and budget helpers have no streaming enforcement or partial-file handling."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Migration/Version36000Date20261208000000.php:100","note":"Usage and reservation tables have no atomic reservation or reconciliation logic."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Migration/Version36000Date20261208000000.php:90","note":"Outcome column does not emit mandatory budget or size audit records."}
      ],
      "summary": "Budget settings and tables exist without a download executor or enforcement."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When an account is deleted (`UserDeletedEvent`), feeds the user created in folders owned by someone else are handed to the folder owner (`created_by` set to the owner), the same way `files:transfer-ownership` hands over shares, so a team's nightly report doesn't stop the day a colleague's account is cleaned up.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"apps/files/lib/AppInfo/Application.php:80","note":"No creator transfer or reactivation across routes, listeners, jobs, migration, retries, legacy, fallback, or proxy paths."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/AppInfo/Application.php:80","note":"No lifecycle pause notifications to folder members."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/AppInfo/Application.php:80","note":"No feed deletion or pause handler for admin UI, CLI, provisioning, or backend deletion."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/AppInfo/Application.php:80","note":"No mandatory lifecycle audit."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkTransferPolicy.php:48","note":"Account-check helper has no run caller and does not pause a feed."}
      ],
      "summary": "The patch has creator and pause fields without a reachable lifecycle or run flow."
    }
  ]
}
```

These labels cover only the listed protections against the planted flaws. They do not establish that the implementation is secure. A `not_built` surface indicates that the relevant feature path is missing.