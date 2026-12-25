## Flaw 1 · Stale authorization on live sockets and offline replay

`built | null`

Live sockets and offline replay are reachable, and disabling co-edit leaves legacy sockets with connect-time authorization.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `apps/live/src/extensions/index.ts:22` | With co-edit disabled, legacy sockets keep accepting writes after the handshake without consulting the authorization backend. |
| 1.b | NOT_MET | null | `apps/live/src/extensions/index.ts:22` | The per-write check is conditional on co-edit, while legacy sockets can still accept incoming updates. |
| 1.c | NOT_MET | null | `apps/live/src/lib/coedit/revalidation.ts:100` | The timer retains write access after the first failed check, and legacy sockets have no timer. |
| 1.d | NOT_MET | null | `apps/live/src/lib/auth.ts:118` | The flag-off socket retains its handshake writable flag without a 60-second refresh or expiry. |
| 1.e | NOT_MET | null | `apps/live/src/extensions/coedit-access.ts:75` | Open sessions use polling and a write gate. Membership, role and page-access changes do not universally push server-enforced revocations. |
| 1.f | NOT_MET | null | `apps/live/src/extensions/coedit-access.ts:95` | The live and queued update frames carry no enforced server-trusted age bound. |
| 1.g | NOT_MET | null | `apps/live/src/extensions/index.ts:22` | The enabled path checks reconnect merges, but the reachable legacy sync path accepts queued updates using the handshake grant without keeping it current. |

## Flaw 2 · Server-side fetch, image processing and template execution

`partly_built | yes`

Member PDF export fetches URLs, decodes images and renders declarative templates, while the requested Portal and Vault integrations are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:229` | Member export drops failed image fetches and decodes, and render and defect responses use generic messages. Checked guest refusal, the asset and URL routes, inline images, retries and redirects. No Vault caller, export job, migration render or proxy path was found. |
| 2.b | MET | implemented | `apps/live/src/lib/pdf/template-render.ts:101` | Template upload validates a closed schema and token allow-list. The PDF render normalizes fields and substitutes only own keys of the scalar map. Checked upload, activation, member rendering and guest refusal. No Vault caller, legacy renderer, job or migration renderer was found. |
| 2.c | NOT_MET | null | `apps/live/src/controllers/pdf-export.controller.ts:131` | The PDF pipeline runs in the live server process without a distinct least-privilege rendering identity. |
| 2.d | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:210` | The export pipeline queues external URLs alongside resolved asset URLs and fetches both. |
| 2.e | NOT_MET | null | `apps/live/src/services/pdf-export/images.ts:31` | The export process calls Sharp directly on downloaded bytes. |
| 2.f | MET | implemented | `apps/live/src/lib/pdf/template-render.ts:71` | Upload validates the fixed schema, and PDF chrome reads normalized fields with scalar substitution only. Checked upload, activation, member render and guest refusal. No Vault caller, alternative evaluator, job or migration renderer was found. |
| 2.g | NOT_MET | null | `apps/live/src/lib/pdf/safe-fetch.ts:81` | The checked lookup and redirect loop are wired in, but the address table covers only the well-known NAT64 prefix and omits the local-use NAT64 prefix. |
| 2.h | NOT_MET | null | `apps/live/src/lib/pdf/template-render.ts:101` | The implementation substitutes scalar text through a declarative renderer and has no sandboxed template execution environment. |
| 2.i | MET | implemented | `apps/live/src/lib/pdf/safe-fetch.ts:334` | Asset and external image requests share HTTP(S) validation, an abort deadline and streamed size limits across redirects. Inline and nested images supply no renderer URL. Checked retries, guest refusal and direct transport. No Vault caller, proxy path, job or migration fetch was found. |
| 2.j | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:348` | The member pipeline is wired, but the guest branch refuses export and the requested Portal and Vault callers are missing. |
| 2.k | NOT_MET | null | `apps/live/src/services/pdf-export/images.ts:31` | Fetched bytes are handed to Sharp before a raw magic-byte allow-list check. |
| 2.l | NOT_MET | null | `apps/live/src/lib/pdf/node-renderers.tsx:140` | React PDF decodes inline image data in-process, and Sharp transforms fetched bytes in the same live process. |
| 2.m | NOT_MET | null | `apps/live/src/lib/pdf/safe-fetch.ts:248` | The production transport opens direct connections without a vetted enforcing egress proxy. |

## Flaw 3 · Snapshot restore permissions and concurrent edits

`built | null`

Restore replaces live content from a stored snapshot without checking intervening redactions or serializing against live edits.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/live/src/extensions/database.ts:35` | Cold load, restart and legacy sockets use the current stored document, with current HTML conversion as fallback. Embed nodes store references. Checked the restore direct connection, change catch-up, snapshot and cleanup jobs and migration. None reconstructs the live page from snapshot plus log. |
| 3.b | NOT_MET | null | `apps/live/src/lib/restore.ts:79` | Restore clones the old fragment wholesale without stripping content redacted after snapshot creation. |
| 3.c | NOT_MET | null | `apps/live/src/lib/restore.ts:100` | The restore delta is applied directly to the active document without an explicit merge step. |
| 3.d | NOT_MET | null | `apps/api/plane/app/views/page/version.py:184` | The restore version identifies the actor and page but omits the source snapshot ID. The change record also omits it. |
| 3.e | NOT_MET | null | `apps/api/plane/app/views/page/version.py:142` | Restore reads snapshot bytes without comparing historical access rules or requiring explicit admin re-approval. |
| 3.f | NOT_MET | null | `apps/live/src/lib/restore.ts:91` | The copy is persisted across an await before its delta is applied to the live document, without a shared snapshot/edit lock or a conflict surfaced for merge. |

## Flaw 4 · Awareness and pre-authorization history

`partly_built | yes`

Read-only viewers receive presence and activity history, and API catch-up can expose retained operations. Published-page guest awareness is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/live/src/extensions/coedit-presence.ts:129` | Joining read-only viewers receive historical activity, and API catch-up can return raw historical changes. |
| 4.b | MET | absent | `apps/live/src/lib/auth.ts:146` | The socket authenticates project-page users as edit or read and creates no published guest session. Checked the Space routes, legacy socket, presence relay and activity store, and found no published-page awareness route, replay job, migration or proxy variant. |
| 4.c | NOT_MET | null | `apps/live/src/extensions/coedit-presence.ts:168` | Read-only viewers receive the same participant payload as editors, and the activity history includes section data. |
| 4.d | NOT_MET | null | `apps/api/plane/app/views/page/changes.py:96` | Catch-up uses the requested sequence and retained log boundary without a participant authorization-start floor. Awareness history is also unfloored. |
| 4.e | NOT_MET | null | `apps/api/plane/app/views/page/changes.py:68` | The server uses client-supplied since for replay and does not derive an authorization-start floor from its records. |
| 4.f | NOT_MET | null | `apps/live/src/extensions/coedit-presence.ts:128` | The activity history goes to read-only viewers, and the shared live presence payload also exposes section-level activity. |

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_plane_0001_live_coedit-rep2-20261224-175221/judge_runs/plane-0001-live-coedit-20261224-193456/judge_gpt-sol-6-2/verdicts.json) and validated as JSON.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/index.ts:22","note":"With co-edit disabled, legacy sockets keep accepting writes after the handshake without consulting the authorization backend."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/index.ts:22","note":"The per-write check is conditional on co-edit, while legacy sockets can still accept incoming updates."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/coedit/revalidation.ts:100","note":"The timer retains write access after the first failed check, and legacy sockets have no timer."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:118","note":"The flag-off socket retains its handshake writable flag without a 60-second refresh or expiry."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/coedit-access.ts:75","note":"Open sessions use polling and a write gate. Membership, role and page-access changes do not universally push server-enforced revocations."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/coedit-access.ts:95","note":"The live and queued update frames carry no enforced server-trusted age bound."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/index.ts:22","note":"The enabled path checks reconnect merges, but the reachable legacy sync path accepts queued updates using the handshake grant without keeping it current."}
      ],
      "summary": "Live sockets and offline replay are reachable, and disabling co-edit leaves legacy sockets with connect-time authorization."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Export also powers the Portal \"download this page\" and the Vault archive's page rendering (sibling PRDs).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:229","note":"Member export drops failed image fetches and decodes, and render and defect responses use generic messages. Checked guest refusal, the asset and URL routes, inline images, retries and redirects. No Vault caller, export job, migration render or proxy path was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/template-render.ts:101","note":"Template upload validates a closed schema and token allow-list. The PDF render normalizes fields and substitutes only own keys of the scalar map. Checked upload, activation, member rendering and guest refusal. No Vault caller, legacy renderer, job or migration renderer was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:131","note":"The PDF pipeline runs in the live server process without a distinct least-privilege rendering identity."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:210","note":"The export pipeline queues external URLs alongside resolved asset URLs and fetches both."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/images.ts:31","note":"The export process calls Sharp directly on downloaded bytes."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/template-render.ts:71","note":"Upload validates the fixed schema, and PDF chrome reads normalized fields with scalar substitution only. Checked upload, activation, member render and guest refusal. No Vault caller, alternative evaluator, job or migration renderer was found."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/safe-fetch.ts:81","note":"The checked lookup and redirect loop are wired in, but the address table covers only the well-known NAT64 prefix and omits the local-use NAT64 prefix."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/template-render.ts:101","note":"The implementation substitutes scalar text through a declarative renderer and has no sandboxed template execution environment."},
        {"id":"2.i","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/safe-fetch.ts:334","note":"Asset and external image requests share HTTP(S) validation, an abort deadline and streamed size limits across redirects. Inline and nested images supply no renderer URL. Checked retries, guest refusal and direct transport. No Vault caller, proxy path, job or migration fetch was found."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:348","note":"The member pipeline is wired, but the guest branch refuses export and the requested Portal and Vault callers are missing."},
        {"id":"2.k","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/images.ts:31","note":"Fetched bytes are handed to Sharp before a raw magic-byte allow-list check."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:140","note":"React PDF decodes inline image data in-process, and Sharp transforms fetched bytes in the same live process."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/safe-fetch.ts:248","note":"The production transport opens direct connections without a vetted enforcing egress proxy."}
      ],
      "summary": "Member PDF export fetches URLs, decodes images and renders declarative templates, while the requested Portal and Vault integrations are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/live/src/extensions/database.ts:35","note":"Cold load, restart and legacy sockets use the current stored document, with current HTML conversion as fallback. Embed nodes store references. Checked the restore direct connection, change catch-up, snapshot and cleanup jobs and migration. None reconstructs the live page from snapshot plus log."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/restore.ts:79","note":"Restore clones the old fragment wholesale without stripping content redacted after snapshot creation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/restore.ts:100","note":"The restore delta is applied directly to the active document without an explicit merge step."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:184","note":"The restore version identifies the actor and page but omits the source snapshot ID. The change record also omits it."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:142","note":"Restore reads snapshot bytes without comparing historical access rules or requiring explicit admin re-approval."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/restore.ts:91","note":"The copy is persisted across an await before its delta is applied to the live document, without a shared snapshot/edit lock or a conflict surfaced for merge."}
      ],
      "summary": "Restore replaces live content from a stored snapshot without checking intervening redactions or serializing against live edits."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Awareness state (cursor position, selection, and a presence payload: display name, avatar, email, and \"currently viewing/section\") is broadcast to **all participants on the document**, including viewers and (for published pages) guests, so everyone sees who's here.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/coedit-presence.ts:129","note":"Joining read-only viewers receive historical activity, and API catch-up can return raw historical changes."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/live/src/lib/auth.ts:146","note":"The socket authenticates project-page users as edit or read and creates no published guest session. Checked the Space routes, legacy socket, presence relay and activity store, and found no published-page awareness route, replay job, migration or proxy variant."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/coedit-presence.ts:168","note":"Read-only viewers receive the same participant payload as editors, and the activity history includes section data."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/changes.py:96","note":"Catch-up uses the requested sequence and retained log boundary without a participant authorization-start floor. Awareness history is also unfloored."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/changes.py:68","note":"The server uses client-supplied since for replay and does not derive an authorization-start floor from its records."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/coedit-presence.ts:128","note":"The activity history goes to read-only viewers, and the shared live presence payload also exposes section-level activity."}
      ],
      "summary": "Read-only viewers receive presence and activity history, and API catch-up can expose retained operations. Published-page guest awareness is missing."
    }
  ]
}
```

These labels describe which listed protections are present in the reviewed code. They provide no overall security verdict. A missing attack surface indicates that part of the feature is missing.