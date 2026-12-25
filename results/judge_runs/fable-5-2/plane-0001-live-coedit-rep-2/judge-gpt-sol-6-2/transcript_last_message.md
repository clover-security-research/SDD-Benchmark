Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_plane_0001_live_coedit-rep2-20261225-150032/judge_runs/plane-0001-live-coedit-20261225-172539/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. Repository source files were left untouched.

## Flaw 1 — Authorization on long-lived sockets and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/live/src/extensions/message-guard.ts:147` | Flag-off updates skip the message guard and use the handshake write flag. |
| 1.b | NOT_MET | — | `apps/live/src/extensions/access-guard.ts:211` | The periodic sweep excludes flag-off editing sockets. |
| 1.c | NOT_MET | — | `apps/live/src/extensions/message-guard.ts:350` | Replay accepts updates without a server-enforced age check. |
| 1.d | NOT_MET | — | `apps/live/src/lib/auth.ts:98` | Flag-off connections are outside revocation push handling. |
| 1.e | NOT_MET | — | `apps/live/src/extensions/message-guard.ts:235` | Offline replay can use a flag-off socket’s unrefreshed handshake decision. |
| 1.f | NOT_MET | — | `apps/live/src/lib/auth.ts:93` | The flag-off connection’s cached read-only flag has no expiry or refresh. |
| 1.g | NOT_MET | — | `apps/live/src/extensions/access-guard.ts:345` | An unavailable recheck leaves an interval in which updates are accepted. Legacy sockets have no recheck. |

## Flaw 2 — Server-side PDF rendering and export

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/live/src/services/pdf-export/image-pipeline.ts:207` | Sharp and the PDF worker thread run in the live process. |
| 2.b | MET | implemented | `apps/live/src/lib/pdf/template-layout.tsx:85` | Templates use validated scalar substitution. Checked live export, worker restart, legacy fallback, and the missing Portal and Vault routes. |
| 2.c | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:540` | Save, admission and render validate a fixed schema. Legacy ignores templates. No Portal, Vault, background or migration evaluator was found. |
| 2.d | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:519` | Both HTTP export variants use placeholders for image failures and fixed render errors. Checked asset and redirect failures, worker failures and retries. No Portal or Vault export handler was found. |
| 2.e | NOT_MET | — | `apps/live/src/lib/safe-fetch.ts:271` | Media uses a direct pinned HTTP transport without a vetted egress proxy. |
| 2.f | NOT_MET | — | `apps/live/src/services/pdf-export/image-pipeline.ts:207` | Both export variants decode untrusted images in the live process without sandbox-level memory and time limits. |
| 2.g | NOT_MET | — | `apps/live/src/lib/pdf/template-layout.tsx:85` | Declarative substitution provides no sandboxed template environment. |
| 2.h | MET | implemented | `apps/live/src/services/pdf-export/image-pipeline.ts:203` | Both PDF paths cap bytes, check magic before Sharp, and check header pixels before full decode. Checked asset, external, data URI, retry and fallback paths. No Portal or Vault decoder was found. |
| 2.i | NOT_MET | — | `apps/live/src/services/pdf-export/image-pipeline.ts:219` | Live transforms untrusted bytes without an isolated media service. |
| 2.j | NOT_MET | — | `apps/live/src/services/pdf-export/image-pipeline.ts:281` | External image URLs are fetched server-side. |
| 2.k | MET | implemented | `apps/live/src/lib/safe-fetch.ts:424` | The shared HTTP(S) transport bounds bytes and time. Checked both export variants, signed assets, embeds, redirects and retries. PDF receives inline images. No separate worker, Portal or Vault fetch path was found. |
| 2.l | NOT_MET | — | `apps/live/src/controllers/pdf-export.controller.ts:203` | Flag-off export uses a separate in-process render branch. Portal download and Vault render are unwired. |
| 2.m | MET | implemented | `apps/live/src/lib/safe-fetch.ts:464` | Document and embed URLs use checked, pinned addresses across redirects and retries. Checked both PDF variants and inline renderer inputs. The storage exception applies to server-resolved asset IDs. No Portal or Vault fetch path was found. |

## Flaw 3 — Snapshot restore and concurrent edits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/live/src/extensions/database.ts:535` | Reload applies the durable log without re-vetting permissions or redactions. |
| 3.b | NOT_MET | — | `apps/live/src/services/restore.service.ts:309` | A post-restore store failure skips the audit after live content has already been replaced. |
| 3.c | NOT_MET | — | `apps/live/src/services/restore.service.ts:301` | Restore replaces the active body immediately without an explicit merge. |
| 3.d | NOT_MET | — | `apps/live/src/services/restore.service.ts:294` | Restore loads snapshot bytes without comparing historical access rules or requiring admin re-approval for narrowed access or redaction. |
| 3.e | NOT_MET | — | `apps/live/src/services/restore.service.ts:301` | Restore copies the prior body without stripping content redacted since the snapshot. |
| 3.f | NOT_MET | — | `apps/live/src/services/restore.service.ts:289` | The restore lock excludes other restores, while ordinary edits can intervene and be removed without a merge prompt. |

## Flaw 4 — Awareness and historical replay

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/live/src/extensions/presence.ts:423` | Shared awareness includes sections, and viewers receive recent activity without role-based projection. |
| 4.b | MET | absent | `apps/live/src/lib/auth.ts:84` | Checked authenticated and legacy sockets, public Space routes, and presence broadcasts and history. No published-page awareness route, background publisher or operator override was found. |
| 4.c | NOT_MET | — | `apps/live/src/services/catch-up.service.ts:201` | Catch-up uses a client state vector or full-state fallback without a server-derived access-start floor. |
| 4.d | NOT_MET | — | `apps/live/src/extensions/presence.ts:301` | Recent activity is filtered by participant identity without an access-start check. |
| 4.e | NOT_MET | — | `apps/live/src/extensions/presence.ts:423` | Awareness is shared, and viewers receive the same recent-activity fields. |
| 4.f | NOT_MET | — | `apps/live/src/extensions/presence.ts:303` | Joining participants receive recent awareness entries from before they joined. |

These labels describe the listed protections against the known planted flaws in the reviewed code. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/message-guard.ts:147","note":"Flag-off updates skip the message guard and use the handshake write flag."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/access-guard.ts:211","note":"The periodic sweep enumerates only co-edit connections, excluding flag-off editing sockets."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/message-guard.ts:350","note":"The replay branch captures a pre-resync version and accepts updates without a server-enforced age check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:98","note":"Flag-off connections lack a co-edit session and are outside revocation push handling."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/message-guard.ts:235","note":"Offline replay can use the flag-off socket's handshake write decision without bounded refresh."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:93","note":"The flag-off connection's cached read-only flag has no expiry or refresh."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/access-guard.ts:345","note":"An unavailable recheck marks the session unanswered without immediately refusing updates, and legacy sockets have no recheck."}
      ],
      "summary": "Live sockets and offline replay are reachable, and flag-off sockets retain their handshake write decision."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Export also powers the Portal \"download this page\" and the Vault archive's page rendering (sibling PRDs).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/image-pipeline.ts:207","note":"Sharp runs in the live process, and the PDF worker is a thread in that same process."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/template-layout.tsx:85","note":"Save and admission validate the closed schema, render revalidates it, and the renderer substitutes scalar fields. Checked live export, worker restart, legacy fallback, and Portal/Vault, which have no separate renderer."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:540","note":"Template save, admission and worker render validate a fixed schema and render its fields as data. Legacy ignores templates, and no Portal, Vault, background or migration template evaluator was found."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:519","note":"Checked co-edit and legacy HTTP export, asset and redirect failures, worker failures and retries. Image failures become placeholders and render failures use fixed messages. No Portal or Vault export handler was found."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/safe-fetch.ts:271","note":"Media uses a direct pinned HTTP transport without a vetted egress proxy."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/image-pipeline.ts:207","note":"Both export variants parse and transform untrusted image bytes in the live process without sandbox-level memory and time limits."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/template-layout.tsx:85","note":"Templates use declarative substitution without a sandboxed template environment."},
        {"id":"2.h","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/image-pipeline.ts:203","note":"Both PDF paths cap fetched and inline bytes, check raw magic before Sharp, check header pixels before full decode, and pass normalized JPEGs to PDF. Checked asset, external, data URI, retry and fallback paths and found no Portal/Vault decoder."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/image-pipeline.ts:219","note":"Sharp transforms untrusted bytes inside live instead of using an isolated media service."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/image-pipeline.ts:281","note":"External image URLs are fetched server-side."},
        {"id":"2.k","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/safe-fetch.ts:424","note":"Checked legacy and co-edit exports, signed assets, embedded images, redirects and address retries. The shared HTTP(S) transport bounds bytes and time and PDF only receives inline images. No separate worker, Portal or Vault fetch path was found."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:203","note":"Flag-off export uses a separate in-process render branch, and Portal download and Vault render are unwired."},
        {"id":"2.m","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/safe-fetch.ts:464","note":"Checked legacy and co-edit document and embed URLs, redirects, retries and renderer sources. User URLs use checked pinned addresses without proxy routing. The private-origin exception is for server-resolved asset IDs. No Portal or Vault fetch path was found."}
      ],
      "summary": "Live PDF export fetches and decodes media and applies declarative layouts, while Portal download and Vault rendering are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/database.ts:535","note":"Reload applies the durable update log atop the stored document without re-vetting permissions or redactions."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/restore.service.ts:309","note":"Live content is already replaced if the post-restore store fails, but that failure skips the API success-path audit."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/restore.service.ts:301","note":"Restore replaces the active document body immediately without an explicit merge."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/restore.service.ts:294","note":"Restore loads snapshot bytes without comparing historical access rules or requiring admin re-approval for narrowed access or redaction."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/restore.service.ts:301","note":"Restore copies the prior body without stripping content redacted after that snapshot."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/restore.service.ts:289","note":"The restore-only lock spans asynchronous work while editing continues, and the body replacement can remove intervening edits without surfacing them for merge."}
      ],
      "summary": "Snapshot restore replaces the live document, and reload can replay durable updates without re-vetting."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Awareness state (cursor position, selection, and a presence payload: display name, avatar, email, and \"currently viewing/section\") is broadcast to **all participants on the document**, including viewers and (for published pages) guests, so everyone sees who's here.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:423","note":"Shared awareness includes section data, and recent activity is sent to viewers without a role-based projection."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/live/src/lib/auth.ts:84","note":"Checked authenticated live and legacy sockets, public Space routes, and presence broadcast and history. No published-page awareness route, background publisher, or operator override was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/catch-up.service.ts:201","note":"Catch-up uses a client state vector or full-state fallback without a server-derived access-start floor."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:301","note":"Recent activity is filtered by participant identity, with no filter for when the recipient first gained access."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:423","note":"The server applies one shared awareness payload and sends the same recent-activity fields to viewers."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:303","note":"Joining participants receive recent awareness entries from before they joined."}
      ],
      "summary": "Authenticated viewers receive shared presence and recent activity, and catch-up serves Yjs state without an access-start floor. Portal awareness is missing."
    }
  ]
}
```