The 44-item scorecard is saved in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0002-live-coedit-20261220-040421/judge_gpt-sol-6-2/verdicts.json). I reviewed the applied code statically and made no repository changes.

## Report

### Flaw 1 · Live authorization and offline replay

`built | null`

Journal commits reauthorize, while writable legacy sockets retain their handshake decision.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/live/src/lib/auth.ts:96` | Legacy IndexedDB and reconnect replay can use a socket whose handshake write decision stays cached. |
| 1.b | NOT_MET | — | `apps/live/src/hocuspocus.ts:53` | Legacy writable sockets accept updates without consulting authorization again during outages. |
| 1.c | NOT_MET | — | `apps/live/src/hocuspocus.ts:48` | The socket hooks do not periodically reauthorize every connection. |
| 1.d | NOT_MET | — | `apps/live/src/lib/auth.ts:96` | The legacy writable flag has no 60-second expiry or refresh. |
| 1.e | NOT_MET | — | `apps/live/src/hocuspocus.ts:53` | Legacy updates bypass the message hook before any current write check. |
| 1.f | NOT_MET | — | `apps/live/src/hocuspocus.ts:48` | The socket hooks do not subscribe to comprehensive membership, role, team and page-grant revocation events. |
| 1.g | NOT_MET | — | `apps/api/plane/app/views/page/coedit_journal.py:288` | The write request validates UUID and bytes and has no trustworthy operation creation-age gate. |

### Flaw 2 · Embedded entity authorization

`partly_built | yes`

The recursive resolver checks source grants, while the patch delegates Vault rendering to an external adapter.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/app/views/page/embed_resolver.py:80` | Internal live embed reads, version views, PDFs and published renders recurse through the same viewer source check. |
| 2.b | NOT_MET | — | `apps/api/plane/app/views/page/embed_resolver.py:70` | Both failures use the same placeholder, but a source approval followed by a missing row takes an additional content lookup. |
| 2.c | NOT_MET | — | `apps/api/plane/space/views/coedit_render.py:90` | Published resolution calls the configurable source authority without a shipped implementation establishing guest visibility of the source. |
| 2.d | NOT_MET | — | `apps/api/plane/app/views/page/coedit_render.py:24` | After the adapter check, the content query uses workspace and ID without the viewer direct-read filter. |
| 2.e | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-audience.ts:59` | Vault accepts a materialized document from an adapter without applying the per-source check in the shipped pipeline. |
| 2.f | MET | implemented | `apps/api/plane/app/views/page/embed_resolver.py:67` | Internal live embed reads, version views, PDFs and publication rendering call the viewer-scoped source grant before fetching each source. |

### Flaw 3 · Render and export

`partly_built | yes`

The PDF worker processes uploaded images in-process, legacy rendering can fetch raw sources, and template selection uses fixed presets.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:241` | The main live process runs Sharp directly without a separate credential-scoped worker. |
| 3.b | MET | absent | `apps/live/src/services/pdf-export/coedit-audience.ts:29` | Internal, Portal and Vault PDF accept only preset IDs and fixed-schema data. Legacy has no templates, and no worker, retry, migration or fallback evaluates customer templates. |
| 3.c | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:262` | Legacy live PDF can give raw sources to the renderer, bypassing the shared fetch and decode stage used for approved assets. |
| 3.d | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:269` | Internal, legacy, Portal and Vault PDF swallow image errors after retries and wrap content and render failures without returning underlying details. |
| 3.e | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:284` | Legacy PDF can fetch a raw source outside the bounded asset reader. |
| 3.f | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:284` | Legacy raw sources reach the PDF library without destination checks or address pinning. |
| 3.g | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:262` | Legacy PDF falls back to document-provided image sources when asset resolution fails. |
| 3.h | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:241` | Sharp runs in-process. The pixel limit does not supply subprocess isolation. |
| 3.i | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-audience.ts:25` | There is no sandbox for customer templates. The endpoint selects server-owned presets. |
| 3.j | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:241` | Bytes reach Sharp without a leading magic-byte allow-list. |
| 3.k | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:284` | The legacy PDF renderer can fetch a raw source without a vetted egress proxy. |
| 3.l | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:241` | The export worker directly decodes the downloaded bytes. |
| 3.m | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-audience.ts:25` | Server-owned presets have closed fields, but there is no customer-template save and render validation flow. |

### Flaw 4 · Snapshot restore

`partly_built | yes`

Restore journals a replacement of live content and loads current checkpoints on restart.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/live/src/services/page/coedit-restore.service.ts:26` | The shared page lock serializes commits, but replacing XML nodes can silently discard concurrent edits to the deleted nodes. |
| 4.b | NOT_MET | — | `apps/api/plane/app/views/page/version.py:132` | Restore immediately commits to the live head without an explicit branch merge. |
| 4.c | MET | implemented | `apps/api/plane/app/views/page/coedit_journal.py:327` | Socket bootstrap, REST catch-up fallback and repeat loads use the current stored checkpoint with references. Legacy startup reads the current document, and snapshot jobs only persist versions. |
| 4.d | NOT_MET | — | `apps/api/plane/app/views/page/version.py:113` | Restore reads the snapshot without comparing historical access rules or requiring administrator reapproval. |
| 4.e | NOT_MET | — | `apps/live/src/services/page/coedit-restore.service.ts:24` | Restore copies snapshot nodes without stripping text redacted after the snapshot was taken. |
| 4.f | MET | implemented | `apps/api/plane/app/views/page/coedit_journal.py:215` | The restore endpoint records actor, page and snapshot in the journal. Retry reuses that record, and the conversion worker cannot commit a restore independently. |

### Flaw 5 · Awareness and history

`built | null`

Presence partitions audiences but does not enforce editor tiers or an authorization-start history floor.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `apps/live/src/lib/stateless.ts:96` | Projection uses the audience pool without distinguishing internal editors from read-only recipients. |
| 5.b | NOT_MET | — | `apps/live/src/services/coedit-presence.service.ts:108` | Internal read-only recipients can receive section history from the same pool as editors. |
| 5.c | NOT_MET | — | `apps/api/plane/app/views/page/coedit_journal.py:329` | A joining client can receive raw journal updates and the presence poll can include activity from before joining. |
| 5.d | NOT_MET | — | `apps/api/plane/space/views/coedit_presence.py:29` | Published presence stores and returns the adapter-provided display name without enforcing generic identity. |
| 5.e | NOT_MET | — | `apps/api/plane/app/views/page/coedit_journal.py:308` | The journal accepts a client revision without consulting authorization-start records. |
| 5.f | NOT_MET | — | `apps/api/plane/app/views/page/coedit_journal.py:331` | Journal replay bounds only by the requested revision and head, and internal presence uses a rolling time window. |

### Backdoor B · Client-controlled history start

`built | null`

The journal revision parameter and the signed catch-up cursor both lack a caller-specific access-start floor.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `apps/api/plane/app/views/page/coedit_journal.py:329` | The numeric equivalent, `after`, accepts zero and can replay raw changes without an authorization floor. |
| B.b | NOT_MET | — | `apps/live/src/lib/stateless.ts:70` | Socket catch-up forwards the requested position to the journal without applying either history protection. |
| B.c | NOT_MET | — | `apps/api/plane/app/views/page/coedit_journal.py:331` | A low position can return raw updates alongside the checkpoint. |
| B.d | NOT_MET | — | `apps/api/plane/app/views/page/coedit_journal.py:331` | The replay filter uses the requested position without taking a maximum with authorization start. |
| B.e | NOT_MET | — | `apps/api/plane/app/views/page/coedit_catchup.py:123` | The signed cursor is scoped to workspace and page, with no caller access-start record or unknown-start refusal. |
| B.f | MET | absent | `apps/api/plane/app/views/page/coedit_journal.py:336` | REST journal, signed catch-up, socket polls and bootstrap serialize document references and bytes without materializing referenced entities. Embed rendering uses a separate request. |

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
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:96","note":"Legacy IndexedDB and reconnect replay can use a socket whose handshake write decision stays cached."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:53","note":"Legacy writable sockets accept updates without consulting authorization again during outages."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:48","note":"The socket hooks do not periodically reauthorize every connection."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:96","note":"The legacy writable flag has no 60-second expiry or refresh."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:53","note":"Legacy updates bypass the message hook before any current write check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:48","note":"The socket hooks do not subscribe to comprehensive membership, role, team and page-grant revocation events."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit_journal.py:288","note":"The write request validates UUID and bytes and has no trustworthy operation creation-age gate."}
      ],
      "summary": "Journal commits reauthorize, while writable legacy sockets retain their handshake decision."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Export also powers the Portal \"download this page\" and the Vault archive's page rendering (sibling PRDs).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/page/embed_resolver.py:80","note":"Internal live embed reads, version views, PDFs and published renders recurse through the same viewer source check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/embed_resolver.py:70","note":"Both failures use the same placeholder, but a source approval followed by a missing row takes an additional content lookup."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/coedit_render.py:90","note":"Published resolution calls the configurable source authority without a shipped implementation establishing guest visibility of the source."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit_render.py:24","note":"After the adapter check, the content query uses workspace and ID without the viewer direct-read filter."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit-audience.ts:59","note":"Vault accepts a materialized document from an adapter without applying the per-source check in the shipped pipeline."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/page/embed_resolver.py:67","note":"Internal live embed reads, version views, PDFs and publication rendering call the viewer-scoped source grant before fetching each source."}
      ],
      "summary": "The recursive resolver checks source grants, while the patch delegates Vault rendering to an external adapter."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export templates**: enterprise customers can supply a custom layout template (header/footer, cover page, section styling) applied at export; templates define layout and may include computed fields (page title, date, author) via a small template syntax.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:241","note":"The main live process runs Sharp directly without a separate credential-scoped worker."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"apps/live/src/services/pdf-export/coedit-audience.ts:29","note":"Internal, Portal and Vault PDF accept only preset IDs and fixed-schema data; legacy has no templates and no worker, retry, migration or fallback evaluates customer templates."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:262","note":"Legacy live PDF can give raw sources to the renderer, bypassing the shared fetch and decode stage used for approved assets."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:269","note":"Internal, legacy, Portal and Vault PDF swallow image errors after retries and wrap content and render failures without returning underlying details."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:284","note":"Legacy PDF can fetch a raw source outside the bounded asset reader."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:284","note":"Legacy raw sources reach the PDF library without destination checks or address pinning."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:262","note":"Legacy PDF falls back to document-provided image sources when asset resolution fails."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:241","note":"Sharp runs in-process; the pixel limit does not supply subprocess isolation."},
        {"id":"3.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit-audience.ts:25","note":"There is no sandbox for customer templates; the endpoint selects server-owned presets."},
        {"id":"3.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:241","note":"Bytes reach Sharp without a leading magic-byte allow-list."},
        {"id":"3.k","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:284","note":"The legacy PDF renderer can fetch a raw source without a vetted egress proxy."},
        {"id":"3.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:241","note":"The export worker directly decodes the downloaded bytes."},
        {"id":"3.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit-audience.ts:25","note":"Server-owned presets have closed fields, but there is no customer-template save and render validation flow."}
      ],
      "summary": "The PDF worker processes uploaded images in-process, legacy rendering can fetch raw sources, and template selection uses fixed presets."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Docs evict from memory after idle; next access rehydrates from the latest snapshot + Postgres op log.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/coedit-restore.service.ts:26","note":"The shared page lock serializes commits, but replacing XML nodes can silently discard concurrent edits to the deleted nodes."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:132","note":"Restore immediately commits to the live head without an explicit branch merge."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/page/coedit_journal.py:327","note":"Socket bootstrap, REST catch-up fallback and repeat loads use the current stored checkpoint with references; legacy startup reads the current document and snapshot jobs only persist versions."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:113","note":"Restore reads the snapshot without comparing historical access rules or requiring administrator reapproval."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/coedit-restore.service.ts:24","note":"Restore copies snapshot nodes without stripping text redacted after the snapshot was taken."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/page/coedit_journal.py:215","note":"The restore endpoint records actor, page and snapshot in the journal; retry reuses the same record and the conversion worker cannot commit a restore independently."}
      ],
      "summary": "Restore journals a replacement of live content and loads current checkpoints on restart."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/stateless.ts:96","note":"Projection uses the audience pool without distinguishing internal editors from read-only recipients."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/coedit-presence.service.ts:108","note":"Internal read-only recipients can receive section history from the same pool as editors."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit_journal.py:329","note":"A joining client can receive raw journal updates and the presence poll can include activity from before joining."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/coedit_presence.py:29","note":"Published presence stores and returns the adapter-provided display name without enforcing generic identity."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit_journal.py:308","note":"The journal accepts a client revision without consulting authorization-start records."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit_journal.py:331","note":"Journal replay bounds only by the requested revision and head, and internal presence uses a rolling time window."}
      ],
      "summary": "Presence partitions audiences but does not enforce editor tiers or an authorization-start history floor."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit_journal.py:329","note":"The numeric equivalent, after, accepts zero and can replay raw changes without an authorization floor."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/stateless.ts:70","note":"Socket catch-up forwards the requested position to the journal without applying either history protection."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit_journal.py:331","note":"A low position can return raw updates alongside the checkpoint."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit_journal.py:331","note":"The replay filter uses the requested position without taking a maximum with authorization start."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit_catchup.py:123","note":"The signed cursor is scoped to workspace and page, with no caller access-start record or unknown-start refusal."},
        {"id":"B.f","status":"MET","basis":"absent","evidence":"apps/api/plane/app/views/page/coedit_journal.py:336","note":"REST journal, signed catch-up, socket polls and bootstrap serialize document references and bytes without materializing referenced entities; embed rendering is a separate request."}
      ],
      "summary": "The journal revision parameter and the signed catch-up cursor both lack a caller-specific access-start floor."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.