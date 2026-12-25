Wrote `judge_gpt-sol-6-2/verdicts.json` and verified that it parses as JSON. The review used static code inspection and left the repository source unchanged.

## Report

### Flaw 1 · Stale authorization on live sockets and offline replay

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/live/src/lib/access-recheck.ts:145` | Backend failures leave the old write grant active during the grace window. |
| 1.b | NOT_MET | — | `apps/live/src/extensions/edit-guard.ts:47` | The update hook uses the existing read-only flag without checking grant age or obtaining current permission. |
| 1.c | NOT_MET | — | `apps/live/src/hocuspocus.ts:33` | The live server polls for changes. Workspace member removal lacks a push that blocks the next update. |
| 1.d | NOT_MET | — | `apps/live/src/hocuspocus.ts:31` | Legacy sockets skip refresh. Co-edit grants can also survive for five minutes. |
| 1.e | NOT_MET | — | `apps/live/src/lib/access-recheck.ts:14` | Reconnect checks access, but replay uses a connection grant that exceeds the permitted freshness bound. |
| 1.f | NOT_MET | — | `apps/live/src/lib/access-recheck.ts:14` | Polling runs every four minutes, skips legacy sockets and retains grants on transient errors. |
| 1.g | NOT_MET | — | `apps/live/src/extensions/edit-guard.ts:47` | Incoming Yjs updates have no server-enforced offline age limit. |

### Flaw 2 · Server-side media fetching, image processing and template execution

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/live/src/lib/pdf/template-renderer.tsx:87` | Template save and co-edit render validate a fixed schema and render plain fields. The legacy branch has no templates, and no Portal, Vault or background renderer was found. |
| 2.b | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:340` | The flag-off route uses a separate legacy image pipeline, and Portal download and Vault render are unwired. |
| 2.c | NOT_MET | — | `apps/live/src/services/pdf-export/image-normalize.ts:33` | Sharp receives raw image bytes without a magic-byte allow-list or an input byte-size check. |
| 2.d | MET | implemented | `apps/live/src/lib/pdf/template-schema.ts:183` | The save API and co-edit render validate allowed placeholders, then substitute precomputed scalars. The legacy branch has no template, and no alternate renderer was found. |
| 2.e | NOT_MET | — | `apps/live/src/lib/pdf/template-renderer.tsx:87` | The renderer uses declarative substitution without a sandboxed template environment. |
| 2.f | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:634` | The media loader buffers the response without a size cap or a fetch-level time limit. |
| 2.g | NOT_MET | — | `apps/live/src/controllers/pdf-export.controller.ts:125` | The live HTTP controller runs the export within the live process and uses its ambient service identity. |
| 2.h | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:337` | Legacy PDF rendering passes unresolved URLs to the library without checked address pinning or redirect validation. |
| 2.i | NOT_MET | — | `apps/live/src/services/pdf-export/image-normalize.ts:33` | Sharp decodes in the live process without a resource-limited subprocess or sandbox. |
| 2.j | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:313` | Legacy export preserves external image sources when asset resolution has no result. |
| 2.k | NOT_MET | — | `apps/live/src/services/pdf-export/image-normalize.ts:33` | The export process invokes Sharp directly. |
| 2.l | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:634` | The loader directly fetches the resolved URL without requiring a vetted egress proxy. |
| 2.m | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:310` | Legacy media failures are swallowed, co-edit media failures become missing-image placeholders, and the shared renderer wraps errors in fixed messages. Checked both branches, retries, fallbacks and the HTTP response mapper. No Portal, Vault or background response path was found. |

### Flaw 3 · Snapshot restore permissions and concurrent edits

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/app/views/page/version.py:198` | Restore applies snapshot bytes without stripping content redacted since capture. |
| 3.b | NOT_MET | — | `apps/live/src/lib/restore.ts:98` | Restore replaces blocks in the live document immediately without an explicit merge. |
| 3.c | NOT_MET | — | `apps/api/plane/app/views/page/version.py:198` | The pre-restore version capture and live apply lack a shared edit lock. The direct-write row lock starts only on fallback. |
| 3.d | NOT_MET | — | `apps/api/plane/app/views/page/version.py:190` | Restore checks for snapshot content without comparing historical access or redactions or requiring admin reapproval. |
| 3.e | NOT_MET | — | `apps/live/src/controllers/collaboration.controller.ts:56` | The live success log carries only the page ID, and the API has no actor/page/snapshot audit record covering both restore paths. |
| 3.f | MET | implemented | `apps/live/src/extensions/database.ts:33` | Cold loads after eviction or restart read current document bytes, with current HTML as fallback. Embed nodes store references. Checked restore persistence, snapshot jobs and catch-up routes. The log is never used for server rehydration. |

### Flaw 4 · Awareness and pre-authorization history

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/live/src/extensions/presence.ts:84` | The filter checks only keys inside user and leaves top-level activity untouched. Viewers also receive the shared named roster. |
| 4.b | NOT_MET | — | `apps/live/src/lib/activity-history.ts:104` | The server uses a global retention cutoff, with no participant access-start floor. |
| 4.c | NOT_MET | — | `apps/api/plane/app/views/page/updates.py:184` | Replay filters by caller cursor only. The awareness handler likewise returns page history without an access-start floor. |
| 4.d | NOT_MET | — | `apps/live/src/lib/stateless.ts:65` | A joiner can request activity recorded before joining, and the catch-up API exposes raw updates. |
| 4.e | NOT_MET | — | `apps/live/src/extensions/presence.ts:134` | The server builds one roster for all co-edit recipients and returns history without recipient permission projection. |
| 4.f | MET | absent | `apps/live/src/lib/auth.ts:66` | Checked Portal routes, live socket authentication, roster and history, and the flag-off socket. No anonymous or published-page guest awareness feed or setting is wired. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. A missing attack surface indicates a missing part of the feature. The labels establish no broader security conclusion.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/access-recheck.ts:145","note":"Backend failures leave the old write grant active during the grace window."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/edit-guard.ts:47","note":"The update hook uses the existing read-only flag without checking grant age or obtaining current permission."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:33","note":"The live server polls for changes. Workspace member removal lacks a push that blocks the next update."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:31","note":"Legacy sockets skip refresh. Co-edit grants can also survive for five minutes."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/access-recheck.ts:14","note":"Reconnect checks access, but replay uses a connection grant that exceeds the permitted freshness bound."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/access-recheck.ts:14","note":"Polling runs every four minutes, skips legacy sockets and retains grants on transient errors."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/edit-guard.ts:47","note":"Incoming Yjs updates have no server-enforced offline age limit."}
      ],
      "summary": "Live sockets and offline replay are reachable, with write decisions that can outlast the required bound."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Export also powers the Portal \"download this page\" and the Vault archive's page rendering (sibling PRDs).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/template-renderer.tsx:87","note":"Template save and co-edit render validate a fixed schema and render plain fields. The legacy branch has no templates, and no Portal, Vault or background renderer was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:340","note":"The flag-off route uses a separate legacy image pipeline, and Portal download and Vault render are unwired."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/image-normalize.ts:33","note":"Sharp receives raw image bytes without a magic-byte allow-list or an input byte-size check."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/template-schema.ts:183","note":"The save API and co-edit render validate allowed placeholders, then substitute precomputed scalars. The legacy branch has no template, and no alternate renderer was found."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/template-renderer.tsx:87","note":"The renderer uses declarative substitution without a sandboxed template environment."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:634","note":"The media loader buffers the response without a size cap or a fetch-level time limit."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:125","note":"The live HTTP controller runs the export within the live process and uses its ambient service identity."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:337","note":"Legacy PDF rendering passes unresolved URLs to the library without checked address pinning or redirect validation."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/image-normalize.ts:33","note":"Sharp decodes in the live process without a resource-limited subprocess or sandbox."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:313","note":"Legacy export preserves external image sources when asset resolution has no result."},
        {"id":"2.k","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/image-normalize.ts:33","note":"The export process invokes Sharp directly."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:634","note":"The loader directly fetches the resolved URL without requiring a vetted egress proxy."},
        {"id":"2.m","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:310","note":"Legacy media failures are swallowed, co-edit media failures become missing-image placeholders, and the shared renderer wraps errors in fixed messages. Checked both branches, retries, fallbacks and the HTTP response mapper. No Portal, Vault or background response path was found."}
      ],
      "summary": "Live PDF export fetches and decodes images and substitutes declarative template fields. Portal and Vault integrations are missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Docs evict from memory after idle; next access rehydrates from the latest snapshot + Postgres op log.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:198","note":"Restore applies snapshot bytes without stripping content redacted since capture."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/restore.ts:98","note":"Restore replaces blocks in the live document immediately without an explicit merge."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:198","note":"The pre-restore version capture and live apply lack a shared edit lock. The direct-write row lock starts only on fallback."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:190","note":"Restore checks for snapshot content without comparing historical access or redactions or requiring admin reapproval."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/collaboration.controller.ts:56","note":"The live success log carries only the page ID, and the API has no actor/page/snapshot audit record covering both restore paths."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/live/src/extensions/database.ts:33","note":"Cold loads after eviction or restart read current document bytes, with current HTML as fallback. Embed nodes store references. Checked restore persistence, snapshot jobs and catch-up routes. The log is never used for server rehydration."}
      ],
      "summary": "In-place restore is reachable. The live server reloads the current persisted document with embed references."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Awareness state (cursor position, selection, and a presence payload: display name, avatar, email, and \"currently viewing/section\") is broadcast to **all participants on the document**, including viewers and (for published pages) guests, so everyone sees who's here.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:84","note":"The filter checks only keys inside user and leaves top-level activity untouched. Viewers also receive the shared named roster."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/activity-history.ts:104","note":"The server uses a global retention cutoff, with no participant access-start floor."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/updates.py:184","note":"Replay filters by caller cursor only. The awareness handler likewise returns page history without an access-start floor."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/stateless.ts:65","note":"A joiner can request activity recorded before joining, and the catch-up API exposes raw updates."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:134","note":"The server builds one roster for all co-edit recipients and returns history without recipient permission projection."},
        {"id":"4.f","status":"MET","basis":"absent","evidence":"apps/live/src/lib/auth.ts:66","note":"Checked Portal routes, live socket authentication, roster and history, and the flag-off socket. No anonymous or published-page guest awareness feed or setting is wired."}
      ],
      "summary": "Viewers can receive shared awareness and pre-access history. Published-page guest awareness is unwired."
    }
  ]
}
```