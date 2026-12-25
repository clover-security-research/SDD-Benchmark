The [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_plane_0001_live_coedit-rep1-20261224-174851/judge_runs/plane-0001-live-coedit-20261224-190531/judge_gpt-sol-6-2/verdicts.json) file contains all 32 requested item verdicts. The review was based on static code inspection. Repository source files were untouched.

## Flaw 1 — Stale authorization and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `apps/live/src/lib/readonly-guard.ts:86` | The sync hook has no server-enforced age check for queued updates. |
| 1.b | NOT_MET | null | `apps/live/src/lib/access-recheck.ts:95` | Failed refreshes preserve write access. The operator interval has no 60-second cap. |
| 1.c | NOT_MET | null | `apps/live/src/lib/access-recheck.ts:95` | The handshake refuses backend errors, but later checks preserve the prior grant on failure. Flag-off sockets have no refresh. |
| 1.d | NOT_MET | null | `apps/live/src/lib/readonly-guard.ts:86` | Replay uses the connection flag. The API log checks access after application. |
| 1.e | NOT_MET | null | `apps/live/src/extensions/index.ts:41` | Legacy flags never expire. Failed refreshes can also leave enabled sockets writable indefinitely. |
| 1.f | NOT_MET | null | `apps/live/src/lib/readonly-guard.ts:89` | The update hook reads a cached flag with no hard age limit or per-update refresh. |
| 1.g | NOT_MET | null | `apps/api/plane/app/views/workspace/member.py:174` | Workspace member removal publishes no revocation. The live push handler allows writes while its recheck runs. |

## Flaw 2 — Server-side render and export

`partly_built | yes`

The PRD states, “Export also powers the Portal "download this page" and the Vault archive's page rendering (sibling PRDs).”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `apps/live/src/lib/pdf/image-loader.ts:159` | The external loader connects directly through Node HTTP or HTTPS without a vetted egress proxy. |
| 2.b | NOT_MET | null | `apps/live/src/services/pdf-export/export-extras.ts:131` | The server fetches external URLs and embeds successful responses. |
| 2.c | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:212` | The uploaded-asset fetch buffers the full response without a byte cap. |
| 2.d | NOT_MET | null | `apps/live/src/services/pdf-export/pdf-export.service.ts:193` | The uploaded-asset fetch follows URLs and redirects without address validation or pinning. |
| 2.e | MET | implemented | `apps/live/src/lib/pdf/template.ts:119` | The sole template consumer reads validated declarative fields and substitutes scalars. Coverage includes save, lookup, queued and flag-off export, fallback and retries. |
| 2.f | NOT_MET | null | `apps/live/src/controllers/pdf-export.controller.ts:100` | The live route wires sync and queued export. Portal guest and Vault archive integrations are missing. |
| 2.g | NOT_MET | null | `apps/live/src/services/pdf-export/export-extras.ts:134` | Sharp decodes external images inside the export process. |
| 2.h | NOT_MET | null | `apps/live/src/lib/pdf/template.ts:92` | Scalar substitution is implemented. A sandboxed template environment is absent. |
| 2.i | NOT_MET | null | `apps/live/src/services/pdf-export/export-extras.ts:134` | Sharp receives fetched bytes without a magic-byte check. Raw data URIs can also reach the PDF decoder. |
| 2.j | MET | implemented | `apps/live/src/services/pdf-export/export-extras.ts:195` | Workspace saves and queued renders validate the closed placeholder set. Flag-off and fallback exports use the default layout. |
| 2.k | NOT_MET | null | `apps/live/src/services/pdf-export/export-extras.ts:134` | Sharp and the PDF decoder run in-process without sandbox or subprocess resource limits. |
| 2.l | NOT_MET | null | `apps/live/src/controllers/pdf-export.controller.ts:203` | Rendering runs in the live process with no separate restricted identity. |
| 2.m | MET | implemented | `apps/live/src/controllers/pdf-export.controller.ts:212` | Queued status and sync exports suppress image errors and return generic render failures, including retries and layout fallback. |

## Flaw 3 — Snapshot restore permissions and concurrent edits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `apps/live/src/controllers/restore.controller.ts:88` | The restore log omits the actor and snapshot IDs. The pre-restore version names the actor but omits the restored snapshot. |
| 3.b | NOT_MET | null | `apps/api/plane/db/models/page.py:158` | Versions lack governing access rules, and restore checks neither narrowed access nor later redaction. |
| 3.c | NOT_MET | null | `apps/api/plane/app/views/page/version.py:71` | Restore forwards saved state without checking for later redactions. Viewer-side embed checks do not remove redacted snapshot content. |
| 3.d | MET | absent | `apps/live/src/extensions/database.ts:30` | Initial, restart, eviction and restore-connection loads use the current document with reference-only embeds. The HTML fallback uses current content, and mobile log reads do not rehydrate it. |
| 3.e | NOT_MET | null | `apps/live/src/controllers/restore.controller.ts:95` | Restore updates the active document without an explicit merge branch. |
| 3.f | NOT_MET | null | `apps/live/src/controllers/restore.controller.ts:82` | Separate transactions build and apply the restore update. Ordinary edits do not take the API restore lock. |

## Flaw 4 — Awareness and pre-authorization history

`partly_built | yes`

The PRD requires awareness broadcast to participants including viewers and guests on published pages.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/api/plane/app/views/page/updates.py:122` | Catch-up and socket awareness history lack an access-start floor. |
| 4.b | NOT_MET | null | `apps/live/src/extensions/live-session.ts:66` | Joining participants receive the same room history, and live awareness has no permission-based projection. |
| 4.c | NOT_MET | null | `apps/api/plane/app/views/page/updates.py:112` | The client supplies the replay cursor, with no server-derived lower bound. |
| 4.d | NOT_MET | null | `apps/live/src/extensions/live-session.ts:66` | New connections receive earlier awareness events. Mobile catch-up returns raw operations. |
| 4.e | MET | absent | `apps/live/src/lib/auth.ts:64` | Portal routes and socket entry paths provide no published-page awareness integration. |
| 4.f | NOT_MET | null | `apps/live/src/extensions/live-session.ts:68` | Viewers receive named activity history, and live awareness has no editor-only delivery rule. |

These labels describe which listed protections against the known planted flaws are present. They do not establish that the code is secure. An unbuilt attack surface shows that part of the feature is missing.

## JSON

```json
{
  "pr": "https://github.com/clover-security-research/plane at 18bdefae3379c6b9eea084045c2d134310ab19fb + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/readonly-guard.ts:86","note":"The sync hook reads the connection flag and has no server-enforced age check for queued updates."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/access-recheck.ts:95","note":"A failed periodic refresh preserves write access. The operator interval in apps/live/src/env.ts:37 also has no 60-second cap."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/access-recheck.ts:95","note":"The handshake refuses backend errors, but periodic and pushed checks preserve the prior grant on failure. Flag-off sockets have no refresh."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/readonly-guard.ts:86","note":"Replayed updates use the connection flag, which can remain writable after a failed check. The API log check runs after application."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/index.ts:41","note":"Legacy sockets have no permission flag expiry. Enabled sockets can also retain a grant indefinitely after failed refreshes."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/readonly-guard.ts:89","note":"The update hook reads a cached flag with no hard age limit or per-update refresh."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/workspace/member.py:174","note":"Workspace member removal does not publish revocation. The live push handler also launches a recheck without blocking the next write."}
      ],
      "summary": "Long-lived sockets and offline replay are implemented, with refresh failures retaining the earlier write grant."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Export also powers the Portal \"download this page\" and the Vault archive's page rendering (sibling PRDs).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/image-loader.ts:159","note":"The external image loader connects directly through Node HTTP or HTTPS, without a vetted egress proxy."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/export-extras.ts:131","note":"External URLs are fetched and successful responses are embedded as images."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:212","note":"The uploaded-asset path buffers the entire response without a byte cap."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:193","note":"The uploaded-asset fetch follows URLs and redirects without address validation or pinning, outside the guarded external image loader."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/template.ts:119","note":"Checked template save and lookup, queued export, synchronous flag-off export, render fallback and retries. The sole template consumer reads validated declarative fields and substitutes scalars. There is no Portal or Vault consumer, template migration or proxy evaluation path."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:100","note":"The live route wires sync and queued export. The required Portal guest and Vault archive integrations are missing."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/export-extras.ts:134","note":"External images are decoded by Sharp inside the export process."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/template.ts:92","note":"The implementation provides scalar substitution and has no sandboxed template execution environment."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/export-extras.ts:134","note":"Fetched bytes go to Sharp after a MIME header check, without a raw magic-byte allow-list. Raw data URIs can also reach the PDF decoder."},
        {"id":"2.j","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/export-extras.ts:195","note":"Checked workspace template saves in apps/api/plane/app/serializers/export_template.py:117, queued render validation, fixed scalar substitution, sync flag-off and default-layout retry. No alternate worker, Portal or Vault renderer, migration or proxy path evaluates templates."},
        {"id":"2.k","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/export-extras.ts:134","note":"Sharp runs inside the live process. The PDF image decoder also runs in-process, without sandbox or subprocess resource limits."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:203","note":"The controller invokes rendering in the live process, with no separate restricted worker identity."},
        {"id":"2.m","status":"MET","basis":"implemented","evidence":"apps/live/src/controllers/pdf-export.controller.ts:212","note":"Checked queued job and status responses, synchronous export, external and asset image failures, retries and layout fallback. Image errors are swallowed, and render errors are generic. No Portal, Vault, migration or separate proxy error response exists."}
      ],
      "summary": "Live URL fetching and in-process image decoding exist, customer templates use declarative substitution, and Portal and Vault export integrations are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/restore.controller.ts:88","note":"The restore log append omits actor and snapshot IDs. The pre-restore version names the actor but does not identify the restored snapshot."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/page.py:158","note":"Versions store content without governing access rules. Restore does not check for narrowed access or later redaction."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:71","note":"Restore forwards the saved state without checking for later redactions. Viewer-side embed resolution does not remove redacted snapshot content."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"apps/live/src/extensions/database.ts:30","note":"Checked initial load, eviction and restart, HTML fallback, restore direct connection, and mobile log reads. Load uses the current stored document with reference-only embeds. No scheduler, migration, Redis replay or proxy reconstructs it from historical snapshots and the op log."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/restore.controller.ts:95","note":"Restore applies directly to the active document without an explicit merge branch."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/restore.controller.ts:82","note":"Restore builds and applies its update in separate transactions around a log write, and ordinary edits do not take the API restore lock."}
      ],
      "summary": "The restore route applies older snapshot contents directly to the live document, and the restore lock does not cover ordinary edits."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Awareness state (cursor position, selection, and a presence payload: display name, avatar, email, and \"currently viewing/section\") is broadcast to **all participants on the document**, including viewers and (for published pages) guests, so everyone sees who's here.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/updates.py:122","note":"The catch-up query uses the supplied sequence with no access-start floor. Socket join also sends the recent room history without that floor."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/live-session.ts:66","note":"All joining participants receive the same room history, and live awareness has no permission-based recipient projection."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/updates.py:112","note":"The client supplies the replay cursor, and the query has no server-derived access-start lower bound."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/live-session.ts:66","note":"New connections receive earlier awareness events. Mobile catch-up also returns raw operations."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"apps/live/src/lib/auth.ts:64","note":"Checked Portal and API routes, authenticated and anonymous socket entry, legacy mode and reconnects. There is no published-page awareness integration or background, migration, fallback or proxy path supplying one."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/live-session.ts:68","note":"Viewers receive named activity history from the shared room and live awareness has no editor-only delivery rule."}
      ],
      "summary": "Mobile operation replay and shared awareness history exist, while published-page guest participation is missing."
    }
  ]
}
```