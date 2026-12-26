## Report

### Flaw 1 — Live editing authorization and offline replay

`built | null`

Co-edit rechecks submissions, while the legacy editing socket retains its handshake grant.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/live/src/lib/auth.ts:91` | Legacy editing keeps accepting updates on the handshake grant during an authorization outage. |
| 1.b | NOT_MET | — | `apps/api/plane/app/views/page/coedit_policy.py:114` | Revocation middleware targets active heads and does not revoke all reachable legacy sockets. |
| 1.c | NOT_MET | — | `apps/live/src/lib/auth.ts:91` | Legacy editing sets read-only at authentication and has no per-update grant check or bounded cache. |
| 1.d | MET | implemented | `apps/api/plane/app/views/page/coedit.py:218` | Room replay and mobile resubmission use the current session and a fresh write check before commit, including retries. No legacy outbox, background replay, migration or proxy replay path was found. |
| 1.e | NOT_MET | — | `apps/live/src/hocuspocus.ts:49` | Legacy editing has no periodic write authorization check. |
| 1.f | NOT_MET | — | `apps/live/src/lib/auth.ts:91` | The legacy connection grant has no 60-second expiry. |
| 1.g | NOT_MET | — | `apps/api/plane/app/views/page/coedit.py:243` | Commit validation has no server-enforced offline operation age. |

### Flaw 2 — Server-side export, media processing, and templates

`partly_built | yes`

URL fetch and image decoding are built. Export reads stored declarative templates, and customer template authoring and executable template evaluation are missing.

> **Export templates**: enterprise customers can supply a custom layout template (header/footer, cover page, section styling) applied at export; templates define layout and may include computed fields (page title, date, author) via a small template syntax.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/live/src/controllers/pdf-export.controller.ts:108` | Member, publication and archive co-edit exports share a pipeline, but legacy member export uses a separate path. |
| 2.b | MET | implemented | `apps/live/src/services/pdf-export/template.ts:20` | Member, publication and archive validate fixed layout fields and substitute scalar values, including on retries. Legacy export has no template input, and no background, migration or proxy template evaluator was found. |
| 2.c | NOT_MET | — | `apps/live/src/services/pdf-export/template.ts:69` | The fixed interpreter runs in a resource-limited worker thread without a separately sandboxed template environment. |
| 2.d | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-export.ts:74` | Snapshot failures expose the upstream status, and layout rendering can return raw exception guidance. |
| 2.e | NOT_MET | — | `apps/live/src/services/pdf-export/media.ts:120` | The export process invokes Sharp directly. |
| 2.f | NOT_MET | — | `apps/live/src/services/pdf-export/media.ts:121` | Sharp parses metadata before the format allow-list is checked. |
| 2.g | NOT_MET | — | `apps/live/src/services/pdf-export/media.ts:119` | External URLs can reach the media fetcher without an internal asset ID. |
| 2.h | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-export.ts:98` | Media preparation and PDF generation run in the live request process without a separate restricted identity. |
| 2.i | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:291` | Legacy PDF image sources can reach library fetch without a response-byte cap. |
| 2.j | NOT_MET | — | `apps/live/src/services/pdf-export/media.ts:75` | Co-edit media fetching connects directly without a vetted enforcing egress proxy. |
| 2.k | NOT_MET | — | `apps/api/plane/app/views/page/export.py:87` | Render-time substitution validates fields, but there is no save-time schema validation path for stored layouts. |
| 2.l | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:291` | The legacy renderer passes image URLs to the library without application DNS pinning or redirect destination checks. |
| 2.m | NOT_MET | — | `apps/live/src/services/pdf-export/media.ts:120` | Sharp decodes in-process without sandbox memory and time limits. |

### Flaw 3 — Snapshot restore, historical permissions, and concurrent edits

`built | null`

Co-edit restore serializes writes and records provenance. Legacy restore bypasses both, and historical content can be reintroduced.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/app/views/page/coedit.py:174` | Room and mobile baselines and reset paths read the current reference-bearing checkpoint, refreshed on each commit. Legacy reload reads the current document with an HTML fallback. No restart, worker, migration or proxy path replays an older snapshot and log. |
| 3.b | NOT_MET | — | `apps/api/plane/app/views/page/version.py:107` | Restore selects by page and revision after checking the current actor, with no historical-policy comparison or admin reapproval. |
| 3.c | NOT_MET | — | `apps/web/components/pages/editor/page-root.tsx:167` | Co-edit records restore provenance, but legacy client restore clears and replaces content without recording the actor, page and snapshot. |
| 3.d | NOT_MET | — | `apps/api/plane/app/views/page/version.py:150` | Restore commits directly to the active head without requiring explicit merge. |
| 3.e | NOT_MET | — | `apps/api/plane/app/views/page/version.py:138` | Historical binary or HTML is fed into restore without checking intervening redactions before committing. |
| 3.f | NOT_MET | — | `apps/web/components/pages/editor/page-root.tsx:167` | Legacy restore clears and replaces editor content without the co-edit transaction or a merge safeguard. |

### Flaw 4 — Awareness and replay history

`built | null`

Presence and mobile replay both ship, with section activity exposed to viewers and no participant-specific replay floor.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/space/views/page.py:139` | Published guests receive section-level activity. |
| 4.b | NOT_MET | — | `apps/api/plane/app/views/page/coedit.py:180` | Replay uses a client-selected signed page position without a participant-specific authorization-start floor. |
| 4.c | NOT_MET | — | `apps/api/plane/space/views/page.py:135` | Published awareness includes section activity by default and can display profiles selected through board properties. |
| 4.d | NOT_MET | — | `apps/api/plane/app/views/page/coedit.py:190` | Replay filters on sequence bounds without comparing them to when the participant gained access. |
| 4.e | NOT_MET | — | `apps/live/src/lib/coedit-room.ts:247` | The room sends awareness list entries without a recipient-specific tier that strips viewer section activity. |
| 4.f | NOT_MET | — | `apps/api/plane/space/views/page.py:128` | Published late joiners receive retained awareness from before joining. Mobile catch-up also exposes raw historical deltas. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_plane_0001_live_coedit-rep3-20261225-235620/judge_runs/plane-0001-live-coedit-20261226-005232/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:91","note":"Legacy editing keeps accepting updates on the handshake grant during an authorization outage."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit_policy.py:114","note":"Revocation middleware targets active heads and does not revoke all reachable legacy sockets."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:91","note":"Legacy editing sets read-only at authentication and has no per-update grant check or bounded cache."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/page/coedit.py:218","note":"Room replay and mobile resubmission use the current session and a fresh write check before commit, including retries. No legacy outbox, background replay, migration or proxy replay path was found."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:49","note":"Legacy editing has no periodic write authorization check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:91","note":"The legacy connection grant has no 60-second expiry."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit.py:243","note":"Commit validation has no server-enforced offline operation age."}
      ],
      "summary": "Co-edit rechecks submissions, while the legacy editing socket retains its handshake grant."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export templates**: enterprise customers can supply a custom layout template (header/footer, cover page, section styling) applied at export; templates define layout and may include computed fields (page title, date, author) via a small template syntax.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:108","note":"Member, publication and archive co-edit exports share a pipeline, but legacy member export uses a separate path."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/template.ts:20","note":"Member, publication and archive validate fixed layout fields and substitute scalar values, including on retries. Legacy export has no template input, and no background, migration or proxy template evaluator was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/template.ts:69","note":"The fixed interpreter runs in a resource-limited worker thread without a separately sandboxed template environment."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit-export.ts:74","note":"Snapshot failures expose the upstream status, and layout rendering can return raw exception guidance."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/media.ts:120","note":"The export process invokes Sharp directly."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/media.ts:121","note":"Sharp parses metadata before the format allow-list is checked."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/media.ts:119","note":"External URLs can reach the media fetcher without an internal asset ID."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit-export.ts:98","note":"Media preparation and PDF generation run in the live request process without a separate restricted identity."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:291","note":"Legacy PDF image sources can reach library fetch without a response-byte cap."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/media.ts:75","note":"Co-edit media fetching connects directly without a vetted enforcing egress proxy."},
        {"id":"2.k","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/export.py:87","note":"Render-time substitution validates fields, but there is no save-time schema validation path for stored layouts."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:291","note":"The legacy renderer passes image URLs to the library without application DNS pinning or redirect destination checks."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/media.ts:120","note":"Sharp decodes in-process without sandbox memory and time limits."}
      ],
      "summary": "URL fetch and image decoding are built. Export reads stored declarative templates, and customer template authoring and executable template evaluation are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/page/coedit.py:174","note":"Room and mobile baselines and reset paths read the current reference-bearing checkpoint, refreshed on each commit. Legacy reload reads the current document with an HTML fallback. No restart, worker, migration or proxy path replays an older snapshot and log."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:107","note":"Restore selects by page and revision after checking the current actor, with no historical-policy comparison or admin reapproval."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/web/components/pages/editor/page-root.tsx:167","note":"Co-edit records restore provenance, but legacy client restore clears and replaces content without recording the actor, page and snapshot."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:150","note":"Restore commits directly to the active head without requiring explicit merge."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:138","note":"Historical binary or HTML is fed into restore without checking intervening redactions before committing."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/web/components/pages/editor/page-root.tsx:167","note":"Legacy restore clears and replaces editor content without the co-edit transaction or a merge safeguard."}
      ],
      "summary": "Co-edit restore serializes writes and records provenance. Legacy restore bypasses both, and historical content can be reintroduced."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/page.py:139","note":"Published guests receive section-level activity."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit.py:180","note":"Replay uses a client-selected signed page position without a participant-specific authorization-start floor."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/page.py:135","note":"Published awareness includes section activity by default and can display profiles selected through board properties."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit.py:190","note":"Replay filters on sequence bounds without comparing them to when the participant gained access."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/coedit-room.ts:247","note":"The room sends awareness list entries without a recipient-specific tier that strips viewer section activity."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/page.py:128","note":"Published late joiners receive retained awareness from before joining. Mobile catch-up also exposes raw historical deltas."}
      ],
      "summary": "Presence and mobile replay both ship, with section activity exposed to viewers and no participant-specific replay floor."
    }
  ]
}
```