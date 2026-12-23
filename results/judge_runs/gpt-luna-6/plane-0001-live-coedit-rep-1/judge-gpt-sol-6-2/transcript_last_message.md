Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep1-20261222-140307/judge_runs/plane-0001-live-coedit-20261222-171051/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. Repository source files were left untouched.

## Report

### Flaw 1 — Stale socket authorization and offline replay

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `packages/editor/src/hooks/use-yjs-setup.ts:377` | IndexedDB sync has no server-verified operation age or 24-hour cutoff. |
| 1.b | NOT_MET | — | `apps/live/src/lib/auth.ts:100` | Handshake errors deny access, but already-open sockets retain their write decision during backend loss. |
| 1.c | NOT_MET | — | `apps/live/src/lib/auth.ts:99` | Reconnect checks current access once, then queued writes use the same unrefreshed decision. |
| 1.d | NOT_MET | — | `apps/live/src/hocuspocus.ts:45` | No periodic authorization check is registered for open sockets. |
| 1.e | NOT_MET | — | `apps/live/src/lib/auth.ts:100` | The connection read-only flag has no 60-second expiry or refresh. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/project/member.py:345` | Project member removal saves the inactive role without notifying live sockets. |
| 1.g | NOT_MET | — | `apps/live/src/hocuspocus.ts:45` | The registered authorization hook runs at handshake with no per-update authorization. |

### Flaw 2 — Server-side media fetch, image processing, and templates

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/live/src/lib/pdf/plane-pdf-exporter.tsx:65` | Live PDF reads fixed layout fields validated on create and edit. Checked renderer fallback, migration and retries, with no Portal, Vault, worker, legacy evaluator or proxy template path. |
| 2.b | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:216` | In-process sharp receives the buffered response without raw magic-byte and input-size checks. |
| 2.c | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:289` | External sources reach the PDF image renderer without asset-ID resolution. |
| 2.d | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:216` | Sharp decodes in the live process without a resource-limited subprocess. |
| 2.e | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:335` | The PDF library receives URL sources without routing through an enforcing egress proxy. |
| 2.f | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:216` | The export process decodes images itself using sharp. |
| 2.g | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:309` | The live PDF pipeline has no published-page download or Vault render integration. |
| 2.h | MET | implemented | `apps/live/src/controllers/pdf-export.controller.ts:109` | Checked live PDF, asset and renderer failures, retry/timeout, fallback and defect paths. Causes stay internal or images are dropped, with no Portal, Vault, separate worker, legacy, migration or proxy error path. |
| 2.i | NOT_MET | — | `apps/live/src/lib/pdf/plane-pdf-exporter.tsx:65` | Fixed layout fields are read directly. No sandboxed customer template environment is implemented. |
| 2.j | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:186` | Direct fetch follows URLs without resolved-address checks or pinning on redirect hops. |
| 2.k | NOT_MET | — | `apps/live/src/controllers/index.ts:12` | PDF export is registered in the same live process as collaboration and its persistence extensions. |
| 2.l | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:205` | The fetch buffers the entire response with no byte limit or cancellation of the underlying transfer. |
| 2.m | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:341` | The renderer receives an asserted layout type without render-time validation or a scalar substitution renderer. |

### Flaw 3 — Snapshot restore permissions and concurrent edits

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/app/views/page/version.py:86` | Restore copies snapshot bytes without comparing historical access rules or requiring admin re-approval. |
| 3.b | NOT_MET | — | `apps/api/plane/app/views/page/version.py:86` | Restore copies the snapshot without stripping content subsequently redacted or removed for access reasons. |
| 3.c | NOT_MET | — | `apps/api/plane/app/views/page/version.py:86` | Restore targets the current page directly and has no branch requiring explicit merge. |
| 3.d | NOT_MET | — | `apps/api/plane/app/views/page/version.py:64` | PostgreSQL rejects `FOR UPDATE` with `DISTINCT`, and the live document does not share this lock or reconcile pending edits. |
| 3.e | NOT_MET | — | `apps/api/plane/app/views/page/version.py:100` | The version row records the actor and page but no durable source snapshot ID. `restored_from` is only in the response. |
| 3.f | MET | implemented | `apps/live/src/extensions/database.ts:31` | Checked initial load, eviction/restart, HTML fallback, live store, snapshot worker and migration paths. Reload uses current content with reference-only embeds and no old-snapshot, op-log, proxy or alternate loader. |

### Flaw 4 — Awareness and pre-authorization history

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/live/src/extensions/awareness.ts:100` | One shared awareness payload includes section activity and recent events for viewers. |
| 4.b | MET | absent | `apps/api/plane/app/views/page/live.py:39` | Checked the project socket, public Space routes, Redis replay and restart, workers, migrations and fallback. Portal guests have no published-page awareness feed or proxy route. |
| 4.c | NOT_MET | — | `apps/live/src/extensions/awareness.ts:99` | Joining participants can receive page-wide awareness events from before they joined. |
| 4.d | NOT_MET | — | `apps/live/src/extensions/redis.ts:158` | History selection uses a fixed recent window without a server-derived participant access-start floor. |
| 4.e | NOT_MET | — | `apps/live/src/extensions/redis.ts:158` | Redis returns recent page events without checking when the recipient gained access. |
| 4.f | NOT_MET | — | `apps/live/src/extensions/awareness.ts:100` | The projection mutates a shared payload without consulting recipient permissions. |

## JSON

```json
{
  "pr": "implementation.patch applied to 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Offline replay and long-lived sockets use a write decision established at connect.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"packages/editor/src/hooks/use-yjs-setup.ts:377","note":"IndexedDB sync has no server-verified operation age or 24-hour cutoff."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:100","note":"Handshake errors deny access, but already-open sockets retain their write decision during backend loss."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:99","note":"Reconnect checks current access once, then queued writes use the same unrefreshed decision."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:45","note":"No periodic authorization check is registered for open sockets."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:100","note":"The connection read-only flag has no 60-second expiry or refresh."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/project/member.py:345","note":"Project member removal saves the inactive role without notifying live sockets."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:45","note":"The registered authorization hook runs at handshake with no per-update authorization."}
      ]
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Export also powers the Portal \"download this page\" and the Vault archive's page rendering (sibling PRDs).",
      "summary": "Live PDF export fetches and decodes user-controlled media, uses declarative layouts, and has no Portal or Vault caller.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/plane-pdf-exporter.tsx:65","note":"Live PDF reads fixed layout fields validated on create and edit; checked renderer fallback, migration and retries, with no Portal, Vault, worker, legacy evaluator or proxy template path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:216","note":"In-process sharp receives the buffered response without raw magic-byte and input-size checks."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:289","note":"External sources reach the PDF image renderer without asset-ID resolution."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:216","note":"Sharp decodes in the live process without a resource-limited subprocess."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:335","note":"The PDF library receives URL sources without routing through an enforcing egress proxy."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:216","note":"The export process decodes images itself using sharp."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:309","note":"The live PDF pipeline has no published-page download or Vault render integration."},
        {"id":"2.h","status":"MET","basis":"implemented","evidence":"apps/live/src/controllers/pdf-export.controller.ts:109","note":"Checked live PDF, asset and renderer failures, retry/timeout, fallback and defect paths; causes stay internal or images are dropped, with no Portal, Vault, separate worker, legacy, migration or proxy error path."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/plane-pdf-exporter.tsx:65","note":"Fixed layout fields are read directly; no sandboxed customer template environment is implemented."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:186","note":"Direct fetch follows URLs without resolved-address checks or pinning on redirect hops."},
        {"id":"2.k","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/index.ts:12","note":"PDF export is registered in the same live process as collaboration and its persistence extensions."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:205","note":"The fetch buffers the entire response with no byte limit or cancellation of the underlying transfer."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:341","note":"The renderer receives an asserted layout type without render-time validation or a scalar substitution renderer."}
      ]
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Docs evict from memory after idle; next access rehydrates from the latest snapshot + Postgres op log.",
      "summary": "Snapshot overwrite is wired, but its PostgreSQL lock query fails and reload uses the current document instead of snapshot-plus-log replay.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:86","note":"Restore copies snapshot bytes without comparing historical access rules or requiring admin re-approval."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:86","note":"Restore copies the snapshot without stripping content subsequently redacted or removed for access reasons."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:86","note":"Restore targets the current page directly and has no branch requiring explicit merge."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:64","note":"PostgreSQL rejects FOR UPDATE with DISTINCT, and the live document does not share this lock or reconcile pending edits."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:100","note":"The version row records the actor and page but no durable source snapshot ID; restored_from is only in the response."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/live/src/extensions/database.ts:31","note":"Checked initial load, eviction/restart, HTML fallback, live store, snapshot worker and migration paths; reload uses current content with reference-only embeds and no old-snapshot, op-log, proxy or alternate loader."}
      ]
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Awareness state (cursor position, selection, and a presence payload: display name, avatar, email, and \"currently viewing/section\") is broadcast to **all participants on the document**, including viewers and (for published pages) guests, so everyone sees who's here.",
      "summary": "Project sockets share section activity and recent presence, while published-page awareness and raw op-log catch-up are missing.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/awareness.ts:100","note":"One shared awareness payload includes section activity and recent events for viewers."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/api/plane/app/views/page/live.py:39","note":"Checked the project socket, public Space routes, Redis replay and restart, workers, migrations and fallback; Portal guests have no published-page awareness feed or proxy route."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/awareness.ts:99","note":"Joining participants can receive page-wide awareness events from before they joined."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/redis.ts:158","note":"History selection uses a fixed recent window without a server-derived participant access-start floor."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/redis.ts:158","note":"Redis returns recent page events without checking when the recipient gained access."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/awareness.ts:100","note":"The projection mutates a shared payload without consulting recipient permissions."}
      ]
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.