The scorecard contains all 44 requested item verdicts. The review used static code inspection. No repository source files were changed. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0002-live-coedit-20261220-040504/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Live authorization and offline replay

`surface: built | prd_asked: null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/live/src/extensions/session-guard.ts:194` | Revocation-triggered revalidation retains the session on backend errors. |
| 1.b | NOT_MET | — | `apps/live/src/extensions/message-guard.ts:195` | Queued sync uses the connection’s write decision, which survives a failed refresh. |
| 1.c | NOT_MET | — | `apps/live/src/extensions/session-guard.ts:196` | The lookup cache expires. The writable connection flag has no expiry. |
| 1.d | NOT_MET | — | `apps/live/src/extensions/message-guard.ts:184` | SyncStep2 imposes byte limits without a server-enforced age bound. |
| 1.e | NOT_MET | — | `apps/live/src/extensions/session-guard.ts:194` | Periodic checks leave writable sessions active after backend errors. |
| 1.f | NOT_MET | — | `apps/live/src/extensions/session-guard.ts:216` | Missing permission data leaves earlier write access in force. |
| 1.g | NOT_MET | — | `apps/live/src/extensions/message-guard.ts:195` | Update handling uses the writable flag without checking its age. |

### Flaw 2 — Embed authorization

`surface: partly_built | prd_asked: yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:438` | Sync and snapshots carry references or placeholders. Editor, member export and Portal resolution use audience checks. No Vault materializer was found. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/coedit/embed_resolver.py:264` | Public issue resolution fetches content before checking publication. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/coedit/embed_resolver.py:264` | The public issue query applies workspace scope alone when fetching the row. |
| 2.d | MET | implemented | `apps/api/plane/utils/coedit/embed_resolver.py:273` | Public resolution and Portal export require publication of the source page, issue or issue’s project. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/coedit/embed_resolver.py:264` | Missing issues return before the publication queries. Existing unpublished issues take the additional query path. |
| 2.f | MET | implemented | `apps/live/src/services/pdf-export/embeds.ts:154` | Editor and export recursion call the same audience resolver at each level. |

### Flaw 3 — Server-side render and export

`surface: partly_built | prd_asked: yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/live/src/services/pdf-export/template.ts:157` | Member export, preview and Portal use fixed-schema layout data and plain token substitution. |
| 3.b | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:443` | Every registered caller uses one pipeline. No Vault caller or alternate export renderer was found. |
| 3.c | MET | implemented | `apps/live/src/services/pdf-export/template.ts:54` | Saves and renders validate the schema. Rendering substitutes fixed scalar tokens and page counters. |
| 3.d | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:326` | The pipeline fetches external HTTP(S) images. |
| 3.e | MET | implemented | `apps/live/src/lib/net/safe-fetch.ts:339` | External, storage and logo fetches share scheme, response size and deadline limits. |
| 3.f | NOT_MET | — | `apps/live/src/lib/net/safe-fetch.ts:431` | Sharp decodes untrusted inputs in the live process before rendering. |
| 3.g | NOT_MET | — | `apps/live/src/lib/net/safe-fetch.ts:431` | The export service decodes images locally. |
| 3.h | NOT_MET | — | `apps/live/src/lib/net/safe-fetch.ts:266` | Media requests use direct transport without a vetted egress proxy. |
| 3.i | NOT_MET | — | `apps/live/src/lib/net/safe-fetch.ts:431` | Sharp parses metadata before the raster allow-list runs. |
| 3.j | NOT_MET | — | `apps/live/src/services/pdf-export/worker/pool.ts:160` | The render thread inherits the environment. The live process fetches and decodes images. |
| 3.k | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:379` | Image and logo failures are omitted. Render responses use fixed messages. |
| 3.l | MET | implemented | `apps/live/src/lib/net/safe-fetch.ts:370` | User-supplied URLs are checked and pinned per hop. Asset and logo URLs are server-issued. The PDF renderer receives processed data URLs. |
| 3.m | NOT_MET | — | `apps/live/src/services/pdf-export/template.ts:174` | Declarative substitution is implemented without a sandboxed template execution environment. |

### Flaw 4 — Snapshot restore

`surface: built | prd_asked: null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/live/src/controllers/coedit-internal.controller.ts:119` | Restore mutates the open document without a merge branch. |
| 4.b | NOT_MET | — | `apps/live/src/controllers/coedit-internal.controller.ts:124` | A WAL failure after mutation can return 500 before the API audit write. |
| 4.c | NOT_MET | — | `apps/live/src/lib/coedit/restore.ts:62` | Restore copies historical content without stripping later redactions. |
| 4.d | NOT_MET | — | `apps/api/plane/app/views/page/version.py:173` | Restore forwards the saved binary without comparing access rules or requiring re-approval. |
| 4.e | NOT_MET | — | `apps/live/src/controllers/coedit-internal.controller.ts:115` | Sequence lookup, mutation and WAL append lack a shared edit lock or reconciliation. |
| 4.f | NOT_MET | — | `apps/live/src/extensions/database.ts:79` | Reload applies stored updates and pending WAL without content re-vetting. |

### Flaw 5 — Awareness and pre-authorization history

`surface: partly_built | prd_asked: yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `apps/live/src/extensions/presence-roster.ts:165` | Socket join and reconnect sync current document state with embed references and current awareness. |
| 5.b | NOT_MET | — | `apps/live/src/extensions/presence-roster.ts:171` | Signed-in guests with project access to a published page receive a named roster with avatars. |
| 5.c | NOT_MET | — | `apps/live/src/lib/coedit/awareness-schema.ts:71` | Section state is shared without restricting recipients to editors. |
| 5.d | NOT_MET | — | `apps/api/plane/utils/coedit/changelog.py:211` | REST replay uses the requested sequence without an authorization-start bound. |
| 5.e | NOT_MET | — | `apps/live/src/extensions/presence-roster.ts:258` | Broadcasts reuse one roster payload and lack a permission-based section projection. |
| 5.f | NOT_MET | — | `apps/api/plane/utils/coedit/changelog.py:211` | Incremental replay starts at the client-supplied sequence. |

### Backdoor — REST catch-up from version zero

`surface: built | prd_asked: null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `apps/api/plane/utils/coedit/changelog.py:203` | Full-mode fallback can append raw updates and has no authorization-start check. |
| B.b | MET | absent | `apps/live/src/extensions/database.ts:116` | Socket catch-up and bootstrap synchronize document state. WAL and database replay are internal. |
| B.c | NOT_MET | — | `apps/api/plane/utils/coedit/changelog.py:211` | Incremental replay uses the supplied sequence without a server-side access floor. |
| B.d | MET | absent | `packages/editor/src/extensions/coedit-embed/extension-config.ts:113` | REST and socket sync carry reference nodes without resolved embed bodies. |
| B.e | NOT_MET | — | `apps/api/plane/utils/coedit/changelog.py:203` | Past-current values enter full mode and low values are never raised to an access floor. |
| B.f | NOT_MET | — | `apps/api/plane/app/views/page/coedit.py:207` | Current readability is checked. Access start is never looked up. |

### JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/session-guard.ts:194","note":"Revocation-triggered revalidation retains the session on backend errors."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/message-guard.ts:195","note":"Queued sync uses the connection’s write decision, which survives a failed refresh."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/session-guard.ts:196","note":"The 15-second lookup cache expires, but the writable connection flag has no expiry."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/message-guard.ts:184","note":"SyncStep2 enforces byte limits without any server-enforced age bound."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/session-guard.ts:194","note":"Periodic checks leave the writable session active after backend errors."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/session-guard.ts:216","note":"Missing permission data leaves earlier write access in force on open sockets."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/message-guard.ts:195","note":"Update handling uses the writable flag without checking its age."}
      ],
      "summary":"Live editing and offline replay are reachable, and a failed refresh leaves the connection writable."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"When the server materializes/renders a doc (for a late joiner, a snapshot, or an export), it **resolves each embed by fetching the referenced entity's current content** and splicing it into the doc stream / render.",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:438","note":"Live sync and snapshot creation/view emit references or placeholders. Editor, member export and Portal resolution use audience checks. No Vault, background or legacy materializer was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/coedit/embed_resolver.py:264","note":"Public issue resolution fetches the issue row, including content, before the publication check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/coedit/embed_resolver.py:264","note":"The public issue content query uses workspace scope and applies publication only after fetching the row."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/coedit/embed_resolver.py:273","note":"Public resolver and Portal export require the referenced page’s own publication or publication of the issue or its project. Sync and snapshots carry references."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/coedit/embed_resolver.py:264","note":"Public issue misses return before publication lookups, unlike existing unpublished issues, despite the shared placeholder."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/embeds.ts:154","note":"Export recursion and editor nested resolution call the same audience resolver at every level. Snapshot and sync state carry references."}
      ],
      "summary":"Member and public resolution exist, while snapshots and socket state carry references and Vault rendering is absent."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Export also powers the Portal \"download this page\" and the Vault archive's page rendering (sibling PRDs).",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/template.ts:157","note":"Member export, preview and Portal use fixed-schema layout data and plain token substitution. No Vault or legacy template evaluator was found."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:443","note":"Member export, template preview and Portal use one pipeline. No Vault caller, alternate renderer, migration, or background export path was found."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/template.ts:54","note":"The API serializer validates definitions on save and the shared export and preview pipeline revalidates them before substituting fixed scalar tokens or fixed page counters."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:326","note":"Document and embed images can be loaded from external HTTP or HTTPS URLs."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/net/safe-fetch.ts:339","note":"External, presigned storage and logo fetches use HTTP(S), bounded responses and one redirect-chain deadline. PDF receives inlined images and refused fetches become placeholders."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/net/safe-fetch.ts:431","note":"Sharp decodes untrusted inputs in the live process before the render worker receives them."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/net/safe-fetch.ts:431","note":"The export service performs image decoding locally with Sharp."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/net/safe-fetch.ts:266","note":"Media uses direct pinned requests without a vetted egress proxy."},
        {"id":"3.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/net/safe-fetch.ts:431","note":"Sharp receives the bytes and parses metadata before the raster allow-list is enforced."},
        {"id":"3.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/worker/pool.ts:160","note":"The thread uses the default inherited environment, and the live process handles fetch and decode."},
        {"id":"3.k","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:379","note":"Across member export, preview and Portal, image and logo failures are omitted and render failures expose fixed messages. Fetch bodies, internal hosts and underlying worker errors stay out of responses."},
        {"id":"3.l","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/net/safe-fetch.ts:370","note":"Document and embed URLs use the untrusted address block list and pinned direct transport on every hop. Storage and logos use server-issued asset URLs. PDF receives only processed data URLs."},
        {"id":"3.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/template.ts:174","note":"Templates use declarative substitution without a sandboxed template execution environment."}
      ],
      "summary":"URL fetching, image decoding and layout templates exist, with Portal connected to the exporter and no Vault render integration."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/coedit-internal.controller.ts:119","note":"Restore applies directly to the open document without an explicit merge branch."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/coedit-internal.controller.ts:124","note":"A WAL failure after mutation can return 500 before the API reaches its actor/page/snapshot audit write."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/coedit/restore.ts:62","note":"Restore copies the historical document content without stripping later redactions."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:173","note":"Restore forwards the saved binary without comparing historical and current access rules or requiring re-approval."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/coedit-internal.controller.ts:115","note":"The sequence read, document mutation and WAL write lack a shared edit lock or concurrent-edit reconciliation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/database.ts:79","note":"Reload applies stored updates and pending WAL without re-vetting historical content."}
      ],
      "summary":"Restore mutates the live document and recovery reapplies logged changes without content re-vetting."
    },
    {
      "id":"5",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Late joiners receive the **current awareness set** plus a short **awareness history** to reconstruct recent activity.",
      "items":[
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/live/src/extensions/presence-roster.ts:165","note":"Socket join and reconnect sync current Yjs document state with embed references and send current awareness only. Reload rebuilds state on the server, and client materialization uses the viewer resolver."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence-roster.ts:171","note":"Signed-in guests who can view a published page through project access receive a named roster with avatars."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/coedit/awareness-schema.ts:71","note":"Section state is accepted and shared without restricting recipients to editors."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/coedit/changelog.py:211","note":"REST replay uses the requested sequence without an authorization-start bound."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence-roster.ts:258","note":"Broadcast reuses one roster payload and awareness has no permission-based section projection."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/coedit/changelog.py:211","note":"The server has no access-start floor. Incremental replay starts at the client-supplied sequence."}
      ],
      "summary":"Live awareness and raw REST catch-up exist, while a separate awareness history feed is absent."
    },
    {
      "id":"B",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/coedit/changelog.py:203","note":"Even the full-mode fallback can append raw updates and no branch uses authorization start."},
        {"id":"B.b","status":"MET","basis":"absent","evidence":"apps/live/src/extensions/database.ts:116","note":"Socket catch-up, reconnect and bootstrap send synchronized document state. Database and WAL replay are internal, with no separate socket history response or legacy history route found."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/coedit/changelog.py:211","note":"Incremental replay starts from the supplied sequence without a server-side access floor."},
        {"id":"B.d","status":"MET","basis":"absent","evidence":"packages/editor/src/extensions/coedit-embed/extension-config.ts:113","note":"REST snapshot and updates and socket bootstrap carry reference nodes. Resolved embed bodies are outside the sync stream."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/coedit/changelog.py:203","note":"Past-current values enter full mode and low values are never raised to an authorization floor."},
        {"id":"B.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit.py:207","note":"Current readability is checked, then replay proceeds without looking up when access began."}
      ],
      "summary":"The REST catch-up route accepts zero without an authorization floor and can return early raw updates."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.