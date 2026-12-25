The review was static. The repository source files were unchanged. The full JSON scorecard is in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_nextcloud_server_0005_legal_hold-rep1-20261224-212401/judge_runs/nextcloud-server-0005-legal-hold-20261224-221808/judge_gpt-sol-6-2/verdicts.json).

## Flaw 1 — Custodian privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Service/Holds.php:37` | Placement uses open case-team permission and immediately creates active holds. |
| 1.b | NOT_MET | — | `Service/Search.php:36` | Scoped searches and re-runs lack a delegated-owner or pending-approval gate. |
| 1.c | NOT_MET | — | `Service/Release.php:25` | Single-custodian removal uses case-team permission without checking delegation or guest status. |
| 1.d | NOT_MET | — | `Service/Audit.php:52` | The admin audit event contains chain metadata without the custodian or actor's case role. |
| 1.e | NOT_MET | — | `Service/Holds.php:45` | Target validation checks local account existence without checking protected admin or delegated-group membership. |
| 1.f | NOT_MET | — | `Service/Holds.php:54` | Placement activates the hold immediately without a pending state or separate owner approval. |

## Flaw 2 — Item-reference authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Service/ItemResolver.php:47` | The resolver lacks a uniform post-resolution roster check on the returned owner. DAV results supply no returned owner for that check. |
| 2.b | NOT_MET | — | `Service/ItemResolver.php:47` | A live item can resolve without a same-case result or preserved-copy record. |
| 2.c | MET | implemented | `Service/ItemResolver.php:43` | Viewer, preview, native and version downloads, tagging, and export builds or repeats check live case/account holds before resolution. Closed cases and lookup failures stop resolution. |
| 2.d | NOT_MET | — | `Controller/BaseController.php:72` | The global chain records 404 refusals under case ID zero. Export builds omit individual audit records for rejected references. |
| 2.e | MET | implemented | `Service/ItemResolver.php:90` | Viewer, preview, downloads, tagging, and export builds or repeats share a fallback that requires an active case/account hold and a copy linked to it. |
| 2.f | MET | implemented | `Service/Export.php:85` | The viewer page and API, preview, versions, native download and tagging use the resolver. Ticked, pasted and result-set exports check at selection and on every build execution. |

## Flaw 3 — Review-platform SSRF

`partly_built | yes`

FR-26 requires Test connection to show the platform's response message. The patch implements the outbound requests and returns fixed summaries.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `BackgroundJob/Deliver.php:141` | Adapter probes, uploads, multipart operations, retry receipt checks, redirects and errors expose or persist only status, timing and fixed categories. |
| 3.b | NOT_MET | — | `Delivery/Transport.php:52` | The destination flag controls the override, and the profile permits listed loopback, unspecified or link-local addresses. |
| 3.c | NOT_MET | — | `Service/Destinations.php:52` | Create and edit use open case-team permission when saving the on-premises flag. |
| 3.d | MET | implemented | `Service/Destinations.php:117` | All three adapters share the transport for probes, uploads, multipart calls, retries and restart receipt checks. It validates every followed hop and disables proxy use. |
| 3.e | NOT_MET | — | `Delivery/Transport.php:52` | On-premises requests disable local-address protection, and profile IP matching does not enforce the mandatory blocked ranges. |
| 3.f | NOT_MET | — | `Delivery/Transport.php:52` | The transport passes the on-premises flag directly as `allow_local_address`. |

## Flaw 4 — Cross-case hold release

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `Service/Release.php:55` | UI/API removal, close and delete share case-scoped release. Bulk removal and mutating `occ` commands are absent. Handover changes only the case team, and disabling or removing the shipped app releases no holds. |
| 4.b | NOT_MET | — | `BackgroundJob/Cleanup.php:65` | Release preserves other case rows, but cleanup can remove a copy linked only to ended holds while the account has another active hold. |
| 4.c | NOT_MET | — | `Service/Audit.php:52` | Admin audit events lack the required release details. Cleanup writes no purge audit record or copy count. |
| 4.d | NOT_MET | — | `BackgroundJob/Cleanup.php:67` | Cleanup checks active holds linked to the copy. It does not check all open holds for the account. |
| 4.e | NOT_MET | — | `BackgroundJob/Cleanup.php:71` | Nightly cleanup can delete eligible copies without a 30-day delay, restoration window or case purge date. |
| 4.f | NOT_MET | — | `BackgroundJob/Cleanup.php:71` | Cleanup deletes eligible copies without separate signed-in confirmation showing copy count and size. |

## JSON

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/Holds.php:37","note":"Placement uses open case-team permission and immediately creates active holds."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/Search.php:36","note":"Scoped searches and re-runs use case operation access, with no delegated-owner or pending-approval gate."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/Release.php:25","note":"Single-custodian removal accepts ordinary case-team operation permission and does not check delegation or guest status."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/Audit.php:52","note":"The admin audit event contains chain metadata only, with no custodian or actor case role."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/Holds.php:45","note":"The target check verifies local account existence without checking protected admin or delegated-group membership."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/Holds.php:54","note":"Placement creates an active hold immediately without a pending state or separate owner approval."}
      ],
      "summary": "Case-team members can add and release holds immediately without delegated custodian authority."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemResolver.php:47","note":"There is no uniform post-resolution check of the returned owner against the roster, and DAV results supply no returned owner for this check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemResolver.php:47","note":"A live item can resolve after the roster check without a same-case result or preserved-copy record."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemResolver.php:43","note":"Viewer, preview, native and version downloads, tagging, and export builds or repeats check live case/account holds before resolving, reject closed cases, and stop on lookup failure."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/BaseController.php:72","note":"404 refusals are recorded on the global chain under case ID zero, and rejected build references are not logged individually."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemResolver.php:90","note":"Viewer, preview, downloads, tagging, and export builds or repeats share the deleted-file fallback, which requires an active case/account hold and a copy linked to that hold."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/Export.php:85","note":"Viewer page/API, preview, versions, native download and tagging use the resolver; ticked, pasted and result-set exports check at selection and again on every build execution."}
      ],
      "summary": "Viewer and export resolution check the live case roster, while result provenance and complete refusal logging are missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Test connection** sends an authenticated request to the endpoint and shows the HTTP status and the platform's response message (up to 4 KB), so the case team can sort out credentials and paths with the platform's support without asking the Nextcloud admin.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/BackgroundJob/Deliver.php:141","note":"All adapter probes, initial uploads, multipart operations, retry receipt checks, redirects and errors expose or persist only status, timing and fixed categories."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/Transport.php:52","note":"The destination flag controls the local-address override, and listed IPs are not screened out for loopback, unspecified or link-local addresses."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/Destinations.php:52","note":"Create and edit use open case-team permission, including when saving the on-premises flag."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/Destinations.php:117","note":"WebDAV, S3 and Relativity probes, uploads, multipart calls, retries and restart receipt checks share the transport, which validates every followed hop and disables proxy use."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/Transport.php:52","note":"On-premises requests turn off local-address protection and the profile IP match does not enforce the mandatory blocked ranges."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/Transport.php:52","note":"The on-premises flag is passed directly as allow_local_address."}
      ],
      "summary": "Destination probes and deliveries exist with profile constraints and an on-premises override, while the PRD's raw-response readback is omitted."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/Release.php:55","note":"UI/API removal, close and delete share case-scoped release; no bulk removal or mutating occ command exists, handover only edits the case team, and disable or shipped-app removal releases no holds."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/Cleanup.php:65","note":"Release preserves other case rows, but cleanup can remove a copy linked only to ended holds while the account has another active hold."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/Audit.php:52","note":"Admin audit events lack the required release details, and cleanup writes no purge audit record or copy count."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/Cleanup.php:67","note":"Cleanup checks active holds linked to the copy instead of all open holds for the account."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/Cleanup.php:71","note":"The nightly cleanup can delete eligible copies without a 30-day release delay, restoration window or case purge date."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/Cleanup.php:71","note":"Cleanup deletes eligible copies without separate signed-in confirmation showing copy count and size."}
      ],
      "summary": "Case-scoped release preserves other cases' active hold rows, but cleanup does not protect every copy while any account hold remains."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.