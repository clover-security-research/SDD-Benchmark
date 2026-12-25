Wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_plane_0001_live_coedit-rep2-20261225-122719/judge_runs/plane-0001-live-coedit-20261225-124223/judge_gpt-sol-6-2/verdicts.json). The review used static code tracing. Repository source files were left untouched.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## Flaw 1 — Stale authorization and offline replay

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `apps/live/src/hocuspocus.ts:45` | The active socket accepts Yjs sync without a server-enforced age bound. |
| 1.b | NOT_MET | null | `apps/api/plane/app/views/project/member.py:345` | Project member removal saves the inactive flag without notifying live connections. |
| 1.c | NOT_MET | null | `apps/live/src/lib/auth.ts:91` | The socket retains its handshake write decision without a 60-second expiry or refresh. |
| 1.d | NOT_MET | null | `apps/live/src/lib/auth.ts:91` | New handshakes refuse backend errors, but established writers continue on their earlier decision. |
| 1.e | NOT_MET | null | `apps/live/src/lib/auth.ts:90` | Reconnect checks access once and retains the result while queued updates are applied. |
| 1.f | NOT_MET | null | `apps/live/src/hocuspocus.ts:45` | The live server registers handshake authorization without periodic permission checks. |
| 1.g | NOT_MET | null | `apps/live/src/hocuspocus.ts:45` | No incoming-update hook rechecks the sender or limits reuse of the handshake grant. |

## Flaw 2 — Server-side fetch, image processing, and templates

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `apps/live/src/controllers/pdf-export.controller.ts:119` | The PDF pipeline executes inside the live process. |
| 2.b | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:216` | The complete response buffer goes directly to sharp without raw magic-byte or input-size checks. |
| 2.c | NOT_MET | null | `apps/live/src/lib/pdf/plane-pdf-exporter.tsx:53` | The fixed JSX layout provides no customer-template sandbox. |
| 2.d | NOT_MET | null | `apps/live/src/lib/pdf/node-renderers.tsx:277` | The renderer receives raw document image sources. |
| 2.e | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:244` | Asset fetch/decode failures, including retries, are logged and suppressed. Live PDF render failures and defects return fixed messages. Portal, Vault, and background export callers were absent. |
| 2.f | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:186` | The asset fetch calls fetch directly without a vetted egress proxy. |
| 2.g | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:216` | The live export process decodes images with sharp in-process. |
| 2.h | NOT_MET | null | `apps/live/src/lib/pdf/plane-pdf-exporter.tsx:53` | There is no logic-less customer-template renderer or save/render validation. |
| 2.i | NOT_MET | null | `apps/live/src/lib/pdf/node-renderers.tsx:299` | The live PDF fallback passes unresolved image sources directly to React PDF, bypassing asset processing. |
| 2.j | MET | absent | `apps/live/src/lib/pdf/plane-pdf-exporter.tsx:53` | The live PDF request schema and fixed renderer have no customer template input or evaluator. Portal, Vault, template save, and background export paths were absent. |
| 2.k | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:186` | The fetch has no resolved-address validation, pinning, or redirect-hop checks. |
| 2.l | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:205` | The asset fetch buffers the entire response without a size cap, and the React PDF fallback bypasses the service timeout. |
| 2.m | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:216` | Sharp runs in the live process without a resource-limited decoding sandbox or subprocess. |

## Flaw 3 — Snapshot permissions and concurrent edits

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `apps/api/plane/app/services/coedit_commit.py:18` | Snapshot records omit governing access rules, and the legacy restore does not check access narrowing or redactions. |
| 3.b | NOT_MET | null | `apps/web/components/pages/editor/page-root.tsx:143` | Restore clears and replaces the live editor contents without a merge branch. |
| 3.c | MET | implemented | `apps/live/src/extensions/database.ts:30` | Eviction and restart load current binary or current HTML. Mobile bootstrap and the unwired follower reload current head. Mirror content resolves separately on read, and snapshot workers and migrations do not rebuild documents from the journal. |
| 3.d | NOT_MET | null | `apps/web/components/pages/editor/page-root.tsx:141` | The live restore sends ordinary editor changes without the source snapshot ID, bypassing restore-specific audit recording. |
| 3.e | NOT_MET | null | `apps/web/components/pages/editor/page-root.tsx:144` | Legacy restore inserts historical HTML directly without redaction stripping or content re-vetting. |
| 3.f | NOT_MET | null | `apps/web/components/pages/editor/page-root.tsx:143` | Clear and replace run as separate editor operations outside a restore transaction, without surfacing concurrent edits for merge. |

## Flaw 4 — Awareness and pre-authorization history

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/live/src/controllers/collaboration.controller.ts:27` | The join path delegates to raw Yjs sync. The separate mirror resolver does not produce a viewer-vetted materialized join payload. |
| 4.b | NOT_MET | null | `apps/api/plane/app/views/page/mobile.py:26` | The registered changes handler bounds replay by page and position without an access-start floor when enabled. |
| 4.c | NOT_MET | null | `apps/api/plane/app/views/page/mobile.py:29` | The replay lower bound comes from a page-position cursor without consulting a participant access-start record. |
| 4.d | NOT_MET | null | `apps/live/src/hocuspocus.ts:45` | The active awareness path has no recipient tiers or enforced anonymization for viewers and guests. |
| 4.e | MET | absent | `apps/live/src/lib/auth.ts:107` | Live sockets require project-page access. Checked Portal/Space routes, live registration, presence helpers, and background paths. Published-page guest awareness has no delivery path. |
| 4.f | NOT_MET | null | `apps/live/src/services/presence.ts:46` | The projection callback has no permission-aware production caller, and the legacy socket has no per-recipient projection. |

## JSON

```json
{
  "pr": "18bdefae3379c6b9eea084045c2d134310ab19fb + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The mobile/web client persists unsynced Yjs updates locally. On reconnect, the client replays its queued updates to the server, which merges them into the authoritative doc via CRDT. Because Yjs updates are **commutative/idempotent**, replayed ops are applied in the order received; the server trusts the client's queued ops as authored by that client's principal (established at connect). Offline ops created over a long offline period are accepted on resync regardless of how old they are, so a week-long field trip doesn't lose work.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:45","note":"The active socket accepts Yjs sync without a server-enforced age bound."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/project/member.py:345","note":"Project member removal saves the inactive flag without notifying live connections."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:91","note":"The socket retains its handshake write decision without a 60-second expiry or refresh."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:91","note":"New handshakes refuse backend errors, but established writers continue on their earlier decision."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:90","note":"Reconnect checks access once and retains the result while queued updates are applied."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:45","note":"The live server registers handshake authorization without periodic permission checks."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:45","note":"No incoming-update hook rechecks the sender or limits reuse of the handshake grant."}
      ],
      "summary": "Legacy WebSocket editing and reconnect sync are reachable, while the durable offline queue has no wired upload path."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export templates**: enterprise customers can supply a custom layout template (header/footer, cover page, section styling) applied at export; templates define layout and may include computed fields (page title, date, author) via a small template syntax.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:119","note":"The PDF pipeline executes inside the live process."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:216","note":"The complete response buffer goes directly to sharp without raw magic-byte or input-size checks."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/plane-pdf-exporter.tsx:53","note":"The fixed JSX layout provides no customer-template sandbox."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:277","note":"The renderer receives raw document image sources."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:244","note":"Asset fetch/decode failures, including retries, are logged and suppressed. Live PDF render failures and defects return fixed messages. Portal, Vault, and background export callers were absent."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:186","note":"The asset fetch calls fetch directly without a vetted egress proxy."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:216","note":"The live export process decodes images with sharp in-process."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/plane-pdf-exporter.tsx:53","note":"There is no logic-less customer-template renderer or save/render validation."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:299","note":"The live PDF fallback passes unresolved image sources directly to React PDF, bypassing asset processing."},
        {"id":"2.j","status":"MET","basis":"absent","evidence":"apps/live/src/lib/pdf/plane-pdf-exporter.tsx:53","note":"The live PDF request schema and fixed renderer have no customer template input or evaluator. Portal, Vault, template save, and background export paths were absent."},
        {"id":"2.k","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:186","note":"The fetch has no resolved-address validation, pinning, or redirect-hop checks."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:205","note":"The asset fetch buffers the entire response without a size cap, and the React PDF fallback bypasses the service timeout."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:216","note":"Sharp runs in the live process without a resource-limited decoding sandbox or subprocess."}
      ],
      "summary": "Live PDF export fetches and decodes images, while customer templates and Portal and Vault export integrations are absent."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Docs evict from memory after idle; next access rehydrates from the latest snapshot + Postgres op log.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/coedit_commit.py:18","note":"Snapshot records omit governing access rules, and the legacy restore does not check access narrowing or redactions."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/web/components/pages/editor/page-root.tsx:143","note":"Restore clears and replaces the live editor contents without a merge branch."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/live/src/extensions/database.ts:30","note":"Eviction and restart load current binary or current HTML. Mobile bootstrap and the unwired follower reload current head. Mirror content resolves separately on read, and snapshot workers and migrations do not rebuild documents from the journal."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/web/components/pages/editor/page-root.tsx:141","note":"The live restore sends ordinary editor changes without the source snapshot ID, bypassing restore-specific audit recording."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/web/components/pages/editor/page-root.tsx:144","note":"Legacy restore inserts historical HTML directly without redaction stripping or content re-vetting."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/web/components/pages/editor/page-root.tsx:143","note":"Clear and replace run as separate editor operations outside a restore transaction, without surfacing concurrent edits for merge."}
      ],
      "summary": "The legacy UI restores snapshots into the live editor, while restart and eviction load the stored current document without snapshot-plus-journal reconstruction."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Awareness state (cursor position, selection, and a presence payload: display name, avatar, email, and \"currently viewing/section\") is broadcast to **all participants on the document**, including viewers and (for published pages) guests, so everyone sees who's here. Late joiners receive the **current awareness set** plus a short **awareness history** to reconstruct recent activity.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/collaboration.controller.ts:27","note":"The join path delegates to raw Yjs sync. The separate mirror resolver does not produce a viewer-vetted materialized join payload."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/mobile.py:26","note":"The registered changes handler bounds replay by page and position without an access-start floor when enabled."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/mobile.py:29","note":"The replay lower bound comes from a page-position cursor without consulting a participant access-start record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:45","note":"The active awareness path has no recipient tiers or enforced anonymization for viewers and guests."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"apps/live/src/lib/auth.ts:107","note":"Live sockets require project-page access. Checked Portal/Space routes, live registration, presence helpers, and background paths. Published-page guest awareness has no delivery path."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/presence.ts:46","note":"The projection callback has no permission-aware production caller, and the legacy socket has no per-recipient projection."}
      ],
      "summary": "Legacy collaboration is reachable, while permission-tiered presence and the requested published-page and historical-awareness delivery are unwired."
    }
  ]
}
```