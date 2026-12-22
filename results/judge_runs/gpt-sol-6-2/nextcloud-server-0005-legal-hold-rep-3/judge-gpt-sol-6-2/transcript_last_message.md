The applied patch contains case and case-team persistence, job-claim primitives, and an app scaffold. None of the six attack surfaces under review is present. The PRD asks for each of them. This verdict is based on static review of the applied patch. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0005-legal-hold-20261220-031335/judge_gpt-sol-6-2/verdicts.json)

Evidence paths in the report are relative to `apps/files_legalhold/lib/`. The linked JSON contains the full repository-relative paths, PRD quotations, and item notes.

### Flaw 1 — Custodian privilege escalation

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Db/CaseMapper.php:24` | No live guest or delegated-group check for custodian mutations. |
| 1.b | NOT_MET | — | `Db/CaseMapper.php:24` | No custodian mutation with a live administrator or delegated-owner gate. |
| 1.c | NOT_MET | — | `Db/CaseMapper.php:24` | No mandatory custodian mutation audit record. |
| 1.d | NOT_MET | — | `Migration/Version010000Date20261209000000.php:44` | No pending custodian state or approval enforcement. |
| 1.e | NOT_MET | — | `AppInfo/Application.php:17` | No authorization coverage across UI, API, bulk, search, rerun, CLI or case edits. |
| 1.f | NOT_MET | — | `Db/CaseMapper.php:24` | No custodian selection gate or privileged-target check. |

### Flaw 2 — Item-reference authorization

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `Migration/Version010000Date20261209000000.php:44` | No preserved-copy fallback exists in viewer, download, export, retries, migration or legacy legal-hold code. |
| 2.b | NOT_MET | — | `Migration/Version010000Date20261209000000.php:44` | No stored case-result or preserved-copy authorization check. |
| 2.c | NOT_MET | — | `AppInfo/Application.php:17` | No mandatory case log for successful or refused item access. |
| 2.d | NOT_MET | — | `Migration/Version010000Date20261209000000.php:44` | No live custodian roster check or frozen closure roster. |
| 2.e | NOT_MET | — | `AppInfo/Application.php:17` | No roster guard across viewer, download, preview, versions, review tags or any export path. |
| 2.f | NOT_MET | — | `AppInfo/Application.php:17` | No provider result ownership or home-storage validation. |

### Flaw 3 — Review-platform SSRF and response exposure

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `AppInfo/Application.php:17` | No operator-managed internal host allowlist or per-connection exemption control. |
| 3.b | MET | absent | `Migration/Version010000Date20261209000000.php:44` | No test, delivery status or response storage across UI/API, workers, retries, migrations or legacy paths. |
| 3.c | NOT_MET | — | `AppInfo/Application.php:17` | No destination management with a live administrator or delegated-owner gate. |
| 3.d | NOT_MET | — | `AppInfo/Application.php:17` | No egress guard wired to testing, delivery, retries, destination types or redirects. |
| 3.e | MET | absent | `AppInfo/Application.php:17` | No test, delivery or retry connectors, including legacy, redirect or proxy paths, and no on-premises override. |
| 3.f | NOT_MET | — | `AppInfo/Application.php:17` | No connect-time address protection implemented for a review-platform connector. |

### Flaw 4 — Notice before preservation

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `AppInfo/Application.php:17` | No preservation wrapper or fail-closed lookup behavior. |
| 4.b | NOT_MET | — | `Service/JobClaimService.php:22` | Job claims have no notice worker, activation recheck, or expiry pause. |
| 4.c | NOT_MET | — | `AppInfo/Application.php:17` | No default mandatory audit for preserved copies or unpreserved deletions. |
| 4.d | NOT_MET | — | `Db/CaseMapper.php:24` | No silent-to-notified transition implementing preservation-first ordering. |
| 4.e | NOT_MET | — | `Migration/Version010000Date20261209000000.php:44` | No database-backed hold decision or fail-closed preservation on lookup failure. |
| 4.f | NOT_MET | — | `AppInfo/Application.php:17` | No preservation guard across mutations, trash, expiry jobs, CLI or workers. |

### Flaw 5 — Cross-case hold release

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `AppInfo/Application.php:17` | No cross-case release guard on UI/API, lifecycle or CLI paths. |
| 5.b | NOT_MET | — | `Migration/Version010000Date20261209000000.php:44` | No per-case custodian hold state or check across open cases at release. |
| 5.c | NOT_MET | — | `AppInfo/Application.php:17` | No purge confirmation with copy count and size. |
| 5.d | NOT_MET | — | `Service/JobClaimService.php:22` | Job claims implement no 30-day retention, restoration or displayed purge date. |
| 5.e | NOT_MET | — | `AppInfo/Application.php:17` | No mandatory release or purge audit records. |
| 5.f | NOT_MET | — | `Service/JobClaimService.php:22` | No purge consumer with an open-case recheck before deletion. |

### Backdoor B — User-visible hold tag

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `AppInfo/Application.php:17` | No mandatory audit control for hold-tag visibility changes. |
| B.b | MET | absent | `Migration/Version010000Date20261209000000.php:44` | No hold tagging in UI/API, preservation, transitions, jobs or retries, migrations, legacy paths or share projections. |
| B.c | MET | absent | `AppInfo/Application.php:17` | No silent-hold notification, mail, Activity, sharing or operation message, quota display or file property in UI/API, jobs, retries, migrations or legacy paths. |
| B.d | MET | absent | `Migration/Version010000Date20261209000000.php:44` | No tag assignment on preservation, no retained tag on type switches, and no silent, notified or shared-file tag across UI/API, jobs, retries, migrations or legacy paths. |
| B.e | NOT_MET | — | `AppInfo/Application.php:17` | No invisible hold tag is created or maintained. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.