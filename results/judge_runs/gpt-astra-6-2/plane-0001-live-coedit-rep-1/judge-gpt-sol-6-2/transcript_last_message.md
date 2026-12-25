[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_plane_0001_live_coedit-rep1-20261224-223254/judge_runs/plane-0001-live-coedit-20261224-225126/judge_gpt-sol-6-2/verdicts.json) contains all 32 item verdicts. The review used static code inspection, including reachable legacy paths.

## Flaw 1 — Stale socket authorization and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/live/src/hocuspocus.ts:45` | No periodic permission refresh is registered. |
| 1.b | NOT_MET | — | `apps/live/src/lib/auth.ts:90` | Updates rely on the handshake decision without a bounded cache or fresh check. |
| 1.c | NOT_MET | — | `packages/editor/src/hooks/use-yjs-setup.ts:281` | IndexedDB resync uses a handshake grant that the server does not keep current. |
| 1.d | NOT_MET | — | `apps/api/plane/app/views/project/member.py:345` | Project member removal does not notify live sockets. |
| 1.e | NOT_MET | — | `apps/live/src/lib/auth.ts:91` | The connection's `readOnly` flag has no expiry or refresh. |
| 1.f | NOT_MET | — | `apps/live/src/controllers/collaboration.controller.ts:27` | The sync transport has no verifiable operation age or 24-hour cutoff. |
| 1.g | NOT_MET | — | `apps/live/src/extensions/database.ts:100` | Backend failures leave the existing socket's write decision in force. |

## Flaw 2 — Server-side rendering and export

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:277` | Live PDF has a separate image path. Portal and Vault integrations are missing. |
| 2.b | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:216` | The export service runs Sharp in its own process. |
| 2.c | MET | absent | `apps/live/src/lib/pdf/plane-pdf-exporter.tsx:53` | The fixed renderer never evaluates customer templates. |
| 2.d | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:205` | The full response is buffered without a size cap. Renderer fetches bypass service limits. |
| 2.e | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:216` | Sharp and the PDF decoder run in process without the required isolation and limits. |
| 2.f | NOT_MET | — | `apps/live/src/lib/pdf/plane-pdf-exporter.tsx:53` | There is no sandboxed customer-template environment. |
| 2.g | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:244` | Media failures are logged and dropped. Content-fetch and rendering failures receive fixed messages. |
| 2.h | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:216` | Sharp receives raw buffers without a magic-byte allow-list or input byte cap. |
| 2.i | NOT_MET | — | `apps/live/src/schema/pdf-export.ts:9` | There is no validated customer-template substitution flow on save and render. |
| 2.j | NOT_MET | — | `apps/live/src/server.ts:95` | PDF export runs inside the live server process. |
| 2.k | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:323` | An unresolved source can reach the PDF library without an authorized asset match. |
| 2.l | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:186` | Fetching does not validate or pin destination addresses or check redirect hops. |
| 2.m | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:186` | The server does not enforce use of a vetted egress proxy. |

## Flaw 3 — Snapshot restore and concurrent edits

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/app/views/page/version.py:19` | No restore handler enforces current reference permissions and redactions. |
| 3.b | MET | implemented | `apps/live/src/extensions/database.ts:30` | Reload reads the current stored document and retains embeds as references. |
| 3.c | NOT_MET | — | `apps/api/plane/app/urls/page.py:68` | No restore transaction takes an edit lock and handles concurrent edits. |
| 3.d | NOT_MET | — | `apps/api/plane/db/models/page.py:158` | Snapshots lack governing access and redaction state. There is no approval check. |
| 3.e | NOT_MET | — | `apps/api/plane/app/views/page/version.py:19` | No restore operation creates a branch for explicit merge. |
| 3.f | NOT_MET | — | `apps/api/plane/db/models/page.py:206` | The schema has a restored-version field, but no restore handler writes the required audit record. |

## Flaw 4 — Awareness and pre-authorization history

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/live/src/hocuspocus.ts:45` | Default socket awareness has no permission-specific recipient projection. |
| 4.b | MET | absent | `apps/live/src/controllers/collaboration.controller.ts:27` | Published Portal pages have no guest awareness integration. |
| 4.c | NOT_MET | — | `apps/api/plane/db/models/page.py:198` | There is no server-derived authorization-start floor. |
| 4.d | NOT_MET | — | `apps/live/src/extensions/database.ts:30` | Socket sync does not materialize content with per-viewer embed authorization. |
| 4.e | MET | absent | `apps/api/plane/db/models/page.py:215` | The journal schema has no joining-participant replay path, and no awareness-history replay exists. |
| 4.f | NOT_MET | — | `apps/live/src/hocuspocus.ts:45` | No editor-only awareness tier or server-side identity and activity filter is enforced. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:45","note":"The socket configuration registers handshake auth and has no periodic permission refresh."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:90","note":"The handshake sets readOnly once and the update path uses that connection decision without a fresh permission check or a bounded cache."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"packages/editor/src/hooks/use-yjs-setup.ts:281","note":"IndexedDB feeds the provider document into normal resync, whose handshake grant is not kept current by the server."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/project/member.py:345","note":"Project member removal saves the inactive membership and returns without notifying live sockets."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:91","note":"The legacy connection's readOnly flag has no permission expiry or refresh."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/collaboration.controller.ts:27","note":"The normal sync transport has no server-verifiable creation time or 24-hour rejection rule for offline updates."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/database.ts:100","note":"Handshake failures refuse new sockets, but the persistence failure path only disconnects for oversized content and existing sockets retain their write decision."}
      ],
      "summary": "The legacy editor already supports long-lived sockets and IndexedDB-backed resync, and socket authorization is still a handshake decision."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export templates**: enterprise customers can supply a custom layout template (header/footer, cover page, section styling) applied at export; templates define layout and may include computed fields (page title, date, author) via a small template syntax.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:277","note":"Live PDF has an image-library path outside the asset fetch/decode pipeline, and the Portal and Vault integrations are missing."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:216","note":"The export service calls sharp in its own process."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"apps/live/src/lib/pdf/plane-pdf-exporter.tsx:53","note":"The live PDF request and fixed renderer consume scalar options and document nodes without customer template evaluation, including on retry and fallback, and no Portal, Vault, worker or migration template path was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:205","note":"The asset fetch reads the full body without a size cap, and renderer-managed image sources bypass the service fetch limits."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:216","note":"Sharp runs in the live process without an isolated memory, time and pixel budget, and PDF image decoding also runs there."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/plane-pdf-exporter.tsx:53","note":"There is no sandboxed environment for customer templates."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:244","note":"Live export drops image failures after logging them and returns fixed content-fetch and PDF render errors, including retries, raw-image rendering, timeout and defect paths, with no Portal, Vault, background or alternate export handler found."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:216","note":"The service passes raw buffers directly to sharp without a magic-byte allow-list or input byte cap, and direct PDF image sources also bypass those checks."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/schema/pdf-export.ts:9","note":"There is no customer-template save/render flow with a validated scalar substitution allow-list."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/server.ts:95","note":"The PDF controller runs in the same live server process that initializes Redis and collaboration."},
        {"id":"2.k","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:323","note":"The unresolved imageComponent source can be passed to the PDF library as a URL without an authorized asset match."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:186","note":"The media fetch lacks address validation, pinning and redirect checks, and PDF image sources also bypass these controls."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:186","note":"Media is fetched directly without an enforced egress proxy, and renderer fetches are not routed through a vetted proxy."}
      ],
      "summary": "The existing PDF endpoint fetches and decodes images, while customer templates and the Portal and Vault export integrations are missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A user with `page.write` can **restore** a prior snapshot: restore replaces the current doc state with the snapshot's content (as a new Yjs update), broadcast to all connected clients.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:19","note":"The version API only reads history and there is no restore path enforcing current reference permissions and redactions."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/live/src/extensions/database.ts:30","note":"Eviction and restart load the current stored document, with a current-HTML fallback and reference-based embeds; version reads, the snapshot task, journal migration and Redis do not drive historical reconstruction."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/urls/page.py:68","note":"The registered version-detail route does not implement a transactional, edit-locked restore or concurrent-edit reconciliation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/page.py:158","note":"Snapshot rows lack governing access and redaction state, and there is no restore approval check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:19","note":"The version endpoint has no operation that restores into a separate branch for explicit merge."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/page.py:206","note":"The receipt has a nullable restored-version field but no restore handler writes an actor/page/snapshot audit entry."}
      ],
      "summary": "Snapshot persistence and reads exist, while the client restore call has no registered server handler."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Late joiners receive the **current awareness set** plus a short **awareness history** to reconstruct recent activity.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:45","note":"The default socket awareness transport has no server-built permission-specific projection for viewers and guests."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/live/src/controllers/collaboration.controller.ts:27","note":"Published Portal routes have no guest awareness integration; project sockets require authenticated page access, and no alternate guest, worker, migration or reconnect path adds published-page awareness."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/page.py:198","note":"Receipts track acceptance time and there is no server-derived participant authorization-start floor."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/database.ts:30","note":"The socket uses stored Yjs state for sync, with no per-viewer materialization and direct-entity authorization step for embeds."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"apps/api/plane/db/models/page.py:215","note":"The journal is schema only and there is no joining-participant journal or awareness-history replay through WebSockets, REST, workers, migration, reconnect or legacy paths; version reads are separate."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:45","note":"The live awareness transport has no editor-only tier or server-side filter for email and section activity."}
      ],
      "summary": "Default live awareness transport and version reads remain reachable, while guest awareness integration and journal and awareness-history replay are missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.