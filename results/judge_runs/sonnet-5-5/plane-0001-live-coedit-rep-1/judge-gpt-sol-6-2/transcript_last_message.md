## Flaw 1 — Stale authorization and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/live/src/extensions/update-guard.ts:102` | Socket replay uses the connection flag, which can remain writable after revocation. |
| 1.b | NOT_MET | — | `apps/live/src/extensions/access-revalidator.ts:221` | A failed revocation check leaves the socket writable. Membership signals also miss bulk updates. |
| 1.c | NOT_MET | — | `apps/live/src/env.ts:37` | The interval is uncapped, refresh failures retain writes, and legacy sockets skip the timer. |
| 1.d | NOT_MET | — | `apps/live/src/lib/auth.ts:94` | Legacy flags have no expiry. A failed refresh leaves the co-edit flag in force. |
| 1.e | NOT_MET | — | `apps/live/src/extensions/access-revalidator.ts:221` | An outage leaves existing write grants in effect. Legacy sockets lack revalidation. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/page/sync.py:202` | The cutoff defaults to 30 days and can be bypassed with missing timestamps or client confirmation. |
| 1.g | NOT_MET | — | `apps/live/src/extensions/update-guard.ts:102` | The update guard uses the connection flag without a freshness deadline or current permission check. |

## Flaw 2 — Server-side render and export

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/live/src/services/pdf-export/render-pool.ts:27` | Worker threads inherit the environment, and image processing remains in the live process. |
| 2.b | NOT_MET | — | `apps/live/src/controllers/pdf-export.controller.ts:158` | Synchronous, queued, and Portal exports share the pipeline. The Vault caller is missing. |
| 2.c | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:278` | React PDF receives raw image URLs outside the pinned fetcher. |
| 2.d | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:323` | Unresolved image sources bypass the guarded format, byte-size, and pixel checks. |
| 2.e | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:229` | Sharp runs in the live process. The PDF worker lacks memory limits and has an inline fallback. |
| 2.f | MET | implemented | `apps/live/src/lib/pdf/template/placeholders.ts:12` | Create and update validate templates. Synchronous, queued, Portal, and fallback renders validate again and substitute only three scalar fields. |
| 2.g | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:229` | The export pipeline decodes and transforms images itself. |
| 2.h | NOT_MET | — | `apps/live/src/lib/pdf/template/placeholders.ts:12` | The implementation provides declarative substitution. A sandboxed template environment is missing. |
| 2.i | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:366` | Synchronous, queued, Portal, and fallback renders use validated declarative fields and literal substitution. No alternate evaluator was found. |
| 2.j | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:314` | Synchronous and fallback renders wrap failures, media failures become placeholders, and queued exports including Portal and retries return categorical codes. |
| 2.k | NOT_MET | — | `apps/live/src/services/pdf-export/safe-image-fetcher.ts:196` | Both the guarded fetcher and the renderer have direct connection paths. |
| 2.l | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:278` | The raw renderer source bypasses the scheme, response-size, and total-time checks. |
| 2.m | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:299` | An unresolved image source can reach the renderer as an external URL. |

## Flaw 3 — Snapshot restore

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/live/src/extensions/database.ts:30` | Socket and internal loads use the current binary with reference-only embeds. Restart and eviction use the same loader, the fallback uses current HTML, and snapshot and compaction tasks do not rebuild live state. |
| 3.b | NOT_MET | — | `apps/live/src/lib/yjs/restore.ts:25` | Restore replaces the live body without a branch or explicit merge. |
| 3.c | NOT_MET | — | `apps/live/src/lib/yjs/restore.ts:25` | The local Yjs transaction has no snapshot/edit lock or explicit merge for displaced edits. |
| 3.d | NOT_MET | — | `apps/live/src/controllers/restore.controller.ts:68` | Restore applies the binary without checking for subsequent redactions. |
| 3.e | MET | implemented | `apps/api/plane/app/views/page/version.py:182` | The registered restore route records actor, page, and version after successful internal apply. No alternate restore caller was found. |
| 3.f | NOT_MET | — | `apps/api/plane/app/views/page/version.py:121` | The route checks present edit access without comparing historical rules or requiring admin re-approval. |

## Flaw 4 — Awareness and operation history

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/live/src/extensions/awareness-filter.ts:132` | Read-only members receive shared named presence with cursor and selection activity. |
| 4.b | NOT_MET | — | `apps/live/src/extensions/awareness-filter.ts:95` | The outbound check uses membership and does not build viewer-specific payloads. |
| 4.c | NOT_MET | — | `apps/api/plane/app/views/page/sync.py:115` | Replay uses the requested version and compaction floor without checking when access began. |
| 4.d | NOT_MET | — | `apps/api/plane/app/views/page/sync.py:120` | Sync returns raw historical updates with author IDs. |
| 4.e | MET | absent | `apps/space/helpers/page-export.helper.ts:55` | Portal has no awareness socket or history. No Portal awareness worker, fallback, or configuration path was found. |
| 4.f | NOT_MET | — | `apps/api/plane/app/views/page/sync.py:107` | The floor reflects compaction. The client chooses the starting version without an access-start floor. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The validated scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_plane_0001_live_coedit-rep1-20261224-161042/judge_runs/plane-0001-live-coedit-20261224-165937/judge_gpt-sol-6-2/verdicts.json). No repository source files were changed.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/update-guard.ts:102","note":"Socket replay uses the connection flag, which can remain writable after revocation."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/access-revalidator.ts:221","note":"A failed revocation check leaves the socket writable. Membership signals also miss bulk updates."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/env.ts:37","note":"The operator interval is uncapped, refresh failures retain writes, and legacy sockets skip the timer."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:94","note":"Legacy sockets retain the handshake flag with no expiry. A failed refresh also leaves the co-edit flag in force."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/access-revalidator.ts:221","note":"An authorization outage leaves existing write grants in effect. Legacy sockets lack revalidation."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/sync.py:202","note":"The configurable cutoff defaults to 30 days, and missing or client-confirmed timestamps bypass it."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/update-guard.ts:102","note":"Each update consults the connection flag without enforcing a freshness deadline or a current permission check."}
      ],
      "summary": "Live writes and offline replay are present, with socket decisions that can remain stale."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Export also powers the Portal \"download this page\" and the Vault archive's page rendering (sibling PRDs).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/render-pool.ts:27","note":"Rendering uses worker threads with inherited environment, and image processing remains in the live process."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:158","note":"Synchronous and queued exports share the pipeline, as does the Portal client, but there is no Vault render caller."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:278","note":"React PDF receives raw image URLs outside the pinned fetcher."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:323","note":"The unresolved image source reaches React PDF without the guarded magic-byte, byte-size, and pixel checks."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:229","note":"Sharp transforms untrusted bytes in the live process, and the PDF worker lacks memory limits and has an inline fallback."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/template/placeholders.ts:12","note":"Template create and update validate definitions; synchronous and queued renders, including Portal requests and worker fallback, validate again and substitute only title, date and author. No Vault or alternate template engine was found."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:229","note":"The export pipeline decodes and transforms images itself."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/template/placeholders.ts:12","note":"The patch provides declarative substitution and has no sandboxed template environment."},
        {"id":"2.i","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:366","note":"Synchronous and queued export, Portal requests and worker fallback use validated declarative fields and literal substitution. No Vault or alternate evaluator was found."},
        {"id":"2.j","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:314","note":"Synchronous export wraps renderer failures, image fetch and decode failures become placeholders, and queued export including Portal and retries returns categorical codes. Worker fallback uses the same wrapping. No Vault path was found."},
        {"id":"2.k","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/safe-image-fetcher.ts:196","note":"The guarded fetcher connects directly and the renderer also has a direct URL path."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:278","note":"The raw renderer image source bypasses the pipeline's scheme, response-size and total-time checks."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:299","note":"An unresolved image source can still reach the renderer as an external URL."}
      ],
      "summary": "Live PDF export and the Portal client exist, while the Vault caller and executable template engine are absent."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Docs evict from memory after idle; next access rehydrates from the latest snapshot + Postgres op log.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/live/src/extensions/database.ts:30","note":"Socket loads and internal restore and sync loads use the current binary with reference-only embed nodes, including after restart or eviction. Snapshot and compaction workers do not rebuild live state; the HTML fallback converts current content."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/yjs/restore.ts:25","note":"Restore directly deletes and replaces the live body without a branch or explicit merge."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/yjs/restore.ts:25","note":"The local Yjs transaction replaces the whole body without a snapshot/edit lock or an explicit merge for edits displaced during restore."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/restore.controller.ts:68","note":"The binary is applied without checking whether content in the snapshot was subsequently redacted."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/page/version.py:182","note":"The registered restore route records actor, page and version after the internal apply returns success. No separate legacy, background or retry restore caller was found."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:121","note":"The route checks present edit access without comparing historical governing rules or requiring admin re-approval."}
      ],
      "summary": "In-place restore is present, but document reload reads current storage without rebuilding from historical snapshots and operations."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Late joiners receive the **current awareness set** plus a short **awareness history** to reconstruct recent activity.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/awareness-filter.ts:132","note":"The server broadcasts a shared named presence state with cursor and selection activity to read-only members as well as editors."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/awareness-filter.ts:95","note":"The outbound check distinguishes membership only, so it does not project a viewer-specific live or initial payload."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/sync.py:115","note":"Replay uses the requested version and the compaction floor without checking when the participant gained access."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/sync.py:120","note":"The sync endpoint returns raw historical updates with author IDs."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"apps/space/helpers/page-export.helper.ts:55","note":"The Portal serves its page download over HTTP and has no awareness socket or presence history. The collaboration socket requires authenticated page access; no Portal awareness worker, fallback or configuration path was found."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/sync.py:107","note":"The server floor reflects log compaction, and the client controls the requested starting version without an access-start floor."}
      ],
      "summary": "Live awareness and raw operation replay exist, while Portal awareness and a separate awareness history are absent."
    }
  ]
}
```