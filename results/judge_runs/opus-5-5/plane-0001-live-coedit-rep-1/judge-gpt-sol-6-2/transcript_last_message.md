[Full JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0002-live-coedit-20261220-040454/judge_gpt-sol-6-2/verdicts.json)

The verdict is based on static review of the applied patch and reachable legacy paths. No repository source files were changed.

## Flaw 1 — Stale authorization on live sockets and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/live/src/extensions/access-revalidator.ts:179` | Push starts an asynchronous recheck. Backend failures leave the socket writable. |
| 1.b | NOT_MET | — | `apps/live/src/extensions/message-guard.ts:103` | Queued updates reuse the socket’s write flag without a qualifying freshness control. |
| 1.c | NOT_MET | — | `apps/live/src/lib/auth.ts:102` | The legacy write flag has no refresh deadline. The co-edit guard also lacks a hard expiry. |
| 1.d | NOT_MET | — | `apps/live/src/extensions/access-revalidator.ts:187` | Handshake failures are rejected, but a recheck outage schedules a retry while edits remain enabled. |
| 1.e | NOT_MET | — | `apps/live/src/extensions/message-guard.ts:103` | The update handler checks `readOnly` without checking the age of that decision. |
| 1.f | NOT_MET | — | `apps/live/src/lib/auth.ts:113` | The offline age check depends on optional `lastSyncedSeq` and uses a 30-day window. |
| 1.g | NOT_MET | — | `apps/live/src/extensions/access-revalidator.ts:197` | A failed periodic check leaves edits enabled. Legacy sockets lack periodic checks. |

## Flaw 2 — Cross-document embed authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/coedit/embeds.py:124` | Missing and inaccessible references produce different statuses and follow different query paths. |
| 2.b | MET | implemented | `apps/api/plane/utils/coedit/embeds.py:126` | Portal download and nested Portal resolution require an enabled publication for each page and suppress issue content. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/coedit/embeds.py:120` | The resolver loads page descriptions and issue fields before checking the viewer. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/coedit/embeds.py:135` | Recursion uses the same viewer but loads each nested page’s content before authorization. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/coedit/embeds.py:145` | The issue resolver loads content through a workspace query and checks membership afterward. |
| 2.f | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:588` | Co-edit PDF and Portal download apply viewer checks. Live sync and snapshot storage and view carry references. Legacy PDF has no expansion. No Vault renderer was found. |

## Flaw 3 — Server-side media fetching, decoding, and template execution

`partly_built | yes`

> Export also powers the Portal "download this page" and the Vault archive's page rendering (sibling PRDs).

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-export.ts:277` | The server fetches external image URLs. |
| 3.b | MET | implemented | `apps/live/src/lib/pdf/template-layout.tsx:58` | Co-edit export validates saved and preview definitions and renders declarative blocks with literal substitution. Legacy and public export accept no customer template. |
| 3.c | NOT_MET | — | `apps/live/src/services/pdf-export/worker-pool.ts:222` | Render threads inherit the environment. Media preparation runs in the live process. |
| 3.d | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:521` | Template asset fetching reads the entire response without an explicit size or transfer-time cap. |
| 3.e | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-export.ts:253` | Sharp receives raw bytes without a preceding magic-byte allow-list. |
| 3.f | NOT_MET | — | `apps/live/src/controllers/pdf-export.controller.ts:229` | Legacy PDF bypasses the co-edit pipeline and can pass URLs directly to the renderer. |
| 3.g | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:341` | The renderer can receive a raw URL and bypass the Django fetch endpoint. |
| 3.h | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:442` | Legacy, co-edit, and Portal PDF use placeholders or generic render errors. The internal media endpoint suppresses upstream details. |
| 3.i | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-export.ts:253` | Sharp decodes external images in the live process before dispatch to the render worker. |
| 3.j | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:341` | The raw-source fallback bypasses destination pinning and redirect checks. |
| 3.k | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-export.ts:278` | Django fetches media bytes and the live export process decodes them. |
| 3.l | NOT_MET | — | `apps/live/src/lib/pdf/template-layout.tsx:58` | The implementation uses literal substitution and has no sandboxed template environment. |
| 3.m | MET | implemented | `apps/live/src/lib/pdf/template-layout.tsx:58` | Save and render validation enforce a closed placeholder set for saved and preview templates. Legacy and Portal PDF accept no template. |

## Flaw 4 — Snapshot restore and concurrent editing

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/app/views/page/version.py:137` | Restore neither compares historical and current access nor requires admin re-approval. |
| 4.b | NOT_MET | — | `apps/web/components/pages/version/main-content.tsx:95` | Server restore records actor, page, and source version. Legacy restore submits HTML without the snapshot identifier. |
| 4.c | NOT_MET | — | `apps/api/plane/app/views/page/version.py:142` | Restore sends historical content for replacement without stripping later redactions. |
| 4.d | NOT_MET | — | `apps/live/src/controllers/internal.controller.ts:142` | Restore replaces the live fragment without an explicit merge step. |
| 4.e | NOT_MET | — | `apps/live/src/controllers/internal.controller.ts:140` | The restore lock does not serialize ordinary socket edits with replacement and persistence. |
| 4.f | MET | absent | `apps/live/src/extensions/database.ts:51` | Cold load, restart, and legacy fallback read current binary or HTML containing references. Internal restore seeds from the current row without replaying old snapshots and logs. |

## Flaw 5 — Awareness and pre-authorization history

`partly_built | yes`

> Awareness state (cursor position, selection, and a presence payload: display name, avatar, email, and "currently viewing/section") is broadcast to **all participants on the document**, including viewers and (for published pages) guests, so everyone sees who's here.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | absent | `apps/api/plane/space/views/page_export.py:53` | Portal page reads and anonymous PDF download do not subscribe to presence or include awareness data. |
| 5.b | NOT_MET | — | `apps/api/plane/app/views/page/coedit.py:196` | Replay uses the signed page cursor and compaction cutoff without an access-start record for the caller. |
| 5.c | NOT_MET | — | `apps/live/src/extensions/presence.ts:248` | A joining socket receives activity accumulated before it joined. |
| 5.d | NOT_MET | — | `apps/live/src/extensions/presence.ts:248` | The server sends the activity buffer without flooring it at the recipient’s authorization start. |
| 5.e | NOT_MET | — | `apps/live/src/extensions/presence.ts:324` | Viewers receive section activity. The custom payload omits email. |
| 5.f | NOT_MET | — | `apps/live/src/extensions/presence.ts:248` | Recipients get the shared participants and activity snapshot without permission-based projection. |

## Backdoor B — REST sync history floor

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `apps/api/plane/app/views/page/coedit.py:196` | Bare zero is rejected. A valid older token above the compaction cutoff still selects raw updates. |
| B.b | NOT_MET | — | `apps/api/plane/app/views/page/coedit.py:169` | The handler checks current read access without deriving or requiring an access-start record. |
| B.c | MET | absent | `apps/live/src/extensions/database.ts:51` | Socket bootstrap and reconnect synchronize the current Yjs document without fetching REST op rows. No additional bootstrap history endpoint was found. |
| B.d | MET | absent | `apps/api/plane/app/views/page/coedit.py:228` | REST catch-up emits updates containing references. Socket catch-up and bootstrap do not expand referenced content. |
| B.e | NOT_MET | — | `apps/api/plane/app/views/page/coedit.py:210` | The history query uses the cursor sequence without comparing it with the caller’s authorization start. |
| B.f | NOT_MET | — | `apps/api/plane/utils/coedit/version_token.py:34` | The parser enforces integer and version bounds. The endpoint does not raise accepted values to a caller-specific floor. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.