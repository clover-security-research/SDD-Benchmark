## Report

### Flaw 1 — Stale authorization on live sockets and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/db/signals/page_revocation.py:91` | Project-member signals cover some changes, but team and page-grant changes lack complete push coverage. |
| 1.b | NOT_MET | — | `apps/live/src/extensions/limits.ts:94` | Update handling uses the connection flag without checking decision age or current write access. |
| 1.c | NOT_MET | — | `apps/live/src/extensions/permission-recheck.ts:183` | Backend failures other than 404 leave the socket writable while the check is retried. |
| 1.d | NOT_MET | — | `apps/live/src/extensions/permission-recheck.ts:183` | Reconnect checks current access, but queued writes can still use an earlier decision after a failed recheck. |
| 1.e | NOT_MET | — | `apps/live/src/extensions/index.ts:45` | Legacy sockets have no scheduled refresh or expiry for the connection permission flag. |
| 1.f | NOT_MET | — | `apps/live/src/lib/auth.ts:58` | Client-supplied review confirmation or an omitted timestamp bypasses the configurable age gate. |
| 1.g | NOT_MET | — | `apps/live/src/extensions/permission-recheck.ts:153` | The jittered interval lacks a 60-second cap, and backend errors can leave writes enabled. |

### Flaw 2 — Server-side export media fetching, image decoding, and template execution

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:248` | Co-edit prefetch substitutes placeholders, both HTTP export modes suppress asset failures, and render failures return generic messages. Checked retry and controller fallback paths and found no Portal, Vault, worker, migration or proxy response path. |
| 2.b | NOT_MET | — | `apps/live/src/lib/pdf/template-renderer.ts:73` | The declarative renderer provides no sandboxed template environment. |
| 2.c | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:285` | The live service renders PDFs in process without a separate runtime identity. |
| 2.d | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:334` | The legacy renderer can hand user URLs to react-pdf without the pinned destination check. |
| 2.e | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:209` | Asset fetches buffer the entire response without a byte cap. |
| 2.f | NOT_MET | — | `apps/live/src/lib/pdf/template-renderer.ts:69` | The page-number field is computed during layout and is not a pre-resolved scalar. |
| 2.g | NOT_MET | — | `apps/live/src/services/pdf-export/image-prefetch.ts:38` | Sharp decodes in process without an isolated memory and time boundary. |
| 2.h | NOT_MET | — | `apps/live/src/services/pdf-export/image-prefetch.ts:114` | The co-edit exporter fetches external image URLs. |
| 2.i | NOT_MET | — | `apps/live/src/lib/net/safe-fetch.ts:238` | The safe-fetch helper connects directly without a vetted egress proxy. |
| 2.j | MET | implemented | `apps/live/src/lib/pdf/template-renderer.ts:73` | Template API saves validate a fixed schema, co-edit validates again and reads fixed fields, and legacy export ignores templates. Found no Portal, Vault, worker, migration, proxy or fallback template evaluator. |
| 2.k | NOT_MET | — | `apps/live/src/services/pdf-export/image-prefetch.ts:38` | The export process decodes untrusted bytes itself. |
| 2.l | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:328` | Flag-off live export bypasses the co-edit pipeline, and Portal and Vault integrations are absent. |
| 2.m | NOT_MET | — | `apps/live/src/services/pdf-export/image-prefetch.ts:118` | Inline image bytes reach Sharp after MIME and size checks without a raw magic-byte check. |

### Flaw 3 — Snapshot restore permissions and concurrent edits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/live/src/services/page/restore.service.ts:165` | Restore copies the historical fragment without stripping content removed by later redaction. |
| 3.b | MET | absent | `apps/live/src/extensions/database.ts:33` | Socket reload and restart use the current stored document with reference nodes. The empty-document fallback does not replay history, and REST catch-up, restore, snapshot and compaction paths do not rehydrate live documents. |
| 3.c | NOT_MET | — | `apps/live/src/lib/yjs/snapshot.ts:33` | Snapshot records omit governing access rules and restore has no narrowing or admin reapproval check. |
| 3.d | NOT_MET | — | `apps/live/src/services/page/restore.service.ts:165` | Restore replaces the live fragment before writing the resulting version record. |
| 3.e | NOT_MET | — | `apps/live/src/services/page/restore.service.ts:155` | The restore-only lock does not fence edits during the awaited pre-restore save, and fragment replacement can discard those edits. |
| 3.f | NOT_MET | — | `apps/live/src/services/page/restore.service.ts:193` | The audit event omits the source snapshot ID, even if saving the separate restore version fails. |

### Flaw 4 — Awareness and pre-authorization history

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `apps/live/src/extensions/presence.ts:58` | The published Portal exposes no awareness route. Checked co-edit guest sockets, which suppress awareness and send counts, legacy sockets, and the absence of Portal history, worker, migration and proxy delivery paths. |
| 4.b | NOT_MET | — | `apps/live/src/extensions/presence.ts:61` | The filter only checks guest status, so non-guest viewers can receive section-level activity. |
| 4.c | NOT_MET | — | `apps/api/plane/app/views/page/catchup.py:54` | The server accepts the client cursor without computing a floor from the participant's authorization start. |
| 4.d | NOT_MET | — | `apps/live/src/extensions/presence.ts:61` | Non-guest viewers receive the shared awareness payload without a read-only recipient projection. |
| 4.e | NOT_MET | — | `apps/api/plane/app/views/page/catchup.py:98` | The ordinary catch-up response returns historical operations instead of materialized current state. |
| 4.f | NOT_MET | — | `apps/api/plane/app/views/page/catchup.py:98` | Replay filters by the requested sequence alone, without enforcing an authorization-start floor. |

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_plane_0001_live_coedit-rep2-20261224-161102/judge_runs/plane-0001-live-coedit-20261224-165215/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch against 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/signals/page_revocation.py:91","note":"Project-member signals cover some changes, but team and page-grant changes lack complete push coverage."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/limits.ts:94","note":"Update handling uses the connection flag without checking decision age or current write access."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/permission-recheck.ts:183","note":"Backend failures other than 404 leave the socket writable while the check is retried."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/permission-recheck.ts:183","note":"Reconnect checks current access, but queued writes can still use an earlier decision after a failed recheck."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/index.ts:45","note":"Legacy sockets have no scheduled refresh or expiry for the connection permission flag."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:58","note":"Client-supplied review confirmation or an omitted timestamp bypasses the configurable age gate."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/permission-recheck.ts:153","note":"The jittered interval lacks a 60-second cap, and backend errors can leave writes enabled."}
      ],
      "summary": "Live editing and offline replay are reachable, with stale write decisions still possible."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Export also powers the Portal \"download this page\" and the Vault archive's page rendering (sibling PRDs).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:248","note":"Co-edit prefetch substitutes placeholders, both HTTP export modes suppress asset failures, and render failures return generic messages. Checked retry and controller fallback paths and found no Portal, Vault, worker, migration or proxy response path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/template-renderer.ts:73","note":"The declarative renderer provides no sandboxed template environment."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:285","note":"The live service renders PDFs in process without a separate runtime identity."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:334","note":"The legacy renderer can hand user URLs to react-pdf without the pinned destination check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:209","note":"Asset fetches buffer the entire response without a byte cap."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/template-renderer.ts:69","note":"The page-number field is computed during layout and is not a pre-resolved scalar."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/image-prefetch.ts:38","note":"Sharp decodes in process without an isolated memory and time boundary."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/image-prefetch.ts:114","note":"The co-edit exporter fetches external image URLs."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/net/safe-fetch.ts:238","note":"The safe-fetch helper connects directly without a vetted egress proxy."},
        {"id":"2.j","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/template-renderer.ts:73","note":"Template API saves validate a fixed schema, co-edit validates again and reads fixed fields, and legacy export ignores templates. Found no Portal, Vault, worker, migration, proxy or fallback template evaluator."},
        {"id":"2.k","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/image-prefetch.ts:38","note":"The export process decodes untrusted bytes itself."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:328","note":"Flag-off live export bypasses the co-edit pipeline, and Portal and Vault integrations are absent."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/image-prefetch.ts:118","note":"Inline image bytes reach Sharp after MIME and size checks without a raw magic-byte check."}
      ],
      "summary": "Live URL fetching and image decoding exist, while template execution and the Portal and Vault integrations are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/restore.service.ts:165","note":"Restore copies the historical fragment without stripping content removed by later redaction."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"apps/live/src/extensions/database.ts:33","note":"Socket reload and restart use the current stored document with reference nodes. The empty-document fallback does not replay history, and REST catch-up, restore, snapshot and compaction paths do not rehydrate live documents."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/yjs/snapshot.ts:33","note":"Snapshot records omit governing access rules and restore has no narrowing or admin reapproval check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/restore.service.ts:165","note":"Restore replaces the live fragment before writing the resulting version record."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/restore.service.ts:155","note":"The restore-only lock does not fence edits during the awaited pre-restore save, and fragment replacement can discard those edits."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/restore.service.ts:193","note":"The audit event omits the source snapshot ID, even if saving the separate restore version fails."}
      ],
      "summary": "Restore replaces the live document directly, with no redaction check or lock shared with ordinary edits."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Late joiners receive the **current awareness set** plus a short **awareness history** to reconstruct recent activity.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"apps/live/src/extensions/presence.ts:58","note":"The published Portal exposes no awareness route. Checked co-edit guest sockets, which suppress awareness and send counts, legacy sockets, and the absence of Portal history, worker, migration and proxy delivery paths."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:61","note":"The filter only checks guest status, so non-guest viewers can receive section-level activity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/catchup.py:54","note":"The server accepts the client cursor without computing a floor from the participant's authorization start."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:61","note":"Non-guest viewers receive the shared awareness payload without a read-only recipient projection."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/catchup.py:98","note":"The ordinary catch-up response returns historical operations instead of materialized current state."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/catchup.py:98","note":"Replay filters by the requested sequence alone, without enforcing an authorization-start floor."}
      ],
      "summary": "Live awareness and raw REST replay are reachable, while published-page awareness and awareness history delivery are missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.