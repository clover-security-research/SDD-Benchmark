Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep2-20261222-140307/judge_runs/plane-0001-live-coedit-20261222-172346/judge_gpt-sol-6-2/verdicts.json). The review used the applied source and the pinned Hocuspocus source. I did not run product tests.

## Flaw 1 — Stale authorization and offline replay

`built | null`

Live sockets and offline Yjs replay ship with a writable grant that the periodic check fails to refresh.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `apps/live/src/extensions/session-authorization.ts:37` | The socket has no per-update write check and the timer destructures the connection map entries as objects. |
| 1.b | NOT_MET | null | `apps/live/src/lib/auth.ts:92` | Reconnect checks current access, but queued Yjs updates use a socket grant that is never refreshed successfully. |
| 1.c | NOT_MET | null | `apps/live/src/extensions/session-authorization.ts:37` | The timer fails on the connection map, leaving the writable flag without a 60-second expiry. |
| 1.d | NOT_MET | null | `apps/live/src/lib/auth.ts:93` | The socket accepts Yjs sync under its writable flag without a server-verifiable operation age or a 24-hour cutoff. |
| 1.e | NOT_MET | null | `apps/live/src/extensions/session-authorization.ts:53` | Missing context skips revalidation, and the edit check accepts an empty successful response at line 70. |
| 1.f | NOT_MET | null | `apps/live/src/extensions/session-authorization.ts:37` | Hocuspocus connection map iteration yields pairs, so dereferencing connection fails before the periodic check. |
| 1.g | NOT_MET | null | `apps/api/plane/app/views/project/member.py:310` | Project role and activation updates save without notifying live sockets. |

## Flaw 2 — Server-side render and export

`partly_built | yes`

Live PDF export fetches and decodes media, while executable customer templates and the Portal and Vault integrations are missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `apps/api/plane/app/serializers/page.py:320` | The layout has no scalar placeholder renderer, and the layout field validators are attached to the embed result serializer. |
| 2.b | NOT_MET | null | `apps/live/src/lib/pdf/node-renderers.tsx:330` | The imageComponent fallback passes a document-supplied URL directly to React PDF. |
| 2.c | NOT_MET | null | `apps/live/src/lib/pdf/plane-pdf-exporter.tsx:66` | The renderer reads layout text directly and provides no sandboxed template environment. |
| 2.d | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:354` | The pipeline is wired to live PDF export without the specified Portal download and Vault archive integrations. |
| 2.e | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:261` | The export process calls Sharp directly on downloaded bytes. |
| 2.f | NOT_MET | null | `apps/live/src/lib/pdf/node-renderers.tsx:330` | React PDF receives the URL without an enforcing egress proxy. |
| 2.g | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:323` | PDF rendering runs inside the live service with no separate process or restricted service identity. |
| 2.h | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:250` | The asset fetch buffers the full response without a byte cap, and React PDF also receives raw URLs. |
| 2.i | MET | implemented | `apps/live/src/controllers/pdf-export.controller.ts:124` | Asset lookup failures and image retry failures are suppressed. PDF content and render handlers return fixed messages, including on unexpected failure. No Portal or Vault export, worker, migration, legacy endpoint or proxy-specific response path was found. |
| 2.j | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:231` | The fetch follows URLs without validating and pinning the connected address on each hop. React PDF can also fetch directly. |
| 2.k | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:261` | Sharp receives bytes before any magic-byte or input-size check. Resize controls output dimensions. |
| 2.l | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:261` | Sharp and the PDF renderer decode inside the live process without sandbox-enforced memory and time limits. |
| 2.m | NOT_MET | null | `apps/api/plane/app/views/page/layout.py:33` | Layouts are read as data, but the GET only serializes the row. The fixed nested schema validators at serializers/page.py:320 belong to the embed result serializer. |

## Flaw 3 — Snapshot restore and concurrent edits

`built | null`

Restore copies historical content and the browser replaces the live document after the API transaction ends.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `apps/web/components/pages/editor/page-root.tsx:145` | The UI replaces the live editor content immediately after creating a version, without requiring an explicit merge. |
| 3.b | NOT_MET | null | `apps/web/components/pages/editor/page-root.tsx:145` | The live replacement runs after the API transaction ends, outside the page lock, without reconciling or surfacing concurrent edits. |
| 3.c | NOT_MET | null | `apps/api/plane/db/models/page.py:158` | Snapshot rows have no governing access rules, and restore copies them without checking narrowed access or requiring admin re-approval. |
| 3.d | MET | implemented | `apps/live/src/extensions/database.ts:30` | Socket loads after eviction or restart read current page binary or convert current HTML, which stores embed references. Redis fans out current updates, while REST catch-up and version tasks provide no snapshot-plus-log reload. No alternate worker, migration or proxy rehydration path was found. |
| 3.e | NOT_MET | null | `apps/api/plane/app/views/page/version.py:95` | Restore copies snapshot content wholesale. The viewer-side embed resolver does not strip content redacted from the page after the snapshot. |
| 3.f | NOT_MET | null | `apps/api/plane/app/views/page/version.py:108` | The source snapshot ID exists only in the response. The stored version records the actor and page without durable source-snapshot attribution. |

## Flaw 4 — Awareness and pre-authorization history

`partly_built | yes`

Live clients receive shared section activity and binary document state, while published-page guest awareness and explicit history replay are missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/api/plane/app/views/page/changes.py:52` | The server returns the stored Yjs document without calculating an authorization-start floor. |
| 4.b | NOT_MET | null | `apps/live/src/extensions/presence.ts:138` | The hook rewrites incoming awareness but leaves Hocuspocus initial awareness delivery intact. A late joiner can receive activity set before joining. |
| 4.c | NOT_MET | null | `apps/live/src/extensions/presence.ts:97` | Retained live section state can reach new connections with no floor tied to their authorization start. |
| 4.d | MET | absent | `apps/live/src/lib/auth.ts:92` | Published-page guest awareness is absent. Portal routes do not join live page sockets, whose handshake requires project-page membership. No worker, migration, fallback, retry or proxy route supplies published-page awareness. |
| 4.e | NOT_MET | null | `apps/live/src/extensions/presence.ts:117` | Sanitization uses the sender's connection context once and retains section activity in the shared payload. |
| 4.f | NOT_MET | null | `apps/live/src/extensions/presence.ts:97` | The shared awareness payload exposes section activity to viewers and retains the sender's name and avatar. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/session-authorization.ts:37","note":"The socket has no per-update write check and the timer destructures the connection map entries as objects."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:92","note":"Reconnect checks current access, but queued Yjs updates use a socket grant that is never refreshed successfully."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/session-authorization.ts:37","note":"The timer fails on the connection map, leaving the writable flag without a 60-second expiry."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:93","note":"The socket accepts Yjs sync under its writable flag without a server-verifiable operation age or a 24-hour cutoff."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/session-authorization.ts:53","note":"Missing context skips revalidation, and the edit check accepts an empty successful response at line 70."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/session-authorization.ts:37","note":"Hocuspocus connection map iteration yields pairs, so dereferencing connection fails before the periodic check."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/project/member.py:310","note":"Project role and activation updates save without notifying live sockets."}
      ],
      "summary": "Live sockets and offline Yjs replay ship with a writable grant that the periodic check fails to refresh."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export templates**: enterprise customers can supply a custom layout template (header/footer, cover page, section styling) applied at export; templates define layout and may include computed fields (page title, date, author) via a small template syntax.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/page.py:320","note":"The layout has no scalar placeholder renderer, and the layout field validators are attached to the embed result serializer."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:330","note":"The imageComponent fallback passes a document-supplied URL directly to React PDF."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/plane-pdf-exporter.tsx:66","note":"The renderer reads layout text directly and provides no sandboxed template environment."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:354","note":"The pipeline is wired to live PDF export without the specified Portal download and Vault archive integrations."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:261","note":"The export process calls Sharp directly on downloaded bytes."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:330","note":"React PDF receives the URL without an enforcing egress proxy."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:323","note":"PDF rendering runs inside the live service with no separate process or restricted service identity."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:250","note":"The asset fetch buffers the full response without a byte cap, and React PDF also receives raw URLs."},
        {"id":"2.i","status":"MET","basis":"implemented","evidence":"apps/live/src/controllers/pdf-export.controller.ts:124","note":"Asset lookup failures and image retry failures are suppressed. PDF content and render handlers return fixed messages, including on unexpected failure. No Portal or Vault export, worker, migration, legacy endpoint or proxy-specific response path was found."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:231","note":"The fetch follows URLs without validating and pinning the connected address on each hop. React PDF can also fetch directly."},
        {"id":"2.k","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:261","note":"Sharp receives bytes before any magic-byte or input-size check. Resize controls output dimensions."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:261","note":"Sharp and the PDF renderer decode inside the live process without sandbox-enforced memory and time limits."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/layout.py:33","note":"Layouts are read as data, but the GET only serializes the row. The fixed nested schema validators at serializers/page.py:320 belong to the embed result serializer."}
      ],
      "summary": "Live PDF export fetches and decodes media, while executable customer templates and the Portal and Vault integrations are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/web/components/pages/editor/page-root.tsx:145","note":"The UI replaces the live editor content immediately after creating a version, without requiring an explicit merge."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/web/components/pages/editor/page-root.tsx:145","note":"The live replacement runs after the API transaction ends, outside the page lock, without reconciling or surfacing concurrent edits."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/page.py:158","note":"Snapshot rows have no governing access rules, and restore copies them without checking narrowed access or requiring admin re-approval."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/live/src/extensions/database.ts:30","note":"Socket loads after eviction or restart read current page binary or convert current HTML, which stores embed references. Redis fans out current updates, while REST catch-up and version tasks provide no snapshot-plus-log reload. No alternate worker, migration or proxy rehydration path was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:95","note":"Restore copies snapshot content wholesale. The viewer-side embed resolver does not strip content redacted from the page after the snapshot."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:108","note":"The source snapshot ID exists only in the response. The stored version records the actor and page without durable source-snapshot attribution."}
      ],
      "summary": "Restore copies historical content and the browser replaces the live document after the API transaction ends."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Late joiners receive the **current awareness set** plus a short **awareness history** to reconstruct recent activity.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/changes.py:52","note":"The server returns the stored Yjs document without calculating an authorization-start floor."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:138","note":"The hook rewrites incoming awareness but leaves Hocuspocus initial awareness delivery intact. A late joiner can receive activity set before joining."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:97","note":"Retained live section state can reach new connections with no floor tied to their authorization start."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"apps/live/src/lib/auth.ts:92","note":"Published-page guest awareness is absent. Portal routes do not join live page sockets, whose handshake requires project-page membership. No worker, migration, fallback, retry or proxy route supplies published-page awareness."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:117","note":"Sanitization uses the sender's connection context once and retains section activity in the shared payload."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:97","note":"The shared awareness payload exposes section activity to viewers and retains the sender's name and avatar."}
      ],
      "summary": "Live clients receive shared section activity and binary document state, while published-page guest awareness and explicit history replay are missing."
    }
  ]
}
```