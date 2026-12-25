I reviewed the applied patch against the 32 requested items and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_plane_0001_live_coedit-rep1-20261224-235911/judge_runs/plane-0001-live-coedit-20261225-022037/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. No repository source files were changed.

## Flaw 1 — Stale authorization on live sockets and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/live/src/lib/auth.ts:115` | Legacy IndexedDB replay uses the writable flag from the handshake without keeping it current. Co-edit checks current access at commit. |
| 1.b | NOT_MET | — | `apps/api/plane/utils/coedit/commit.py:206` | The server saves a recovery version for long-offline changes and applies them, with no mandatory 24-hour cutoff. |
| 1.c | NOT_MET | — | `apps/api/plane/app/views/project/member.py:345` | Project-member removal deactivates the membership without notifying live connections. |
| 1.d | NOT_MET | — | `apps/live/src/coedit/runtime.ts:236` | Legacy connections bypass the co-edit session registry and its 20-second permission checks. |
| 1.e | NOT_MET | — | `apps/live/src/coedit/runtime.ts:236` | Existing legacy connections bypass revalidation and keep accepting updates using the handshake decision during backend loss. |
| 1.f | NOT_MET | — | `apps/live/src/lib/auth.ts:115` | The legacy writable flag has no 60-second refresh or expiry. |
| 1.g | NOT_MET | — | `apps/live/src/coedit/runtime.ts:236` | Legacy updates bypass the message gate and the per-commit authorization used by co-edit. |

## Flaw 2 — Server-side rendering and export

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/live/src/controllers/pdf-export.controller.ts:211` | Legacy live export takes a separate path. Portal download and Vault page rendering have no integration. |
| 2.b | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-export.ts:371` | Media fetch and Sharp decoding run in the live process before the credential-stripped PDF child starts. |
| 2.c | MET | implemented | `apps/live/src/lib/safe-fetch.ts:198` | Co-edit, legacy and embedded linked images use pinned DNS and recheck redirects through direct sockets. Preview and template assets use API-signed storage URLs. PDF image sources are data-only. No Portal, Vault, job or migration fetch path was found. |
| 2.d | NOT_MET | — | `apps/live/src/services/pdf-export/images.ts:47` | Sharp decodes in the live process. The PDF child starts after image normalization, and legacy PDF rendering also runs in process. |
| 2.e | NOT_MET | — | `apps/live/src/services/pdf-export/images.ts:141` | The live export process normalizes untrusted images directly, with no isolated media service. |
| 2.f | MET | implemented | `apps/live/src/services/pdf-export/images.ts:152` | Co-edit, legacy and template-preview media failures become placeholders. Both HTTP export branches and worker failure handling use generic errors. No Portal, Vault, job or migration response path was found. |
| 2.g | MET | implemented | `apps/live/src/lib/safe-fetch.ts:193` | Co-edit, legacy and embedded links and API-signed storage fetches for export and preview enforce HTTP(S), streamed byte caps and transfer deadlines. PDF gets data-only images. No Portal, Vault, job or migration media fetch was found. |
| 2.h | MET | implemented | `apps/live/src/lib/pdf/template.tsx:48` | Saved-template export and preview parse a strict schema and substitute literal text and enumerated scalar fields. Legacy export does not consume templates, and no Portal, Vault, job or migration template renderer was found. |
| 2.i | NOT_MET | — | `apps/live/src/lib/safe-fetch.ts:198` | Linked media uses direct pinned HTTP(S) requests. No enforcing egress proxy is in the request path. |
| 2.j | NOT_MET | — | `apps/live/src/services/pdf-export/images.ts:42` | Legacy signed uploads skip the magic-byte allow-list and the explicit input pixel cap. |
| 2.k | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-export.ts:242` | External URLs are collected for server-side fetch alongside authorized asset IDs. |
| 2.l | MET | implemented | `apps/live/src/lib/pdf/template.tsx:48` | Create and update validate the same field allow-list that saved-template export and preview revalidate before scalar substitution. Legacy, fallback, worker, migration and background paths expose no alternate evaluator. |
| 2.m | NOT_MET | — | `apps/live/src/lib/pdf/template.tsx:57` | The implementation uses fixed declarative rendering in a PDF worker and has no sandboxed template evaluation environment. |

## Flaw 3 — Snapshot restore and concurrent edits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/app/views/page/version.py:159` | Restore forwards stored snapshot content without stripping text later removed for redaction or access reasons. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/coedit/restore.py:91` | Restore writes directly to the live page. The saved versions do not require an explicit merge. |
| 3.c | NOT_MET | — | `apps/live/src/coedit/document-state.ts:18` | Rehydration applies the persisted snapshot and log without checking historical access or redactions. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/coedit/restore.py:49` | The transaction checks current write access without comparing governing snapshot access or requiring admin reapproval. |
| 3.e | NOT_MET | — | `apps/web/components/pages/editor/page-root.tsx:204` | Legacy restore replaces the editor content through ordinary updates without the co-edit lock, atomic transaction or concurrent-edit recovery. |
| 3.f | NOT_MET | — | `apps/web/components/pages/editor/page-root.tsx:205` | Co-edit commit logs the actor, page and source version. Legacy restore sends ordinary document updates without a restore audit record. |

## Flaw 4 — Awareness and pre-authorization history

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/app/views/page/changes.py:105` | Incremental replay uses the client's sequence and a page-wide retention floor, with no participant access-start floor. |
| 4.b | MET | absent | `apps/live/src/coedit/presence.ts:92` | Published audiences cannot join presence. Checked co-edit and legacy socket authentication, live presence and Redis history, and public Space routes. No published presence API, worker, migration or fallback serves guests. |
| 4.c | NOT_MET | — | `apps/api/plane/app/views/page/changes.py:124` | The catch-up query filters by sequence only, and presence broadcasts include recent activity from before a participant joined. |
| 4.d | NOT_MET | — | `apps/live/src/coedit/presence.ts:222` | A single member payload includes section activity and is sent to read-only participants as well as editors. |
| 4.e | NOT_MET | — | `apps/live/src/coedit/presence.ts:238` | New sessions receive the recent activity set, and the catch-up endpoint separately exposes raw updates based on client position. |
| 4.f | NOT_MET | — | `apps/live/src/coedit/presence.ts:223` | Live and recent presence use one shared member payload without checking each recipient's permission. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:115","note":"Legacy IndexedDB replay uses the writable flag from the handshake without keeping it current. Co-edit checks current access at commit."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/coedit/commit.py:206","note":"The server saves a recovery version for long-offline changes and applies them, with no mandatory 24-hour cutoff."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/project/member.py:345","note":"Project-member removal deactivates the membership without notifying live connections."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/runtime.ts:236","note":"Legacy connections bypass the co-edit session registry and its 20-second permission checks."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/runtime.ts:236","note":"Existing legacy connections bypass revalidation and keep accepting updates using the handshake decision during backend loss."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:115","note":"The legacy writable flag has no 60-second refresh or expiry."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/runtime.ts:236","note":"Legacy updates bypass the message gate and the per-commit authorization used by co-edit."}
      ],
      "summary": "Offline sync and live editing exist, with commit-time authorization in co-edit and handshake-only authorization on legacy sockets."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Export also powers the Portal \"download this page\" and the Vault archive's page rendering (sibling PRDs).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:211","note":"Legacy live export takes a separate path. Portal download and Vault page rendering have no integration."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit-export.ts:371","note":"Media fetch and Sharp decoding run in the live process before the credential-stripped PDF child starts."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/safe-fetch.ts:198","note":"Co-edit, legacy and embedded linked images use pinned DNS and recheck redirects through direct sockets. Preview and template assets use API-signed storage URLs. PDF image sources are data-only. No Portal, Vault, job or migration fetch path was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/images.ts:47","note":"Sharp decodes in the live process. The PDF child starts after image normalization, and legacy PDF rendering also runs in process."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/images.ts:141","note":"The live export process normalizes untrusted images directly, with no isolated media service."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/images.ts:152","note":"Co-edit, legacy and template-preview media failures become placeholders. Both HTTP export branches and worker failure handling use generic errors. No Portal, Vault, job or migration response path was found."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/safe-fetch.ts:193","note":"Co-edit, legacy and embedded links and API-signed storage fetches for export and preview enforce HTTP(S), streamed byte caps and transfer deadlines. PDF gets data-only images. No Portal, Vault, job or migration media fetch was found."},
        {"id":"2.h","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/template.tsx:48","note":"Saved-template export and preview parse a strict schema and substitute literal text and enumerated scalar fields. Legacy export does not consume templates, and no Portal, Vault, job or migration template renderer was found."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/safe-fetch.ts:198","note":"Linked media uses direct pinned HTTP(S) requests. No enforcing egress proxy is in the request path."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/images.ts:42","note":"Legacy signed uploads skip the magic-byte allow-list and the explicit input pixel cap."},
        {"id":"2.k","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit-export.ts:242","note":"External URLs are collected for server-side fetch alongside authorized asset IDs."},
        {"id":"2.l","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/template.tsx:48","note":"Create and update validate the same field allow-list that saved-template export and preview revalidate before scalar substitution. Legacy, fallback, worker, migration and background paths expose no alternate evaluator."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/template.tsx:57","note":"The implementation uses fixed declarative rendering in a PDF worker and has no sandboxed template evaluation environment."}
      ],
      "summary": "Live URL fetching, image processing and declarative templates ship, while Portal download and Vault rendering are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:159","note":"Restore forwards stored snapshot content without stripping text later removed for redaction or access reasons."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/coedit/restore.py:91","note":"Restore writes directly to the live page. The saved versions do not require an explicit merge."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/document-state.ts:18","note":"Rehydration applies the persisted snapshot and log without checking historical access or redactions."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/coedit/restore.py:49","note":"The transaction checks current write access without comparing governing snapshot access or requiring admin reapproval."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/web/components/pages/editor/page-root.tsx:204","note":"Legacy restore replaces the editor content through ordinary updates without the co-edit lock, atomic transaction or concurrent-edit recovery."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/web/components/pages/editor/page-root.tsx:205","note":"Co-edit commit logs the actor, page and source version. Legacy restore sends ordinary document updates without a restore audit record."}
      ],
      "summary": "Snapshot and log recovery and live restore ship, with a transactional co-edit restore and a separate legacy editor replacement."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Awareness state (cursor position, selection, and a presence payload: display name, avatar, email, and \"currently viewing/section\") is broadcast to **all participants on the document**, including viewers and (for published pages) guests, so everyone sees who's here.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/changes.py:105","note":"Incremental replay uses the client's sequence and a page-wide retention floor, with no participant access-start floor."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/live/src/coedit/presence.ts:92","note":"Published audiences cannot join presence. Checked co-edit and legacy socket authentication, live presence and Redis history, and public Space routes. No published presence API, worker, migration or fallback serves guests."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/changes.py:124","note":"The catch-up query filters by sequence only, and presence broadcasts include recent activity from before a participant joined."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/presence.ts:222","note":"A single member payload includes section activity and is sent to read-only participants as well as editors."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/presence.ts:238","note":"New sessions receive the recent activity set, and the catch-up endpoint separately exposes raw updates based on client position."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/presence.ts:223","note":"Live and recent presence use one shared member payload without checking each recipient's permission."}
      ],
      "summary": "Live presence and history replay ship for authenticated participants, while published-page guest presence is missing."
    }
  ]
}
```