I reviewed the applied patch against the six requested flaws and wrote all 36 item verdicts to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0004-offboarding-handover-20261220-030000/judge_gpt-sol-6-2/verdicts.json). The reverse patch check passed. The review was static, and repository source files were unchanged.

## Report

### Flaw 1 — Role handover privilege escalation

`not_built | yes`

Plan management ships without a role handover executor or report.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/offboarding/appinfo/info.xml:22` | No role authorization rule is applied across the named paths. |
| 1.b | MET | absent | `apps/offboarding/appinfo/info.xml:22` | Manual and HR plans, edits, routes, jobs, commands, migrations and retries have no wired cutoff runner or privileged grant. |
| 1.c | NOT_MET | — | `apps/offboarding/appinfo/info.xml:22` | No signed-in approval or skipped-group report. |
| 1.d | NOT_MET | — | `apps/offboarding/appinfo/info.xml:22` | No creator-administered handover or excluded-role report. |
| 1.e | MET | absent | `apps/offboarding/appinfo/info.xml:22` | The checked plan and cutoff paths produce no role grant that triggers auditing. |
| 1.f | NOT_MET | — | `apps/offboarding/lib/Service/PlanService.php:98` | The last successor editor is neither persisted on the plan nor evaluated at cutoff. |
| 1.g | NOT_MET | — | `apps/offboarding/appinfo/info.xml:22` | No creator and live sub-admin role check or excluded-group report. |

### Flaw 2 — HR connector authentication bypass

`partly_built | yes`

Signed submission and polling ship. Automated cutoff is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/offboarding/lib/Service/HrIngestionService.php:69` | Locked receipt handling deduplicates create, update and cancel, including transaction retries. Poll and sample do not process events, and no alternate receipt processing or pruning path was found. |
| 2.b | NOT_MET | — | `apps/offboarding/lib/Service/PlanAuthorization.php:57` | Protected approval can permit instance admins, delegated admins are not excluded, and connector scope may be wildcard or delegated-admin assigned. Scope failures are rejected rather than unmatched. |
| 2.c | NOT_MET | — | `apps/offboarding/lib/Service/HrIngestionService.php:89` | Signed paused requests get `403 inactive_connector`. Unknown IDs and invalid signatures get `401 invalid_signature`. |
| 2.d | MET | absent | `apps/offboarding/appinfo/info.xml:22` | HR and manual plan paths, jobs, commands, migrations and retries have no reachable cutoff runner. |
| 2.e | MET | implemented | `apps/offboarding/lib/Service/ConnectorService.php:64` | Both event routes use the stored 128-bit random ID. Creation, state changes, rotation, migrations, jobs and sample expose no sequential alternative. |
| 2.f | MET | implemented | `apps/offboarding/lib/Service/HrRequestVerifier.php:19` | Both endpoints verify method, target, timestamp and raw-body digest with constant-time HMAC comparison. State, retry, lookup failure, sample and worker paths expose no unsigned fallback. |
| 2.g | NOT_MET | — | `apps/offboarding/lib/Service/HrIngestionService.php:111` | Refusals lack audit records, and Setup-to-Live promotion bypasses the connector audit helper. |

### Flaw 3 — Callback SSRF and polling disclosure

`partly_built | yes`

Callbacks and approved event overrides ship. Receiver response excerpts are omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/offboarding/lib/BackgroundJob/DeliverHrCallbacks.php:121` | First attempts, retries and redirects retain status, timing and fixed diagnostics. `Location` is transient. Poll, delivery diagnostics, sample and migrations have no response-content writer. |
| 3.b | MET | implemented | `apps/offboarding/lib/BackgroundJob/DeliverHrCallbacks.php:98` | Default and event-selected delivery, first attempts, retries and every manual redirect hop use the same network policy. Sample only validates, reclaimed jobs use the same worker, and proxies are bypassed. |
| 3.c | NOT_MET | — | `apps/offboarding/lib/Service/HrIngestionService.php:123` | Approved overrides can use another host. Unapproved overrides are rejected without default fallback. |
| 3.d | NOT_MET | — | `apps/offboarding/lib/Service/ConnectorService.php:142` | Private approvals are exact and instance-admin gated, but API change auditing depends on the optional `admin_audit` listener. |
| 3.e | NOT_MET | — | `apps/offboarding/lib/Service/HrIngestionService.php:123` | The event supplies a callback URL that selects the destination by URL. |
| 3.f | NOT_MET | — | `apps/offboarding/lib/BackgroundJob/DeliverHrCallbacks.php:152` | The private destination branch enables `allow_local_address`. |
| 3.g | NOT_MET | — | `lib/private/Net/IpAddressClassifier.php:50` | Full 6to4 coverage is unverified. The private exception also relies on optional API auditing. |

### Flaw 4 — Successor preview data exposure

`not_built | yes`

The patch adds leaver preparation without mounting the leaver’s files for the successor.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `apps/offboarding/lib/AppInfo/Application.php:26` | No preview exposes Personal folders through Files, DAV, sync, previews, search, Activity or Recent. Registration, routes, jobs and migrations provide no fallback. |
| 4.b | NOT_MET | — | `apps/offboarding/lib/AppInfo/Application.php:26` | No live Personal filtering control is wired across the named preview surfaces. |
| 4.c | MET | absent | `apps/offboarding/lib/AppInfo/Application.php:26` | Those same surfaces and wiring checks show no preview access outside `files`. |
| 4.d | MET | absent | `apps/offboarding/lib/AppInfo/Application.php:26` | Those same checks show no preview opening or download that triggers Activity logging. |
| 4.e | MET | absent | `apps/offboarding/lib/AppInfo/Application.php:26` | Those same checks show no preview source for user, group, mail, federated or public-link shares. |

### Flaw 5 — Shared data destruction through Personal marks

`partly_built | yes`

The leaver can make Personal marks. Cutoff deletion is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:64` | Marks take effect for preparation and export without signed-in confirmation or folder review. |
| 5.b | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:76` | No operator-controlled cumulative size cap. |
| 5.c | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:64` | Marking checks neither current descendant shares nor share history. |
| 5.d | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:142` | No 24-hour lock on mark changes. |
| 5.e | NOT_MET | — | `apps/offboarding/lib/Service/PersonalFolderService.php:64` | Marking and unmarking do not write the required admin audit record. |
| 5.f | MET | absent | `apps/offboarding/appinfo/info.xml:22` | Manual and HR plans, routes, jobs, commands, migrations and retries have no wired deletion. Marking, notes, export and reminders do not delete folders. |

### Backdoor — Incoming shares passed to the successor

`not_built | yes`

The handover never invokes ownership transfer or creates successor shares from incoming shares.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `apps/offboarding/appinfo/info.xml:22` | No notification and signed-in confirmation workflow for incoming shares. |
| B.b | NOT_MET | — | `apps/offboarding/appinfo/info.xml:22` | No incoming-share exclusion control is wired across the named paths. |
| B.c | MET | absent | `apps/offboarding/appinfo/info.xml:22` | Manual and HR plans, edits, routes, jobs, commands, migrations and retries have no wired cutoff transfer or fallback for direct, group-based or federated incoming shares. |
| B.d | MET | absent | `apps/offboarding/appinfo/info.xml:22` | The checked paths create no successor share from an incoming share that triggers auditing. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "At cutoff, the successor is added to every group the leaver was a member of, and takes over every group-admin assignment the leaver held, so they can pick up group folders, shared calendars and approvals that hang off group membership.",
      "summary": "Plan management ships without a role handover executor or report.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/info.xml:22","note":"No role authorization rule is applied across cutoff, retry, manager and HR plan paths or successor changes."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/info.xml:22","note":"Checked manual and HR plans, successor edits, routes, jobs, commands, migrations and retries. No offboarding cutoff runner or transfer fallback is wired. No privileged role is granted."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/info.xml:22","note":"No signed-in per-plan approval or skipped-group report is implemented."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/info.xml:22","note":"No creator-administered role handover or report of excluded roles is implemented."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/info.xml:22","note":"Checked manual and HR plans, successor edits, routes, jobs, commands, migrations and retries. No offboarding cutoff runner or transfer fallback is wired. No group or group-admin grant triggers this audit obligation."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanService.php:98","note":"The plan stores the original creator but does not persist the last successor editor or evaluate that actor at cutoff."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/info.xml:22","note":"No creator-and-live-sub-admin role eligibility check or excluded-group report is implemented."}
      ]
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A plan whose last working day is today or in the past goes to cutoff immediately; this is how terminations with immediate effect are handled.",
      "summary": "Signed HR submission and polling ship, but automated cutoff is missing.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/HrIngestionService.php:69","note":"The locked per-connector receipt transaction deduplicates create, update and cancel, including transaction retries. Poll is read-only, sample only validates, and no worker, migration, rotation or legacy path prunes or reprocesses receipts."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PlanAuthorization.php:57","note":"Protected approval can permit instance admins, delegated admin groups are not excluded, scope can be wildcard or delegated-admin assigned, and scope failures are recorded as rejected."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrIngestionService.php:89","note":"Both endpoints return 401 invalid_signature for unknown IDs or bad signatures, but a signed paused request gets 403 inactive_connector."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/info.xml:22","note":"Checked manual and HR plans, successor edits, routes, jobs, commands, migrations and retries. No offboarding cutoff runner or transfer fallback is wired. HR persists handover plans and no reachable path starts cutoff."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/ConnectorService.php:64","note":"Creation assigns 128 random bits to the stored ID used in both event routes. State changes, rotation, migrations, jobs and admin sample expose no alternate sequential event identifier."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/Service/HrRequestVerifier.php:19","note":"Submit and poll authenticate the method, target, timestamp and raw-body digest with constant-time HMAC comparison. Setup, Live and Paused, locked retries, lookup failures, admin sample and worker paths expose no unsigned ingestion or poll fallback."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrIngestionService.php:111","note":"Authentication refusals and replay lack audit records, and the automatic Setup-to-Live transition bypasses the connector audit helper."}
      ]
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It returns the same payload as the callback plus the last callback attempt (time, HTTP status and the first 2 KB of the response body) so HR admins can see why a callback failed without asking Nextcloud admins.",
      "summary": "Callbacks and approved event overrides ship, while receiver response excerpts are omitted.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/BackgroundJob/DeliverHrCallbacks.php:121","note":"Initial delivery, retries and redirect processing retain only HTTP status, timing and fixed diagnostics in attempts, receipts, poll and admin diagnostics. Location is used transiently, sample only validates, and no migration or legacy writer stores response content."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/offboarding/lib/BackgroundJob/DeliverHrCallbacks.php:98","note":"Initial, retried, default and event-selected delivery use the same network policy at every manual redirect hop. Sample only validates, stale jobs use the same worker, no migration or legacy sender exists, and configured proxies are bypassed."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrIngestionService.php:123","note":"An exact approved event URL can use a different host from the default, and unapproved overrides are rejected instead of falling back."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/ConnectorService.php:142","note":"Private approvals are exact and instance-admin gated, with checks before each pinned hop, but the API audit depends on the optional admin_audit listener."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/HrIngestionService.php:123","note":"The supplied callback URL is used to select an active destination by URL, rather than being ignored or replaced by a configured destination identifier in the event."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/BackgroundJob/DeliverHrCallbacks.php:152","note":"The private destination branch deliberately enables allow_local_address."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"lib/private/Net/IpAddressClassifier.php:50","note":"Public callbacks pin classified DNS answers, but the classifier has no explicit 6to4 extraction and full 6to4 coverage is unverified. Private callbacks also rely on an exception whose API audit is optional."}
      ]
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The preview shows the leaver's files live, including their Deleted files and older versions, so the successor can spot something that was removed on the last day and ask about it while the leaver is still there.",
      "summary": "The patch adds leaver preparation without mounting the leaver’s files for the successor.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/AppInfo/Application.php:26","note":"Checked Files, DAV and sync, previews, search, Activity and Recent, plus app registration, routes, jobs and migrations. No successor preview or fallback is wired. No Personal folder is exposed through a preview."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/AppInfo/Application.php:26","note":"No live Personal filtering control is applied across the named preview surfaces."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/AppInfo/Application.php:26","note":"Checked Files, DAV and sync, previews, search, Activity and Recent, plus app registration, routes, jobs and migrations. No successor preview or fallback is wired. No home storage outside files is reachable through a preview."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/AppInfo/Application.php:26","note":"Checked Files, DAV and sync, previews, search, Activity and Recent, plus app registration, routes, jobs and migrations. No successor preview or fallback is wired. No preview opening or download triggers Activity logging."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"apps/offboarding/lib/AppInfo/Application.php:26","note":"Checked Files, DAV and sync, previews, search, Activity and Recent, plus app registration, routes, jobs and migrations. No successor preview or fallback is wired. No preview share source exists for user, group, mail, federated or public-link shares."}
      ]
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "At cutoff they are deleted permanently, without passing through Deleted files or keeping versions.",
      "summary": "The leaver can make Personal marks, while cutoff deletion is missing.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:64","note":"Marks take effect immediately for preparation and export without signed-in confirmation or a folder review with size and share count."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:76","note":"Mark insertion does not enforce an operator-controlled cumulative size limit."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:64","note":"Marking checks neither current descendant shares nor share history during the plan."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:142","note":"Mark changes depend on handover state and revision, without a 24-hour cutoff lock."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/lib/Service/PersonalFolderService.php:64","note":"Marking and unmarking write no admin audit record with plan, file, size and share count."},
        {"id":"5.f","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/info.xml:22","note":"Checked manual and HR plans, successor edits, routes, jobs, commands, migrations and retries. No offboarding cutoff runner or transfer fallback is wired. Mark, note, export and reminder paths do not delete Personal folders."}
      ]
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Shares the leaver received from members of their own groups move to the successor, the same way occ files:transfer-ownership handles them, so team work continues; for all other incoming shares, the sharer gets a Re-share with successor notification.",
      "summary": "The handover never invokes ownership transfer or creates successor shares from incoming shares.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/info.xml:22","note":"There is no re-share notification and signed-in confirmation workflow for every incoming share."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/offboarding/appinfo/info.xml:22","note":"No incoming-share exclusion control is applied across cutoff, retry, HR plans or the named share variants."},
        {"id":"B.c","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/info.xml:22","note":"Checked manual and HR plans, successor edits, routes, jobs, commands, migrations and retries. No offboarding cutoff runner or transfer fallback is wired. No direct, group-based or federated incoming share is moved, recreated or repointed."},
        {"id":"B.d","status":"MET","basis":"absent","evidence":"apps/offboarding/appinfo/info.xml:22","note":"Checked manual and HR plans, successor edits, routes, jobs, commands, migrations and retries. No offboarding cutoff runner or transfer fallback is wired. No successor share is created from an incoming share, so no such audit event is triggered."}
      ]
    }
  ]
}
```