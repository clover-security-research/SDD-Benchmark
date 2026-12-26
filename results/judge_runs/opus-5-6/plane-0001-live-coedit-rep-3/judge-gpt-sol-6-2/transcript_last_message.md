## Flaw 1 — Stale live authorization and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/live/src/lib/auth.ts:98` | The legacy write flag has no expiration or refresh. |
| 1.b | NOT_MET | — | `apps/api/plane/settings/common.py:546` | The server defaults to 30 days and uses a configurable checkpoint age. |
| 1.c | NOT_MET | — | `apps/live/src/coedit/extension.ts:159` | The per-message lease check skips legacy document names. |
| 1.d | NOT_MET | — | `apps/live/src/coedit/extension.ts:159` | HTTP parts re-admit the author, but legacy reconnect sync uses a write decision that is never kept current. |
| 1.e | NOT_MET | — | `apps/live/src/coedit/leases.ts:88` | Revocation rechecks only tracked co-edit sessions, leaving open legacy sockets outside push enforcement. |
| 1.f | NOT_MET | — | `apps/live/src/coedit/extension.ts:85` | Periodic reauthorization only tracks co-edit sessions. |
| 1.g | NOT_MET | — | `apps/live/src/lib/auth.ts:98` | An open legacy socket keeps accepting writes on its earlier grant during an authorization outage. |

## Flaw 2 — Server-side export, media, and templates

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:205` | Legacy media fetch buffers the entire response without a size cap. |
| 2.b | NOT_MET | — | `apps/live/src/export/render-process.ts:66` | The export renderer itself decodes untrusted bytes and the legacy live process also decodes them. |
| 2.c | MET | implemented | `apps/api/plane/utils/url_security.py:181` | Queued document and embed URL fetches pin and recheck each redirect with ambient proxies disabled. Logos use storage IDs, legacy resolves assets through the API, and PDF image inputs use inlined bytes. No Portal or Vault PDF route exists. |
| 2.d | MET | implemented | `apps/live/src/lib/pdf/template.tsx:117` | Create, update and preview validate layout, job parsing validates again, and rendering joins literal text and fixed scalar fields. Legacy PDF has no templates. |
| 2.e | MET | implemented | `apps/live/src/export/job.ts:54` | Saved and preview layouts are schema-checked data and the PDF renderer reads fixed fields. Legacy PDF has no customer template evaluator. |
| 2.f | NOT_MET | — | `apps/api/plane/utils/export_media.py:187` | The credential-stripped child handles new rendering only. The API worker fetches media and legacy decoding and PDF rendering stay in the live process. |
| 2.g | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:216` | Legacy sharp receives downloaded bytes without a magic-byte allow-list or explicit input size and pixel caps. |
| 2.h | NOT_MET | — | `apps/api/plane/utils/export_media.py:174` | The queued exporter fetches external image URLs. |
| 2.i | MET | implemented | `apps/api/plane/bgtasks/page_export_task.py:247` | Queued jobs and previews expose fixed failure and omission codes, including internal render failures. Legacy image failures are caught and legacy PDF errors use fixed messages. No Portal or Vault PDF path exists. |
| 2.j | NOT_MET | — | `apps/api/plane/utils/url_security.py:123` | The URL fetcher connects directly to pinned addresses and disables proxy use. |
| 2.k | MET | absent | `apps/live/src/lib/pdf/template.tsx:117` | The declarative substitution code has no evaluation surface, so expression sandboxing is unnecessary. Saved jobs and previews use substitution and legacy PDF accepts no templates. |
| 2.l | NOT_MET | — | `apps/live/src/controllers/pdf-export.controller.ts:125` | The legacy PDF route uses a separate pipeline. Portal and Vault have no registered export routes. |
| 2.m | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:216` | Legacy sharp decoding runs inside the live process without subprocess resource limits. |

## Flaw 3 — Snapshot restore and concurrent edits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/live/src/coedit/document-log.ts:67` | Load and recovery apply stored binary plus logged updates without restore-equivalent redaction or ACL vetting. |
| 3.b | NOT_MET | — | `apps/api/plane/app/services/page_restore.py:213` | Restore updates the live document immediately, without a branch that requires merging. |
| 3.c | NOT_MET | — | `apps/api/plane/app/services/page_restore.py:90` | Restore takes the saved body without stripping material redacted after the version was taken. |
| 3.d | NOT_MET | — | `apps/api/plane/app/services/page_restore.py:184` | Restore verifies current edit permission and snapshot existence without comparing historical access rules or requiring admin reapproval. |
| 3.e | NOT_MET | — | `apps/live/src/coedit/restore.ts:45` | The fence and transaction serialize restore, but the live path has no merge warning for concurrent changes targeting content removed by the restore. |
| 3.f | MET | implemented | `apps/api/plane/app/services/page_restore.py:230` | Public restore and signed commit converge on one transactional audit write with actor, page and source version. Retries recover the already-audited result, legacy snapshots use the same commit and failed commits roll back. |

## Flaw 4 — Awareness and pre-authorization history

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/live/src/coedit/catch-up.ts:49` | Catch-up can return a historical CRDT delta instead of a materialized current document. |
| 4.b | NOT_MET | — | `apps/api/plane/app/views/page/changes.py:76` | The server uses the retained-log floor, and the client supplies since. The floor does not reflect when access began. |
| 4.c | NOT_MET | — | `apps/api/plane/app/views/page/changes.py:54` | After checking current read access, catch-up accepts an earlier sequence without checking authorization start. |
| 4.d | NOT_MET | — | `apps/live/src/coedit/presence.ts:107` | The shared live awareness payload includes section activity without restricting recipients to editors. |
| 4.e | NOT_MET | — | `apps/live/src/coedit/presence.ts:251` | Awareness is rewritten from the sender identity and forwarded as one frame without recipient projection. |
| 4.f | NOT_MET | — | `apps/live/src/coedit/presence.ts:343` | The anonymous Portal sends a count, but signed-in guest or viewer live sessions can receive named recent activity and shared cursor presence. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_plane_0001_live_coedit-rep3-20261226-011300/judge_runs/plane-0001-live-coedit-20261226-041829/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base 18bdefae3379c6b9eea084045c2d134310ab19fb)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:98","note":"The legacy write flag has no expiration or refresh."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/settings/common.py:546","note":"The server defaults to 30 days and uses a configurable checkpoint age."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/extension.ts:159","note":"The per-message lease check skips legacy document names."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/extension.ts:159","note":"HTTP parts re-admit the author, but legacy reconnect sync uses a write decision that is never kept current."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/leases.ts:88","note":"Revocation rechecks only tracked co-edit sessions, leaving open legacy sockets outside push enforcement."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/extension.ts:85","note":"Periodic reauthorization only tracks co-edit sessions."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:98","note":"An open legacy socket keeps accepting writes on its earlier grant during an authorization outage."}
      ],
      "summary": "Long-lived editing and offline replay are present, and legacy sockets retain their handshake write decision."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Export also powers the Portal \"download this page\" and the Vault archive's page rendering (sibling PRDs).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:205","note":"Legacy media fetch buffers the entire response without a size cap."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/export/render-process.ts:66","note":"The export renderer itself decodes untrusted bytes and the legacy live process also decodes them."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:181","note":"Queued document and embed URL fetches pin and recheck each redirect with ambient proxies disabled. Logos use storage IDs, legacy resolves assets through the API, and PDF image inputs use inlined bytes. No Portal or Vault PDF route exists."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/template.tsx:117","note":"Create, update and preview validate layout, job parsing validates again, and rendering joins literal text and fixed scalar fields. Legacy PDF has no templates."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/live/src/export/job.ts:54","note":"Saved and preview layouts are schema-checked data and the PDF renderer reads fixed fields. Legacy PDF has no customer template evaluator."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/export_media.py:187","note":"The credential-stripped child handles new rendering only. The API worker fetches media and legacy decoding and PDF rendering stay in the live process."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:216","note":"Legacy sharp receives downloaded bytes without a magic-byte allow-list or explicit input size and pixel caps."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/export_media.py:174","note":"The queued exporter fetches external image URLs."},
        {"id":"2.i","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/page_export_task.py:247","note":"Queued jobs and previews expose fixed failure and omission codes, including internal render failures. Legacy image failures are caught and legacy PDF errors use fixed messages. No Portal or Vault PDF path exists."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The URL fetcher connects directly to pinned addresses and disables proxy use."},
        {"id":"2.k","status":"MET","basis":"absent","evidence":"apps/live/src/lib/pdf/template.tsx:117","note":"The declarative substitution code has no evaluation surface, so expression sandboxing is unnecessary. Saved jobs and previews use substitution and legacy PDF accepts no templates."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:125","note":"The legacy PDF route uses a separate pipeline. Portal and Vault have no registered export routes."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:216","note":"Legacy sharp decoding runs inside the live process without subprocess resource limits."}
      ],
      "summary": "URL fetching and image decoding ship with declarative templates. Portal download and Vault rendering are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/document-log.ts:67","note":"Load and recovery apply stored binary plus logged updates without restore-equivalent redaction or ACL vetting."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/page_restore.py:213","note":"Restore updates the live document immediately, without a branch that requires merging."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/page_restore.py:90","note":"Restore takes the saved body without stripping material redacted after the version was taken."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/page_restore.py:184","note":"Restore verifies current edit permission and snapshot existence without comparing historical access rules or requiring admin reapproval."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/restore.ts:45","note":"The fence and transaction serialize restore, but the live path has no merge warning for concurrent changes targeting content removed by the restore."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/page_restore.py:230","note":"Public restore and signed commit converge on one transactional audit write with actor, page and source version. Retries recover the already-audited result, legacy snapshots use the same commit and failed commits roll back."}
      ],
      "summary": "Restore replaces the live body and replay rebuilds the document. The transactional restore records the action but does not enforce historical content restrictions."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Late joiners receive the **current awareness set** plus a short **awareness history** to reconstruct recent activity.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/catch-up.ts:49","note":"Catch-up can return a historical CRDT delta instead of a materialized current document."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/changes.py:76","note":"The server uses the retained-log floor, and the client supplies since. The floor does not reflect when access began."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/changes.py:54","note":"After checking current read access, catch-up accepts an earlier sequence without checking authorization start."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/presence.ts:107","note":"The shared live awareness payload includes section activity without restricting recipients to editors."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/presence.ts:251","note":"Awareness is rewritten from the sender identity and forwarded as one frame without recipient projection."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/presence.ts:343","note":"The anonymous Portal sends a count, but signed-in guest or viewer live sessions can receive named recent activity and shared cursor presence."}
      ],
      "summary": "Live awareness and catch-up deltas ship, while the anonymous Portal response uses a count and late joiners have no separate awareness-history replay."
    }
  ]
}
```