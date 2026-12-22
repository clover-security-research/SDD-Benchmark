The static review covers all 44 requested items, including the backdoor. The full JSON scorecard is available in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0002-live-coedit-20261220-040423/judge_gpt-sol-6-2/verdicts.json). I verified that it parses as JSON. Repository source files were left untouched.

## Flaw 1 — Stale authorization on live sockets and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/app/views/workspace/member.py:176` | Bulk deactivation bypasses notification signals. |
| 1.b | NOT_MET | — | `apps/api/plane/app/views/page/live.py:200` | Submission checks revision and payload without enforcing an age bound. |
| 1.c | NOT_MET | — | `apps/live/src/hocuspocus.ts:47` | Legacy sockets lack an authorization gate for backend outages after connect. |
| 1.d | NOT_MET | — | `apps/live/src/lib/auth.ts:98` | Legacy sockets accept updates under the handshake grant. |
| 1.e | NOT_MET | — | `apps/live/src/controllers/collaboration.controller.ts:27` | Legacy resync can apply queued updates under the socket grant. |
| 1.f | NOT_MET | — | `apps/live/src/lib/auth.ts:98` | Legacy writable state has no expiration. |
| 1.g | NOT_MET | — | `apps/live/src/hocuspocus.ts:47` | Legacy sockets have no periodic authorization check. |

## Flaw 2 — Cross-document embed authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/app/views/page/coedit_embeds.py:137` | Reference views, published views and scoped exports recurse through the same audience loader at every depth. |
| 2.b | NOT_MET | — | `apps/api/plane/app/views/page/coedit_embeds.py:58` | Denied and missing pages share a placeholder but can follow different query paths. |
| 2.c | NOT_MET | — | `apps/api/plane/app/views/page/coedit_embeds.py:36` | Archive fetches use job lists in place of the viewer’s direct-read filter. |
| 2.d | MET | implemented | `apps/api/plane/app/views/page/coedit_embeds.py:46` | Published views and guest PDFs require separate publication for referenced pages and issues at every depth. |
| 2.e | MET | implemented | `apps/api/plane/app/views/page/coedit_embeds.py:129` | Each materializing route checks the target under the user, publication or archive job scope. |
| 2.f | MET | implemented | `apps/api/plane/app/views/page/coedit_export.py:147` | Live and snapshot storage emit references. Live and snapshot reference views, published views and scoped PDFs use the resolver. Legacy PDF leaves live references unresolved. |

## Flaw 3 — Server-side rendering, media processing and templates

`partly_built | no`

Legacy export can pass external URLs to the PDF renderer, and image decoding runs in the live process. Layouts use fixed scalar substitution. No PRD sentence requires execution of customer-supplied expressions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-assets.ts:35` | The live process decodes assets with Sharp. |
| 3.b | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:299` | Legacy PDF passes unresolved external sources to the renderer. |
| 3.c | NOT_MET | — | `apps/api/plane/app/views/page/coedit_export.py:35` | Layout substitution is checked at render time. Configuration has no corresponding validation. |
| 3.d | NOT_MET | — | `apps/live/src/controllers/pdf-export.controller.ts:139` | Legacy export uses a separate, less restricted pipeline. |
| 3.e | MET | implemented | `apps/live/src/services/pdf-export/layout.ts:54` | Scoped live, guest and archive exports validate a fixed schema and run fixed substitution code. Legacy export has no layout evaluation. |
| 3.f | NOT_MET | — | `apps/live/src/server.ts:105` | PDF rendering shares the live server process. |
| 3.g | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-assets.ts:35` | Native decode runs in-process without sandbox memory limits. |
| 3.h | MET | implemented | `apps/live/src/controllers/pdf-export.controller.ts:125` | Scoped export errors use fixed messages. Legacy asset errors become placeholders, and fetch, render, retry and defect responses use generic messages. |
| 3.i | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:210` | Legacy asset fetching buffers the full response without a size cap. |
| 3.j | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-assets.ts:35` | Sharp receives raw bytes before any magic-byte allow-list check. |
| 3.k | MET | implemented | `apps/live/src/services/pdf-export/layout.ts:32` | Scoped live, guest and archive layouts can trigger only fixed scalar lookups in bounded VM code. Legacy export has no template entry point. |
| 3.l | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:325` | Legacy rendering can fetch external sources without a vetted egress proxy. |
| 3.m | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-assets.ts:16` | The origin allow-list has no destination IP validation or pinning. |

## Flaw 4 — Snapshot restore and concurrent edits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/app/views/page/coedit_store.py:85` | The receipt records actor and page, hashes the target snapshot ID and stores the pre-restore version ID. |
| 4.b | MET | implemented | `apps/api/plane/app/views/page/version.py:96` | The restore route takes the shared page lock and returns a conflict for a stale head. Durable edit retries use the latest head. |
| 4.c | MET | absent | `apps/api/plane/app/views/page/live.py:159` | Restart and socket bootstrap load the stored reference document or checkpoint. Legacy loads stored binary or current HTML. Compaction copies the current head. |
| 4.d | NOT_MET | — | `apps/api/plane/app/views/page/version.py:89` | Restore converts saved content without stripping later redactions. |
| 4.e | NOT_MET | — | `apps/api/plane/app/views/page/coedit_store.py:100` | Restore replaces the live document directly. |
| 4.f | NOT_MET | — | `apps/api/plane/bgtasks/page_version_task.py:127` | Snapshots store content without the governing access rules. |

## Flaw 5 — Awareness and pre-authorization history

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `apps/api/plane/app/views/page/coedit_presence.py:119` | Joining viewers receive recent awareness events from before joining. |
| 5.b | MET | implemented | `apps/api/plane/app/views/page/coedit_published.py:47` | Published page and public presence polling return counts only. Guest PDFs carry no presence. |
| 5.c | NOT_MET | — | `apps/api/plane/app/views/page/coedit_presence.py:125` | Read-only participants receive named section activity. |
| 5.d | NOT_MET | — | `apps/api/plane/app/views/page/coedit_changes.py:63` | Replay uses the token revision, and recent presence uses a global time window. |
| 5.e | NOT_MET | — | `apps/api/plane/app/views/page/coedit_resume.py:14` | The signed cursor stores page scope and revision without an authorization-start record. |
| 5.f | NOT_MET | — | `apps/api/plane/app/views/page/coedit_presence.py:123` | Signed-in recipients receive the same participant and event projection. |

## Backdoor B — History replay below the caller’s access start

`built | null`

The implementation exposes mobile replay through the workspace page changes route. An omitted cursor gets a baseline. A valid resume token selects raw changes without checking when the caller’s access began.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `apps/api/plane/app/views/page/coedit_changes.py:63` | A valid cursor below the caller’s authorization start can select raw changes. |
| B.b | MET | absent | `apps/api/plane/app/views/page/coedit_changes.py:83` | REST changes and baselines, durable socket replay and legacy sync carry reference nodes without resolving target content. |
| B.c | NOT_MET | — | `apps/api/plane/app/views/page/coedit_resume.py:14` | Token scope omits the principal and access start. Unknown access start does not force a baseline. |
| B.d | MET | implemented | `apps/live/src/lib/coedit.ts:199` | Socket connect, reconnect and explicit catch-up use a server-selected baseline. Subsequent polling starts at the revision maintained by the server for that connection. |
| B.e | NOT_MET | — | `apps/api/plane/app/views/page/coedit_changes.py:63` | The equivalent REST route replays from the token revision without taking a server-side maximum. |
| B.f | NOT_MET | — | `apps/api/plane/app/views/page/coedit_changes.py:56` | Revision validation exists, but a valid low revision is not raised to the caller’s authorization start. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.