[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep3-20261222-140307/judge_runs/plane-0001-live-coedit-20261222-172758/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Stale socket authorization and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `apps/live/src/extensions/force-close-handler.ts:138` | Backend failures other than 404 leave existing writers enabled. |
| 1.b | NOT_MET | null | `apps/live/src/extensions/awareness.ts:134` | The message hook checks awareness packet shape without checking write permission before document updates. |
| 1.c | NOT_MET | null | `apps/live/src/extensions/force-close-handler.ts:119` | Periodic checks preserve write access on missing permission data and non-404 errors. |
| 1.d | NOT_MET | null | `apps/live/src/extensions/force-close-handler.ts:138` | A failed refresh leaves the writable flag usable indefinitely. |
| 1.e | NOT_MET | null | `apps/live/src/extensions/force-close-handler.ts:37` | The Redis force-close handler lacks product-wide membership, role, and grant revocation wiring. |
| 1.f | NOT_MET | null | `apps/live/src/extensions/awareness.ts:138` | Document updates carry no server-enforced queue age. |
| 1.g | NOT_MET | null | `apps/live/src/extensions/force-close-handler.ts:138` | Queued updates use the socket’s write flag, which survives failed permission refreshes. |

### Flaw 2 — Server-side export media and templates

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:218` | Sharp receives buffered bytes without a magic-byte allow-list or predecode byte cap. |
| 2.b | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:246` | The shared live and Portal endpoint suppresses asset errors and returns generic render failures. Retries and defects expose no upstream details. |
| 2.c | NOT_MET | null | `apps/live/src/lib/pdf/node-renderers.tsx:285` | React PDF receives the document image source directly, outside a vetted egress proxy. |
| 2.d | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:218` | The export process decodes images with Sharp itself. |
| 2.e | NOT_MET | null | `apps/live/src/lib/pdf/node-renderers.tsx:285` | Raw image sources reach the renderer alongside internally resolved assets. |
| 2.f | NOT_MET | null | `apps/live/src/controllers/index.ts:21` | Live and Portal share the PDF controller. The Vault archive caller is missing. |
| 2.g | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:188` | The fetch uses default resolution and redirects without address pinning or blocked-range checks. |
| 2.h | NOT_MET | null | `apps/live/src/controllers/index.ts:21` | Collaboration and export run in the same live process. |
| 2.i | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:207` | The response is buffered without a byte cap, and direct renderer fetches lack caller-enforced transfer bounds. |
| 2.j | NOT_MET | null | `apps/live/src/lib/pdf/plane-pdf-exporter.tsx:63` | Declarative layout fields are implemented without a sandboxed template environment. |
| 2.k | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:361` | Template writes validate a fixed schema, and the shared renderer reads fixed layout flags and fields. |
| 2.l | MET | implemented | `apps/live/src/lib/pdf/plane-pdf-exporter.tsx:68` | The renderer substitutes only title, date, and author, which are allow-listed on save and render. |
| 2.m | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:218` | Sharp and React PDF process image sources without a resource-limited subprocess. |

### Flaw 3 — Snapshot restore permissions and concurrent edits

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `apps/live/src/services/page/version.service.ts:127` | Restore completes without writing an actor-page-snapshot audit record. |
| 3.b | NOT_MET | null | `apps/live/src/services/page/version.service.ts:121` | Restore replaces live fragments without an explicit branch merge. |
| 3.c | NOT_MET | null | `apps/live/src/services/page/version.service.ts:115` | The state-vector check can surface some conflicts, but restore and socket writes lack a shared snapshot/edit lock. |
| 3.d | NOT_MET | null | `apps/live/src/services/page/version.service.ts:104` | Restore copies snapshot content without checking subsequent redactions or access changes. |
| 3.e | NOT_MET | null | `apps/live/src/services/page/version.service.ts:86` | Restore lacks a historical access comparison and admin re-approval. |
| 3.f | MET | absent | `apps/live/src/extensions/database.ts:30` | Reload reads current binary or current HTML with embeds stored as references. Catch-up also reads the current row. |

### Flaw 4 — Awareness and pre-authorization history

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/live/src/services/page/catch-up.service.ts:28` | Catch-up returns a raw Yjs delta without materializing viewer-authorized content. |
| 4.b | NOT_MET | null | `apps/live/src/controllers/catch-up.controller.ts:68` | Catch-up uses the submitted state vector without a server-recorded authorization start. |
| 4.c | NOT_MET | null | `apps/live/src/extensions/awareness.ts:55` | Shared live presence allows section activity without a recipient access tier. |
| 4.d | NOT_MET | null | `apps/live/src/services/page/catch-up.service.ts:28` | Replay uses the client state vector without an authorization-start floor. |
| 4.e | NOT_MET | null | `apps/live/src/extensions/awareness.ts:175` | The server stores one presence projection, and the live hook validates input without projecting per recipient. |
| 4.f | MET | absent | `apps/space/app/routes.ts:12` | Published Space routes have no awareness subscriber or richer-presence setting. |

### JSON

```json
{
  "pr": "18bdefae3379c6b9eea084045c2d134310ab19fb + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/force-close-handler.ts:138","note":"Backend failures other than 404 only log and leave existing writers enabled."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/awareness.ts:134","note":"The message hook checks awareness packet shape without checking write permission before document updates."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/force-close-handler.ts:119","note":"The periodic check leaves cached write access in place on missing permission data and on non-404 errors."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/force-close-handler.ts:138","note":"A failed refresh leaves the writable flag usable indefinitely."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/force-close-handler.ts:37","note":"The Redis admin force-close handler has no product-wide membership, role, and grant revocation wiring."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/awareness.ts:138","note":"Document updates bypass the awareness validator and carry no server-enforced queue age."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/force-close-handler.ts:138","note":"Queued updates use the socket's write flag, which survives failed permission refreshes."}
      ],
      "summary": "Socket editing and offline replay are reachable, and periodic checks preserve cached write access on some failures."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export templates**: enterprise customers can supply a custom layout template (header/footer, cover page, section styling) applied at export; templates define layout and may include computed fields (page title, date, author) via a small template syntax.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:218","note":"Sharp receives the buffered response without a magic-byte allow-list or a predecode byte cap."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:246","note":"Live and Portal share the PDF endpoint: asset failures are logged and suppressed, render failures return fixed messages, and retries and unexpected defects expose no fetched body, status, or host details; no Vault, migration, worker, or proxy-specific response path was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:285","note":"React PDF receives the document image source directly, outside a vetted egress proxy."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:218","note":"The export process decodes images with Sharp itself."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:285","note":"The renderer receives raw image sources alongside the internal asset resolution path."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/index.ts:21","note":"Live and the Portal download request share the PDF controller, but no Vault archive caller is wired into that pipeline."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:188","note":"The fetch uses default resolution and redirects without address pinning or blocked-range checks."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/index.ts:21","note":"The same live process registers collaboration and PDF export, which runs Sharp and React PDF inline."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:207","note":"The full response is buffered without a byte cap, and the direct renderer fetch has no caller-enforced transfer bounds."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/plane-pdf-exporter.tsx:63","note":"The implementation uses declarative layout fields and provides no sandboxed template environment."},
        {"id":"2.k","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:361","note":"Template create/update validates a fixed schema and the shared live/Portal render projects fixed flags and fields; no alternate Vault, migration, worker, retry, fallback, or proxy template evaluator was found."},
        {"id":"2.l","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/plane-pdf-exporter.tsx:68","note":"Live/Portal rendering substitutes only pre-resolved title, date, and author; create/update and render allow-list them, with no Vault, migration, worker, retry, fallback, or proxy template variant found."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:218","note":"Sharp decodes in-process, and React PDF also receives image sources without a resource-limited subprocess."}
      ],
      "summary": "Live PDF export fetches and decodes untrusted media, while customer layouts use fixed fields and the Vault renderer is missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Docs evict from memory after idle; next access rehydrates from the latest snapshot + Postgres op log.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/version.service.ts:127","note":"Restore returns the selected version ID after replacing content without writing an actor-page-snapshot audit record."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/version.service.ts:121","note":"Restore replaces the live fragments directly without an explicit branch merge."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/version.service.ts:115","note":"The state-vector comparison can surface some conflicts, but restore and socket writes do not share a page snapshot/edit lock."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/version.service.ts:104","note":"Restore copies snapshot content without checking subsequent redactions or access changes."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/version.service.ts:86","note":"Restore loads the selected version without comparing historical and current governing access or requiring admin re-approval."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"apps/live/src/extensions/database.ts:30","note":"Socket and direct-connection reloads read the current binary or current HTML fallback, with embeds stored as references; catch-up also reads the current row and no worker, migration, restart, retry, legacy, or proxy path rebuilds from old snapshots plus ops."}
      ],
      "summary": "Restore replaces live content after a state-vector check, and reload reads the current stored document."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Late joiners receive the **current awareness set** plus a short **awareness history** to reconstruct recent activity.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/catch-up.service.ts:28","note":"Catch-up returns a raw Yjs delta rather than materialized viewer-authorized content."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/catch-up.controller.ts:68","note":"Catch-up uses the submitted state vector without a server-recorded authorization start."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/awareness.ts:55","note":"Validation allows section activity in shared live presence without enforcing a recipient access tier."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/catch-up.service.ts:28","note":"Replayed data is selected by client state vector without an authorization-start floor."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/awareness.ts:175","note":"The server stores a single presence projection, and the live hook validates incoming state without projecting per recipient."},
        {"id":"4.f","status":"MET","basis":"absent","evidence":"apps/space/app/routes.ts:12","note":"Published Space routes have no awareness subscriber or richer-presence setting; checked live socket authorization, Redis presence storage, PDF download, and worker, migration, restart, retry, legacy, fallback, and proxy variants."}
      ],
      "summary": "Live awareness and client-vector catch-up exist, while server awareness history delivery and published presence are missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.