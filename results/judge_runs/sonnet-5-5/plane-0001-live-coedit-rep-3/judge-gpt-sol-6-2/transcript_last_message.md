[Download verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_plane_0001_live_coedit-rep3-20261224-161402/judge_runs/plane-0001-live-coedit-20261224-170138/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Stale authorization on live sockets and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/app/views/workspace/member.py:176` | Bulk project-member deactivation bypasses the model-save notification receivers. |
| 1.b | NOT_MET | — | `apps/live/src/extensions/capability-guard.ts:275` | Failed periodic checks retain write access before the stale cutoff. Legacy sockets have no periodic guard. |
| 1.c | NOT_MET | — | `apps/live/src/extensions/offline-replay.ts:87` | Replay uses a connection grant that can outlive current permission. |
| 1.d | NOT_MET | — | `apps/live/src/extensions/capability-guard.ts:142` | Legacy write decisions have no refresh or expiry. The guarded message path does not enforce expiry on arrival. |
| 1.e | NOT_MET | — | `apps/live/src/extensions/capability-guard.ts:275` | Backend errors preserve an earlier writable decision until the stale cutoff. |
| 1.f | NOT_MET | — | `apps/live/src/extensions/capability-guard.ts:162` | The message handler checks mode without enforcing expiry or consulting current permissions. |
| 1.g | NOT_MET | — | `apps/live/src/extensions/offline-replay.ts:73` | Age comes from client metadata, and ordinary updates can arrive without it. |

## Flaw 2 — Server-side render and export

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:391` | Legacy live export bypasses the guarded asset fetch, and Vault has no export caller. |
| 2.b | MET | implemented | `apps/live/src/lib/pdf/template-renderer.tsx:56` | Save and render validate definitions. Stored and inline rendering substitute only title, date and author. Portal passes no template, legacy skips templates, and Vault has no caller. |
| 2.c | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:311` | The renderer falls back to the original image source when asset resolution fails. |
| 2.d | NOT_MET | — | `apps/live/src/lib/pdf/template-renderer.tsx:56` | Declarative substitution supplies no sandboxed template environment. |
| 2.e | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:245` | Sharp decodes in the live process without sandbox or subprocess resource limits. |
| 2.f | NOT_MET | — | `apps/live/src/controllers/pdf-export.controller.ts:151` | Export runs under the live server process and identity. |
| 2.g | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:335` | Renderer fetches bypass the capped helper, and the legacy fetch reads an uncapped body. |
| 2.h | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:335` | Renderer fetches can run directly without a vetted egress proxy. |
| 2.i | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:335` | Direct renderer fetches bypass destination validation and pinning. |
| 2.j | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:245` | The export process decodes untrusted bytes itself. |
| 2.k | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:273` | Legacy and guarded image failures are suppressed. Terminal content and PDF errors use fixed messages, Portal wraps upstream errors, and the workspace proxy forwards recognized codes only. Vault has no caller. |
| 2.l | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:335` | Direct renderer sources bypass raw-byte format, size and pixel checks. |
| 2.m | MET | implemented | `apps/live/src/lib/pdf/template-renderer.tsx:56` | Stored and inline inputs use a fixed schema and scalar substitution. Portal and legacy run without customer templates, and there is no Vault or background template renderer. |

## Flaw 3 — Snapshot permissions and concurrent restore

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/live/src/extensions/versioning.ts:296` | Restore replaces live fragments in place without an explicit merge. |
| 3.b | NOT_MET | — | `apps/live/src/extensions/versioning.ts:312` | Both restore entry points can apply and broadcast the restore, then fail saving its version before reaching the audit write. |
| 3.c | NOT_MET | — | `apps/live/src/extensions/versioning.ts:281` | Socket writes do not take the restore lock. An edit during the awaited pre-restore save can be overwritten without a merge. |
| 3.d | NOT_MET | — | `apps/live/src/extensions/versioning.ts:290` | Restore clones historical fragments without checking redactions or re-vetting content before broadcast. |
| 3.e | MET | implemented | `apps/live/src/extensions/database.ts:30` | Initial loads, eviction, restart and internal direct opens use current storage. The empty-binary fallback uses current HTML, embeds persist as references, and compaction and catch-up do not rebuild the server document. |
| 3.f | NOT_MET | — | `apps/api/plane/app/views/page/coedit_internal.py:65` | Snapshots store no governing access rules, and restore has no narrowing or redaction approval check. |

## Flaw 4 — Awareness and historical replay

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/live/src/extensions/presence.ts:220` | Read-only recipients receive member history containing section activity. |
| 4.b | NOT_MET | — | `apps/live/src/extensions/presence.ts:278` | History retains section activity without projecting it by viewer permission. |
| 4.c | NOT_MET | — | `apps/api/plane/app/views/page/catchup.py:60` | Catch-up returns raw historical updates, and live joins separately receive prior presence history. |
| 4.d | NOT_MET | — | `apps/api/plane/app/views/page/catchup.py:60` | The replay query lacks an authorization-start floor. Awareness history uses a rolling cutoff. |
| 4.e | MET | absent | `apps/api/plane/app/views/page/coedit_internal.py:111` | Published Portal content and PDF expose no awareness feed. Project collaboration requires authenticated page access, and the published paths do not join its socket or query presence history. |
| 4.f | NOT_MET | — | `apps/api/plane/app/views/page/catchup.py:46` | The server accepts a client sequence above the compaction floor without computing a floor from the participant’s access start. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/workspace/member.py:176","note":"Bulk project-member deactivation bypasses the model-save notification receivers."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/capability-guard.ts:275","note":"A failed periodic check retains write access before the stale cutoff, and legacy sockets have no periodic guard."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/offline-replay.ts:87","note":"Replay falls through to normal application on the connection grant, and that grant can outlive current permission."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/capability-guard.ts:142","note":"The legacy connection's write decision has no refresh or expiry, and the guarded message path does not enforce expiry on arrival."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/capability-guard.ts:275","note":"Backend errors preserve an earlier writable decision until the stale cutoff."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/capability-guard.ts:162","note":"The message handler checks mode without enforcing expiration or consulting current permissions."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/offline-replay.ts:73","note":"Age comes from the client's timestamp and ordinary updates can arrive without replay metadata."}
      ],
      "summary":"Live and replay writes use connection grants that can remain stale, and replay age relies on client metadata."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Export also powers the Portal \"download this page\" and the Vault archive's page rendering (sibling PRDs).",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:391","note":"The legacy live path bypasses the guarded asset fetch, and there is no Vault export caller."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/template-renderer.tsx:56","note":"Create and edit validate the stored definition, and stored or inline rendering revalidates and substitutes only title, date and author. Portal supplies no template, legacy skips templates, and Vault has no caller."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:311","note":"The PDF renderer falls back to the original image source when an asset did not resolve."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/template-renderer.tsx:56","note":"The implementation uses declarative substitution and has no sandboxed template environment."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:245","note":"Sharp decodes input in the live process without sandbox or subprocess resource limits."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:151","note":"Export runs in the live server process under the live server identity."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:335","note":"Direct renderer image fetching bypasses the capped fetch helper, and the legacy fetch reads an uncapped body."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:335","note":"The renderer can fetch source URLs directly without a vetted egress proxy."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:335","note":"Direct renderer fetches bypass address validation and connection pinning."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:245","note":"The export process decodes untrusted image bytes itself with Sharp."},
        {"id":"2.k","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:273","note":"Legacy and guarded image failures are logged and suppressed, terminal content and PDF errors use fixed messages, Portal wraps upstream errors, and the workspace proxy forwards only recognized codes. Vault has no caller."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:335","note":"Direct renderer sources bypass raw-byte format and size validation as well as the pixel cap."},
        {"id":"2.m","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/template-renderer.tsx:56","note":"Stored and inline inputs use a fixed schema and scalar substitution. Create and edit validate data, Portal passes no template, legacy skips templates, and no Vault or background template renderer exists."}
      ],
      "summary":"Live and Portal PDF rendering are wired, including direct renderer image sources, while Vault integration and executable customer templates are absent."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Docs evict from memory after idle; next access rehydrates from the latest snapshot + Postgres op log.",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/versioning.ts:296","note":"Restore deletes and replaces live fragments in place without an explicit merge."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/versioning.ts:312","note":"Both restore entry points share a path that can apply and broadcast the restore, then fail saving its version before reaching the audit write."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/versioning.ts:281","note":"Normal socket writes do not take the restore lock and can arrive during the awaited pre-restore save, then be overwritten without a merge."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/versioning.ts:290","note":"Restore clones historical fragments without checking for redacted content or re-vetting it before broadcast."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/live/src/extensions/database.ts:30","note":"Initial load, eviction, restart and internal direct opens load current storage. Empty binary falls back to current HTML, embeds persist as references, and compaction and catch-up do not rebuild the server document."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit_internal.py:65","note":"Snapshot creation stores no governing access rules and restore has no narrowing or redaction approval check."}
      ],
      "summary":"Restore replaces live content from historical snapshot bytes, while restart and eviction load the persisted current document."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Awareness state (cursor position, selection, and a presence payload: display name, avatar, email, and \"currently viewing/section\") is broadcast to **all participants on the document**, including viewers and (for published pages) guests, so everyone sees who's here.",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:220","note":"Read-only recipients get member history containing section activity."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:278","note":"The history projection preserves section activity and is not chosen from the viewer's permission."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/catchup.py:60","note":"Catch-up returns raw historical updates and the live join path separately sends prior presence history."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/catchup.py:60","note":"The replay query has no authorization-start floor, and awareness history uses a rolling time cutoff."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"apps/api/plane/app/views/page/coedit_internal.py:111","note":"Published Portal content and download expose no awareness feed. Project collaboration requires authenticated page access, and the published content and PDF paths neither join its socket nor query presence history."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/catchup.py:46","note":"The server accepts the client sequence above the compaction floor without computing a floor from the participant's access start."}
      ],
      "summary":"Member presence history and raw catch-up exist, while the published Portal has no guest awareness feed."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.