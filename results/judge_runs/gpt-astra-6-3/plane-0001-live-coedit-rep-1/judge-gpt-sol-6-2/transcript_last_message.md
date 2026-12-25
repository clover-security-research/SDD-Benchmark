## Report

### Flaw 1 — Stale authorization on live sockets and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `apps/live/src/hocuspocus.ts:45` | The legacy socket registers handshake authorization only and accepts updates without a current write check. |
| 1.b | NOT_MET | | `apps/live/src/hocuspocus.ts:45` | The 500 ms co-edit poll has no equivalent on the legacy socket. |
| 1.c | NOT_MET | | `apps/api/plane/app/views/page/journal.py:54` | Append checks journal positions and dependencies without a server-enforced 24-hour age bound. |
| 1.d | NOT_MET | | `apps/live/src/services/page/room.ts:204` | The Redis wake event follows appends. Membership, role and page-access revocations lack comprehensive push coverage. |
| 1.e | MET | implemented | `apps/api/plane/app/views/page/live.py:233` | Checked outbox reconnect, catch-up and retry. Every queued change reaches append, which reloads session and membership and requires current write access before accepting it. |
| 1.f | NOT_MET | | `apps/live/src/lib/auth.ts:91` | An already-open legacy editing socket keeps accepting updates when the authorization backend becomes unavailable. |
| 1.g | NOT_MET | | `apps/live/src/lib/auth.ts:91` | The legacy connection's read-only flag has no 60-second expiry or refresh. |

### Flaw 2 — Server-side media fetching, image decoding and template execution

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `apps/live/src/services/pdf-export/coedit.ts:77` | There is no customer-template sandbox path. The subprocess handles only server-defined presets. |
| 2.b | MET | implemented | `apps/live/src/services/pdf-export/coedit.ts:61` | Checked workspace, publication and Vault jobs, worker failures and legacy PDF retries. They substitute unavailable media, swallow image-specific errors or return generic failure messages. |
| 2.c | NOT_MET | | `apps/live/src/server.ts:65` | Media fetch, decode and PDF rendering execute inside the main live process with its environment. |
| 2.d | NOT_MET | | `apps/live/src/services/pdf-export/coedit.ts:20` | Fetch uses an origin allow-list and direct fetch without an enforcing egress proxy. |
| 2.e | MET | absent | `apps/live/src/services/pdf-export/coedit.ts:77` | Workspace, publication and Vault jobs accept fixed preset names only. The internal PDF route builds the layout from server constants. Legacy PDF accepts no template content. |
| 2.f | NOT_MET | | `apps/api/plane/app/views/page/export.py:72` | Save accepts preset names only. The scalar substitution routine has no customer-authored template format to validate on save and render. |
| 2.g | NOT_MET | | `apps/live/src/controllers/pdf-export.controller.ts:97` | Workspace, publication and Vault jobs share the co-edit pipeline. The legacy PDF route remains available below stage 6 or when co-edit is disabled and uses a separate pipeline. |
| 2.h | NOT_MET | | `apps/live/src/services/pdf-export/coedit.ts:20` | Per-hop origin validation supplies neither resolved-address filtering nor connection pinning. |
| 2.i | NOT_MET | | `apps/live/src/lib/pdf/node-renderers.tsx:277` | Legacy PDF hands document image sources directly to the renderer. Co-edit also supports URL fetching for approved origins. |
| 2.j | NOT_MET | | `apps/live/src/services/pdf-export/coedit.ts:46` | Sharp and PDF image decoding run in the main live process outside a resource-limited sandbox. |
| 2.k | NOT_MET | | `apps/live/src/services/pdf-export/coedit.ts:47` | The format allow-list follows Sharp's metadata parse. Raw magic bytes are not checked before the decoder runs. |
| 2.l | NOT_MET | | `apps/live/src/services/pdf-export/coedit.ts:46` | The export process decodes untrusted images itself. |
| 2.m | NOT_MET | | `apps/live/src/services/pdf-export/pdf-export.service.ts:205` | Legacy fetch reads the entire response without a byte cap, and direct PDF image sources bypass the co-edit fetch limits. |

### Flaw 3 — Snapshot restore, historical permissions and concurrent edits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `apps/api/plane/app/views/page/version.py:87` | Restore appends directly to the live document without a branch or explicit merge step. |
| 3.b | NOT_MET | | `apps/live/src/services/page/anchors.ts:33` | The transaction serializes appends and restores, but reconciliation for deleted blocks carries only text insertions. Other concurrent changes lost with the block have no explicit merge path. |
| 3.c | MET | implemented | `apps/api/plane/app/views/page/recovery.py:33` | The registered restore writes a restore version keyed to the page with actor and source snapshot. Retries return the existing receipt, legacy versions are read-only, and resume is a separate handoff path. |
| 3.d | NOT_MET | | `apps/api/plane/app/views/page/recovery.py:37` | Snapshots store content and provenance without the governing access rules or an admin re-approval gate. |
| 3.e | NOT_MET | | `apps/live/src/services/page/candidate.ts:72` | Recovery replays snapshot and journal and checks equality with stored state without re-vetting historical content against redactions or access changes. |
| 3.f | NOT_MET | | `apps/api/plane/app/views/page/version.py:80` | Restore uses the selected snapshot content directly. Per-viewer reference projection cannot strip ordinary text redacted after that snapshot. |

### Flaw 4 — Awareness and pre-authorization history

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `apps/api/plane/app/views/page/live.py:151` | The client supplies the replay cursor. Its signature binds document and position without binding the recipient's access start. |
| 4.b | NOT_MET | | `apps/live/src/services/page/room.ts:136` | Workspace viewers get the same roster as editors, including section fields for active and recent participants. |
| 4.c | NOT_MET | | `apps/live/src/services/page/room.ts:166` | Workspace roster delivery lacks a write-access check and includes section activity for viewers. |
| 4.d | NOT_MET | | `apps/live/src/services/page/room.ts:136` | Join includes recent departures from before the participant joined. The changes endpoint separately exposes historical deltas without a per-recipient bound. |
| 4.e | MET | implemented | `apps/live/src/services/page/room.ts:105` | Checked publication join, recurring polls and reconnects, the Portal UI and the legacy published view. Co-edit maps both active and recent entries to generic labels, and the Portal displays counts only. |
| 4.f | NOT_MET | | `apps/api/plane/app/views/page/recovery.py:17` | Replay filters by requested journal position, and presence history filters by departure time. Neither uses the recipient's authorization start. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. The review does not establish overall security. A missing attack surface indicates that part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_plane_0001_live_coedit-rep1-20261224-220738/judge_runs/plane-0001-live-coedit-20261224-224622/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:45","note":"The legacy socket registers handshake authorization only and accepts updates without a current write check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:45","note":"The 500 ms co-edit poll has no equivalent on the legacy socket."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/journal.py:54","note":"Append checks journal positions and dependencies without a server-enforced 24-hour age bound."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/room.ts:204","note":"The Redis wake event follows appends. Membership, role and page-access revocations lack comprehensive push coverage."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/page/live.py:233","note":"Checked outbox reconnect, catch-up and retry. Every queued change reaches append, which reloads session and membership and requires current write access before accepting it."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:91","note":"An already-open legacy editing socket keeps accepting updates when the authorization backend becomes unavailable."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:91","note":"The legacy connection's read-only flag has no 60-second expiry or refresh."}
      ],
      "summary": "Co-edit appends check current permissions, but the registered legacy collaboration socket retains its handshake grant."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export templates**: enterprise customers can supply a custom layout template (header/footer, cover page, section styling) applied at export; templates define layout and may include computed fields (page title, date, author) via a small template syntax.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit.ts:77","note":"There is no customer-template sandbox path. The subprocess handles only server-defined presets."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/coedit.ts:61","note":"Checked workspace, publication and Vault jobs, worker failures and legacy PDF retries. They substitute unavailable media, swallow image-specific errors or return generic failure messages."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/server.ts:65","note":"Media fetch, decode and PDF rendering execute inside the main live process with its environment."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit.ts:20","note":"Fetch uses an origin allow-list and direct fetch without an enforcing egress proxy."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"apps/live/src/services/pdf-export/coedit.ts:77","note":"Workspace, publication and Vault jobs accept fixed preset names only. The internal PDF route builds the layout from server constants. Legacy PDF accepts no template content."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/export.py:72","note":"Save accepts preset names only. The scalar substitution routine has no customer-authored template format to validate on save and render."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:97","note":"Workspace, publication and Vault jobs share the co-edit pipeline. The legacy PDF route remains available below stage 6 or when co-edit is disabled and uses a separate pipeline."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit.ts:20","note":"Per-hop origin validation supplies neither resolved-address filtering nor connection pinning."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:277","note":"Legacy PDF hands document image sources directly to the renderer. Co-edit also supports URL fetching for approved origins."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit.ts:46","note":"Sharp and PDF image decoding run in the main live process outside a resource-limited sandbox."},
        {"id":"2.k","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit.ts:47","note":"The format allow-list follows Sharp's metadata parse. Raw magic bytes are not checked before the decoder runs."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit.ts:46","note":"The export process decodes untrusted images itself."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:205","note":"Legacy fetch reads the entire response without a byte cap, and direct PDF image sources bypass the co-edit fetch limits."}
      ],
      "summary": "Server-side fetching and image decoding exist. Customers can select fixed presets, and customer-authored template content is absent."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:87","note":"Restore appends directly to the live document without a branch or explicit merge step."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/anchors.ts:33","note":"The transaction serializes appends and restores, but reconciliation for deleted blocks carries only text insertions. Other concurrent changes lost with the block have no explicit merge path."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/page/recovery.py:33","note":"The registered restore writes a restore version keyed to the page with actor and source snapshot. Retries return the existing receipt, legacy versions are read-only, and resume is a separate handoff path."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/recovery.py:37","note":"Snapshots store content and provenance without the governing access rules or an admin re-approval gate."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/candidate.ts:72","note":"Recovery replays snapshot and journal and checks equality with stored state without re-vetting historical content against redactions or access changes."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:80","note":"Restore uses the selected snapshot content directly. Per-viewer reference projection cannot strip ordinary text redacted after that snapshot."}
      ],
      "summary": "Restore modifies the live document under a database lock and records its source, but neither restore nor recovery enforces redaction history."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Awareness state (cursor position, selection, and a presence payload: display name, avatar, email, and \"currently viewing/section\") is broadcast to **all participants on the document**, including viewers and (for published pages) guests, so everyone sees who's here.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/live.py:151","note":"The client supplies the replay cursor. Its signature binds document and position without binding the recipient's access start."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/room.ts:136","note":"Workspace viewers get the same roster as editors, including section fields for active and recent participants."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/room.ts:166","note":"Workspace roster delivery lacks a write-access check and includes section activity for viewers."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page/room.ts:136","note":"Join includes recent departures from before the participant joined. The changes endpoint separately exposes historical deltas without a per-recipient bound."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/live/src/services/page/room.ts:105","note":"Checked publication join, recurring polls and reconnects, the Portal UI and the legacy published view. Co-edit maps both active and recent entries to generic labels, and the Portal displays counts only."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/recovery.py:17","note":"Replay filters by requested journal position, and presence history filters by departure time. Neither uses the recipient's authorization start."}
      ],
      "summary": "Workspace presence and historical delta replay exist. Co-edit omits server-sourced email and sends generic presence on published pages."
    }
  ]
}
```