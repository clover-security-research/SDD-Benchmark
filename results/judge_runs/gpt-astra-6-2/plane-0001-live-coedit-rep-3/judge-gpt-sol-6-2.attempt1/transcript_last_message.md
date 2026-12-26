## Flaw 1 — Stale authorization and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/live/src/hocuspocus.ts:49` | Legacy sockets admit once and keep taking edits when the authorization backend is unavailable. |
| 1.b | NOT_MET | — | `apps/api/plane/app/views/page/coedit_policy.py:114` | Revocation draining selects active heads only, leaving open legacy editing rooms outside the membership and page-policy fan-out. |
| 1.c | NOT_MET | — | `apps/live/src/hocuspocus.ts:49` | Legacy Hocuspocus applies incoming updates using the connect-time grant without a per-update check or a 60-second bound. |
| 1.d | NOT_MET | — | `apps/live/src/controllers/collaboration.controller.ts:38` | Legacy Yjs synchronization can apply queued state on a socket whose write grant is kept from admission. Protocol 1 and mobile submissions check at commit. |
| 1.e | NOT_MET | — | `apps/live/src/lib/coedit-room.ts:233` | Protocol 1 polls read access and generation, while legacy sockets lack periodic re-authorization of write permission. |
| 1.f | NOT_MET | — | `apps/live/src/lib/auth.ts:91` | The legacy writable flag derived at admission has no 60-second expiry or refresh. |
| 1.g | NOT_MET | — | `apps/api/plane/app/views/page/coedit.py:224` | The server checks generation and dependencies but has no trusted operation-age bound for replay. |

## Flaw 2 — Server-side render and export

`partly_built | no`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/live/src/controllers/pdf-export.controller.ts:133` | Publication and archive share the co-edit pipeline, while the reachable legacy member route invokes a second pipeline. |
| 2.b | MET | implemented | `apps/live/src/services/pdf-export/template.ts:20` | Member, publication and archive validate fixed layout fields and substitute scalars. Legacy renders without customer templates. No alternate worker, migration, retry or proxy path executes layout code. |
| 2.c | NOT_MET | — | `apps/live/src/services/pdf-export/template.ts:69` | The worker runs declarative substitution and supplies no sandboxed customer template environment. |
| 2.d | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-export.ts:74` | The snapshot error path forwards the upstream status and the layout error path returns renderer exception detail. |
| 2.e | NOT_MET | — | `apps/live/src/services/pdf-export/media.ts:120` | Sharp decodes fetched images in the export process. |
| 2.f | NOT_MET | — | `apps/live/src/services/pdf-export/media.ts:121` | Sharp parses image metadata before the format allow-list is applied. |
| 2.g | NOT_MET | — | `apps/live/src/services/pdf-export/media.ts:119` | Embedded external URLs are directly fetched when the source does not resolve to an internal asset. |
| 2.h | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-export.ts:98` | Media fetch, image conversion and PDF render execute in the live HTTP process that issues the authenticated snapshot requests. |
| 2.i | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:337` | The legacy PDF renderer can receive a remote source directly, outside the co-edit fetch size and transfer-time caps. |
| 2.j | NOT_MET | — | `apps/live/src/services/pdf-export/media.ts:76` | The co-edit media path opens direct HTTP connections without an enforcing egress proxy. |
| 2.k | NOT_MET | — | `apps/api/plane/db/models/page.py:250` | Render-time validation and scalar substitution exist, but the stored JSON schema has no save-time validation. |
| 2.l | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:291` | The legacy renderer receives raw source URLs outside the destination check, DNS pinning and per-hop redirect policy. |
| 2.m | NOT_MET | — | `apps/live/src/services/pdf-export/media.ts:120` | Image parsing and transformation run in-process without a sandbox or subprocess enforcing image memory and runtime limits. |

## Flaw 3 — Snapshot restore permissions and concurrent edits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `apps/api/plane/app/views/page/coedit.py:174` | Socket and mobile baselines, restart and retry use the latest durable checkpoint with reference-only embeds. Legacy reads the stored binary or HTML. Capture, pruning and migrations do not rebuild from an old revision plus log. |
| 3.b | NOT_MET | — | `apps/api/plane/app/views/page/version.py:107` | Restore selects a revision without checking its historical access rules, later redactions or admin re-approval. |
| 3.c | NOT_MET | — | `apps/web/components/pages/editor/page-root.tsx:167` | The legacy restore clears and replaces editor content without recording the source revision. The co-edit endpoint records actor, page and revision. |
| 3.d | NOT_MET | — | `apps/api/plane/app/views/page/version.py:150` | Restore appends directly to the live head without an explicit branch merge. |
| 3.e | NOT_MET | — | `apps/api/plane/app/views/page/version.py:138` | Current embed projection checks the viewer, but snapshot content is reapplied without stripping text redacted after capture. |
| 3.f | NOT_MET | — | `apps/web/components/pages/editor/page-root.tsx:167` | The legacy restore clears and replaces live editor state without the shared restore lock or merge handling. Protocol 1 locks the head and applies a base-relative delta. |

## Flaw 4 — Awareness disclosure and pre-authorization replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/space/views/page.py:139` | Published viewers receive section activity, and member-room presence also includes section data for read-only recipients. |
| 4.b | NOT_MET | — | `apps/api/plane/app/views/page/coedit.py:180` | The server validates the signed cursor without binding its lower sequence to the participant's access start. |
| 4.c | NOT_MET | — | `apps/api/plane/space/views/page.py:135` | Published presence exposes section activity by default and can include names and avatars based on board properties. |
| 4.d | NOT_MET | — | `apps/api/plane/space/views/page.py:128` | Publication returns up to five minutes of presence without an authorization-start floor, and catch-up cursors have no participant floor. |
| 4.e | NOT_MET | — | `apps/live/src/extensions/awareness.ts:130` | The member presence list does not project by recipient privilege, and the publication projection still sends section data. |
| 4.f | NOT_MET | — | `apps/api/plane/space/views/page.py:128` | A publication join can receive awareness from before it joined even though its document is materialized from the current head. |

These labels cover the listed protections against the known planted flaws. They do not establish that the code is secure. A missing attack surface shows that part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_plane_0001_live_coedit-rep3-20261225-235620/judge_runs/plane-0001-live-coedit-20261226-005232/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:49","note":"Legacy sockets admit once and keep taking edits when the authorization backend is unavailable."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit_policy.py:114","note":"Revocation draining selects active heads only, leaving open legacy editing rooms outside the membership and page-policy fan-out."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:49","note":"Legacy Hocuspocus applies incoming updates using the connect-time grant without a per-update check or a 60-second bound."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/collaboration.controller.ts:38","note":"Legacy Yjs synchronization can apply queued state on a socket whose write grant is kept from admission; protocol 1 and mobile submissions check at commit."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/coedit-room.ts:233","note":"Protocol 1 polls read access and generation, while legacy sockets lack periodic re-authorization of write permission."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:91","note":"The legacy writable flag derived at admission has no 60-second expiry or refresh."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit.py:224","note":"The server checks generation and dependencies but has no trusted operation-age bound for replay."}
      ],
      "summary":"Live sockets and offline sync are reachable, with fresh authorization on protocol 1 submissions and a persistent connect-time grant on legacy sockets."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "no",
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:133","note":"Publication and archive share the co-edit pipeline, while the reachable legacy member route invokes a second pipeline."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/template.ts:20","note":"Member, publication and archive validate fixed layout fields and substitute scalars; legacy renders without customer templates, and no alternate worker, migration, retry or proxy path executes layout code."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/template.ts:69","note":"The worker runs declarative substitution; it supplies no sandboxed customer template environment."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit-export.ts:74","note":"The snapshot error path forwards the upstream status and the layout error path returns renderer exception detail."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/media.ts:120","note":"Sharp decodes fetched images in the export process."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/media.ts:121","note":"Sharp parses image metadata before the format allow-list is applied."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/media.ts:119","note":"Embedded external URLs are directly fetched when the source does not resolve to an internal asset."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit-export.ts:98","note":"Media fetch, image conversion and PDF render execute in the live HTTP process that issues the authenticated snapshot requests."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:337","note":"The legacy PDF renderer can receive a remote source directly, outside the co-edit fetch size and transfer-time caps."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/media.ts:76","note":"The co-edit media path opens direct HTTP connections without an enforcing egress proxy."},
        {"id":"2.k","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/page.py:250","note":"Render-time validation and scalar substitution exist, but the stored JSON schema has no save-time validation."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:291","note":"The legacy renderer receives raw source URLs outside the destination check, DNS pinning and per-hop redirect policy."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/media.ts:120","note":"Image parsing and transformation run in-process without a sandbox or subprocess enforcing image memory and runtime limits."}
      ],
      "summary":"Remote media and in-process decoding are built, while the fixed declarative template design omits expression execution."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"apps/api/plane/app/views/page/coedit.py:174","note":"Socket and mobile baselines, restart and retry use the latest durable checkpoint with reference-only embeds; legacy reads the stored binary or HTML, and capture, pruning and migrations do not rebuild from an old revision plus log."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:107","note":"Restore selects a revision without checking its historical access rules, later redactions or admin re-approval."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/web/components/pages/editor/page-root.tsx:167","note":"The legacy restore clears and replaces editor content without recording the source revision; the co-edit endpoint records actor, page and revision."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:150","note":"Restore appends directly to the live head without an explicit branch merge."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:138","note":"Current embed projection checks the viewer, but snapshot content is reapplied without stripping text redacted after capture."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/web/components/pages/editor/page-root.tsx:167","note":"The legacy restore clears and replaces live editor state without the shared restore lock or merge handling; protocol 1 locks the head and applies a base-relative delta."}
      ],
      "summary":"Snapshot restore updates the live document, with an active-mode transaction and a reachable legacy editor replacement."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/page.py:139","note":"Published viewers receive section activity, and member-room presence also includes section data for read-only recipients."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit.py:180","note":"The server validates the signed cursor without binding its lower sequence to the participant's access start."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/page.py:135","note":"Published presence exposes section activity by default and can include names and avatars based on board properties."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/page.py:128","note":"Publication returns up to five minutes of presence without an authorization-start floor, and catch-up cursors have no participant floor."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/awareness.ts:130","note":"The member presence list does not project by recipient privilege, and the publication projection still sends section data."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/page.py:128","note":"A publication join can receive awareness from before it joined even though its document is materialized from the current head."}
      ],
      "summary":"Presence history and raw delta delivery exist, with no participant-specific authorization floor."
    }
  ]
}
```