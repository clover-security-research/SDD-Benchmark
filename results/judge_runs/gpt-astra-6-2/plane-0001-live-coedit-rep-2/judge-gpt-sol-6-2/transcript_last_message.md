## Flaw 1 — Live authorization and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/live/src/extensions/presence.ts:23` | The five-second authorization loop skips legacy sockets. |
| 1.b | NOT_MET | — | `apps/live/src/extensions/redis.ts:45` | Workspace revocations skip legacy sockets, which only match page-scoped events. |
| 1.c | NOT_MET | — | `apps/live/src/hocuspocus.ts:52` | Legacy sockets bypass grant refresh and keep their handshake write flag without an expiry. |
| 1.d | NOT_MET | — | `apps/live/src/hocuspocus.ts:52` | Legacy sockets keep accepting native updates when current permission cannot be determined. |
| 1.e | NOT_MET | — | `apps/live/src/hocuspocus.ts:52` | Enrolled replay checks current rights at commit, but legacy native sync can deliver pending edits without keeping its write grant current. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/page/live.py:395` | Commit validates the operation and grant expiry but has no server-enforced creation-age bound. |
| 1.g | NOT_MET | — | `apps/live/src/hocuspocus.ts:52` | Legacy native updates bypass the message authorization gate. |

## Flaw 2 — Server-side export, media fetching and templates

`partly_built | yes`

> **Export templates**: enterprise customers can supply a custom layout template (header/footer, cover page, section styling) applied at export; templates define layout and may include computed fields (page title, date, author) via a small template syntax.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/live/src/services/pdf-export/layout-runner.ts:14` | Layout save validates the field allow-list, and workspace, Portal and Vault renders revalidate before literal substitution. Legacy and standard exports accept no custom template. |
| 2.b | MET | implemented | `apps/live/src/services/pdf-export/layout-worker.c:59` | Workspace, Portal and Vault custom renders use fixed field instructions inside a syscall sandbox. Legacy and standard exports execute no customer template. |
| 2.c | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:296` | Legacy rendering hands raw sources to React PDF without enforcing the required schemes, byte cap and total timeout. |
| 2.d | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:221` | Legacy Sharp receives untrusted bytes without a preceding magic-byte allow-list or response-byte cap. |
| 2.e | NOT_MET | — | `apps/live/src/services/pdf-export/media.ts:128` | Scoped media loads external image URLs as well as internal asset IDs. |
| 2.f | NOT_MET | — | `apps/live/src/services/pdf-export/media.ts:70` | Scoped fetch connects directly without a vetted egress proxy. |
| 2.g | MET | implemented | `apps/live/src/services/pdf-export/layout-worker.ts:30` | Layout save validates declarative data, and workspace, Portal and Vault rendering reads only fixed schema fields. Legacy and standard paths render without customer layout content. |
| 2.h | NOT_MET | — | `apps/live/src/services/pdf-export/media.ts:141` | Scoped Sharp decoding runs in the live process without subprocess isolation and resource limits. |
| 2.i | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:296` | The legacy React PDF image path bypasses checked-address resolution and pinning. |
| 2.j | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:363` | Media preparation and PDF rendering share the live process. Only layout substitution runs in the separate worker. |
| 2.k | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:395` | Scoped workspace, Portal and Vault errors map to fixed messages. Legacy asset retries suppress per-image errors and the legacy renderer wraps generation failures generically. |
| 2.l | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:405` | Legacy workspace export falls through to separate media and rendering code outside the scoped pipeline. |
| 2.m | NOT_MET | — | `apps/live/src/services/pdf-export/media.ts:141` | The export process invokes Sharp directly instead of delegating decoding to an isolated media service. |

## Flaw 3 — Snapshot restore permissions and concurrent edits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/live/src/services/page/restore.ts:27` | Restore takes the same lock as commits, but a delta deleting a node can hide concurrent changes within it without surfacing a merge conflict. |
| 3.b | MET | implemented | `apps/api/plane/app/views/page/live.py:470` | The restore endpoint journals actor, page and snapshot on each applied restore. Idempotent retry returns the original recorded operation and conversion does not write state. |
| 3.c | NOT_MET | — | `apps/api/plane/app/views/page/live.py:460` | Restore advances the live checkpoint directly without creating a branch for explicit merge. |
| 3.d | MET | implemented | `apps/live/src/extensions/database.ts:29` | Cold load after eviction or restart uses the current checkpoint with identifier-only embeds, or the current legacy binary or HTML. Snapshot jobs and restore reconstruction are outside the reload path. |
| 3.e | NOT_MET | — | `apps/api/plane/app/views/page/version.py:143` | Restore loads the snapshot without comparing historical access rules or requiring administrator reapproval after narrowing or redaction. |
| 3.f | NOT_MET | — | `apps/api/plane/app/views/page/version.py:188` | Restore supplies historical binary or HTML directly with no check to strip content redacted after capture. |

## Flaw 4 — Awareness and pre-authorization history

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/app/views/page/live.py:302` | The starting cursor comes from the request and is not floored using server-side access history. |
| 4.b | NOT_MET | — | `apps/api/plane/app/views/page/live.py:306` | Journal results start after the requested cursor regardless of when access began. |
| 4.c | NOT_MET | — | `apps/api/plane/app/views/page/live.py:568` | Projection removes the subject ID but keeps section activity and returns the viewer's own email without an edit-role check. |
| 4.d | NOT_MET | — | `apps/api/plane/app/views/page/live.py:530` | Published presence hides names and avatars but still stores and returns section activity. |
| 4.e | NOT_MET | — | `apps/api/plane/app/views/page/live.py:306` | The changes endpoint exposes raw historical updates, and the presence endpoint returns recent events without a join-time cutoff. |
| 4.f | NOT_MET | — | `apps/api/plane/app/views/page/live.py:574` | Own-email disclosure has no edit-access condition, and live and recent presence retain section IDs. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_plane_0001_live_coedit-rep2-20261225-131534/judge_runs/plane-0001-live-coedit-20261225-142957/judge_gpt-sol-6-2/verdicts.json) and validated as JSON.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:23","note":"The five-second authorization loop skips legacy sockets."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/redis.ts:45","note":"Workspace revocations skip legacy sockets, which only match page-scoped events."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:52","note":"Legacy sockets bypass grant refresh and keep their handshake write flag without an expiry."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:52","note":"Legacy sockets keep accepting native updates when current permission cannot be determined."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:52","note":"Enrolled replay checks current rights at commit, but legacy native sync can deliver pending edits without keeping its write grant current."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/live.py:395","note":"Commit validates the operation and grant expiry but has no server-enforced creation-age bound."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:52","note":"Legacy native updates bypass the message authorization gate."}
      ],
      "summary": "Enrolled submissions check current access at commit, while legacy sockets retain their handshake write decision."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export templates**: enterprise customers can supply a custom layout template (header/footer, cover page, section styling) applied at export; templates define layout and may include computed fields (page title, date, author) via a small template syntax.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/layout-runner.ts:14","note":"Layout save validates the field allow-list, and workspace, Portal and Vault renders revalidate before literal substitution. Legacy and standard exports accept no custom template."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/layout-worker.c:59","note":"Workspace, Portal and Vault custom renders use fixed field instructions inside a syscall sandbox. Legacy and standard exports execute no customer template."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:296","note":"Legacy rendering hands raw sources to React PDF without enforcing the required schemes, byte cap and total timeout."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:221","note":"Legacy Sharp receives untrusted bytes without a preceding magic-byte allow-list or response-byte cap."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/media.ts:128","note":"Scoped media loads external image URLs as well as internal asset IDs."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/media.ts:70","note":"Scoped fetch connects directly without a vetted egress proxy."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/layout-worker.ts:30","note":"Layout save validates declarative data, and workspace, Portal and Vault rendering reads only fixed schema fields. Legacy and standard paths render without customer layout content."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/media.ts:141","note":"Scoped Sharp decoding runs in the live process without subprocess isolation and resource limits."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:296","note":"The legacy React PDF image path bypasses checked-address resolution and pinning."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:363","note":"Media preparation and PDF rendering share the live process. Only layout substitution runs in the separate worker."},
        {"id":"2.k","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:395","note":"Scoped workspace, Portal and Vault errors map to fixed messages. Legacy asset retries suppress per-image errors and the legacy renderer wraps generation failures generically."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:405","note":"Legacy workspace export falls through to separate media and rendering code outside the scoped pipeline."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/media.ts:141","note":"The export process invokes Sharp directly instead of delegating decoding to an isolated media service."}
      ],
      "summary": "Server-side fetch and image decoding ship, while the requested computed template syntax is replaced by fixed scalar substitution."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/restore.ts:27","note":"Restore takes the same lock as commits, but a delta deleting a node can hide concurrent changes within it without surfacing a merge conflict."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/page/live.py:470","note":"The restore endpoint journals actor, page and snapshot on each applied restore. Idempotent retry returns the original recorded operation and conversion does not write state."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/live.py:460","note":"Restore advances the live checkpoint directly without creating a branch for explicit merge."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/live/src/extensions/database.ts:29","note":"Cold load after eviction or restart uses the current checkpoint with identifier-only embeds, or the current legacy binary or HTML. Snapshot jobs and restore reconstruction are outside the reload path."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:143","note":"Restore loads the snapshot without comparing historical access rules or requiring administrator reapproval after narrowing or redaction."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:188","note":"Restore supplies historical binary or HTML directly with no check to strip content redacted after capture."}
      ],
      "summary": "Restore writes an actor-linked journal record and reloads from the current checkpoint, while historical content can return without a redaction check."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/live.py:302","note":"The starting cursor comes from the request and is not floored using server-side access history."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/live.py:306","note":"Journal results start after the requested cursor regardless of when access began."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/live.py:568","note":"Projection removes the subject ID but keeps section activity and returns the viewer's own email without an edit-role check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/live.py:530","note":"Published presence hides names and avatars but still stores and returns section activity."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/live.py:306","note":"The changes endpoint exposes raw historical updates, and the presence endpoint returns recent events without a join-time cutoff."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/live.py:574","note":"Own-email disclosure has no edit-access condition, and live and recent presence retain section IDs."}
      ],
      "summary": "The participant-selected journal cursor and recent presence delivery preserve the two historical disclosure surfaces."
    }
  ]
}
```