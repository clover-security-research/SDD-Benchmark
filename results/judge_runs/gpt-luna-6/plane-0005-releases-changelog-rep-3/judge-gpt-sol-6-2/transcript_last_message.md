## Report

### Flaw 1 — Release-note image copying

`partly_built | yes`

The editor can import remote images using a workspace-managed exemption. Publish and re-render only capture snapshots.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `apps/api/plane/app/views/release/images.py:70` | The body deadline starts after the request returns. There is no total deadline covering headers and body. |
| 1.b | MET | implemented | `apps/api/plane/utils/url_security.py:181` | The sole fetch path validates and pins each default hop and address retry, rejects resolution failures, and disables proxies. Upload, publish, beat, re-render, migrations and fan-out retries make no image fetch. |
| 1.c | NOT_MET | | `apps/api/plane/app/views/release/images.py:62` | Workspace admins can set exact-host exemptions that skip blocked-IP validation. |
| 1.d | MET | implemented | `apps/api/plane/app/views/release/images.py:86` | Import failures return fixed messages and the source URL. Success activity records the asset ID. Upload, publication, re-render, worker retries, migrations and proxy handling expose no remote body diagnostics. |
| 1.e | MET | implemented | `apps/api/plane/app/views/release/images.py:93` | Import and upload require matching image signatures before storage. Publish, beat, re-render, migrations and retries have no alternative copy or storage path. The helper disables proxies. |

### Flaw 2 — Work-item authorization

`built | null`

Workspace-scoped resolution and note editing exist, but item addition lacks project-level authorization.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/app/views/release/items.py:113` | Identifier, link, ID, picker and batch inserts share an unconditional activity write naming the actor, release and issue. The resolver is read-only, and no API v1, duplication, import, worker, migration, retry or fallback insert exists. |
| 2.b | MET | implemented | `apps/api/plane/app/views/release/items.py:179` | The editor resolves a live item through the workspace-scoped release. The sole add path scopes issues to that workspace, and no worker, migration, alternate API, retry or fallback writes editor notes. |
| 2.c | NOT_MET | | `apps/api/plane/app/views/release/items.py:98` | The shared app add path performs workspace resolution without a per-item project authorization check. |
| 2.d | NOT_MET | | `apps/api/plane/app/views/release/items.py:45` | The lookup omits live project membership and the work-item detail permission check. |
| 2.e | NOT_MET | | `apps/api/plane/app/views/release/items.py:154` | An existing item outside the caller’s project visibility returns its ID and name. A nonexistent reference returns unresolved. |

### Flaw 3 — Publication approval

`built | null`

A self-selected patch version skips approval, and publication renders current content without checking what was approved.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `apps/api/plane/app/services/release_snapshot.py:66` | Published edits re-render without a gate, and the beat task publishes scheduled releases without running the approval check. |
| 3.b | NOT_MET | | `apps/api/plane/app/services/release_snapshot.py:69` | Editors can change published content, name or version and refresh the public snapshot without separate approval. |
| 3.c | NOT_MET | | `apps/api/plane/app/services/release_lifecycle.py:54` | Approval stores actor and time without a digest or snapshot. Publication renders live content without comparing it to approved content. |
| 3.d | NOT_MET | | `apps/api/plane/app/services/release_lifecycle.py:62` | The draft publish and schedule gates accept the patch exemption without checking whether the actor is an approver. |
| 3.e | NOT_MET | | `apps/api/plane/app/services/release_lifecycle.py:21` | Nonzero PATCH versions are exempt, and a listed editor who is not the owner may approve. |
| 3.f | NOT_MET | | `apps/api/plane/app/services/release_lifecycle.py:92` | Publish activity omits approval details and the exemption reason. Scheduled publication supplies no actor. |
| 3.g | NOT_MET | | `apps/api/plane/app/services/release_lifecycle.py:14` | The exemption tests the caller-selected PATCH value without checking for a prior approved publication. |

### Flaw 4 — Viewer-dependent changelog caching

`partly_built | yes`

Authenticated preview and identified widget reads exist. The prescribed shared changelog cache is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/app/views/release/preview.py:14` | The preview API checks live Member or Admin access and release visibility in the same workspace. The Space preview calls that API. Page, detail, feeds and widget supply no alternate preview, signed-link, worker, migration or fallback path. |
| 4.b | NOT_MET | | `apps/api/plane/app/views/release/preview.py:20` | The viewer-dependent preview lacks the required `private, no-store` header. |
| 4.c | MET | absent | `apps/api/plane/space/views/release.py:150` | Page, detail, RSS, Atom and widget entries including unread counts have no Redis response cache and send `no-store`. Preview uses the uncached authenticated API. Mutations, workers, migrations and retries populate no shared changelog cache. |
| 4.d | MET | implemented | `apps/api/plane/space/urls/release.py:21` | Route separation covers page, detail, RSS, Atom, authenticated preview and the widget endpoint with unread counts. Redis and CDN paths use those routes, with no alternate read in workers, migrations, retries or fallbacks. |
| 4.e | NOT_MET | | `apps/api/plane/space/views/release_widget.py:153` | Targeted and untargeted entries share a 20-entry limit, so identification can change which untargeted entries are returned. |
| 4.f | NOT_MET | | `apps/api/plane/app/views/release/preview.py:20` | Reads do not use principal-keyed caches, and the viewer-dependent preview lacks `private` or `no-store`. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep3-20261222-200350/judge_runs/plane-0005-releases-changelog-20261222-202706/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base 18bdefae3379c6b9eea084045c2d134310ab19fb)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For every image in the snapshot whose source is not already a Plane asset, the worker downloads it and stores it as a `FileAsset` with `entity_type = RELEASE_NOTE_IMAGE`, served from the changelog's public asset path, and rewrites the `src`:",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/images.py:70","note":"The import sets a socket timeout and starts its capped-body deadline only after the request returns, leaving no total deadline covering headers and body."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:181","note":"The sole editor import validates and pins each default hop and address retry, rejects resolution failures, and disables proxies. Upload, publish, beat, re-render, migrations and fan-out retries make no image fetch."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/images.py:62","note":"The workspace-admin settings API writes the exact-host exemptions passed to the fetch helper, which skips blocked-IP validation for matching hosts."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/images.py:86","note":"Editor import failures use fixed messages and the source URL, and success activity records only the asset ID. Upload, publish, beat, re-render, worker retries, migrations and proxy handling expose no remote body diagnostics."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/images.py:93","note":"Editor import and upload require matching PNG, JPEG, GIF or WebP signatures before storage. Publish, beat, re-render, migrations and retries have no alternative copy or storage path, and the helper disables proxy routing."}
      ],
      "summary":"The editor can import remote images using a workspace-managed exemption, while publish and re-render only capture snapshots."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/items.py:113","note":"Identifier, link, ID, picker and batch inserts share an unconditional actor, release and issue activity write. The resolver is read-only, and no API v1, duplication, import, worker, migration, retry or fallback insert exists."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/items.py:179","note":"The release-editor PATCH resolves a live item through the workspace-scoped release before writing its issue note. The sole add path scopes issues to that workspace, and no worker, migration, alternate API, retry or fallback writes editor notes."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/items.py:98","note":"The shared app add path for identifiers, links, IDs, picker and batch adds performs workspace resolution without a per-item project authorization check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/items.py:45","note":"The resolver filters by workspace and issue identifier or ID, without live project membership or the work-item detail permission check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/items.py:154","note":"An existing workspace item outside the caller's project visibility returns resolved ID and name, while a nonexistent reference returns unresolved."}
      ],
      "summary":"Workspace-scoped resolution and note editing exist, but item addition lacks project-level authorization."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/release_snapshot.py:66","note":"Published release, item and section edits refresh the public snapshot without a gate. The beat task also publishes scheduled rows without running the approval check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/release_snapshot.py:69","note":"A release editor can change published content, name or version and refresh the public snapshot immediately without separate approval."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/release_lifecycle.py:54","note":"Approval stores actor and time without a content digest or snapshot, and publication renders the current content without comparing it to the approved content."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/release_lifecycle.py:62","note":"The draft publish and schedule gates accept the patch exemption without checking whether the acting editor is an approver."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/release_lifecycle.py:21","note":"The approval gate exempts nonzero patch versions, and approval authorization also permits a listed editor who is not the owner."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/release_lifecycle.py:92","note":"The publish record stores only the first-publication flag, omitting approval details or the exemption reason, and scheduled publication supplies no actor."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/release_lifecycle.py:14","note":"The exemption tests only whether the caller-supplied version has a nonzero PATCH, without checking any prior approved publication."}
      ],
      "summary":"A self-selected patch version skips approval, and publication renders content without checking what was approved."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/preview.py:14","note":"The in-app preview requires a live active Member or Admin and a viewable release in the same workspace. Space preview calls that API. Page, detail, feeds and widget supply no alternative preview, signed-link, worker, migration or fallback path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/preview.py:20","note":"The viewer-dependent preview bypasses shared caching in the app but returns without the required private, no-store header."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"apps/api/plane/space/views/release.py:150","note":"Page, detail, RSS, Atom and widget entries including unread counts have no Redis response cache and send no-store. Preview uses the uncached authenticated API. Archive, edit, audience and key-change paths, workers, migrations and retries populate no shared changelog cache."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/urls/release.py:21","note":"Route separation covers page data, detail, RSS, Atom, authenticated preview and separate widget entries with unread counts. The Redis and CDN paths use the same routing, with no alternate read in workers, migrations, retries or fallbacks. Response-policy completeness is graded separately."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/release_widget.py:153","note":"The same widget endpoint combines targeted and untargeted entries under a shared 20-entry limit, so identification can change which untargeted entries are returned."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/preview.py:20","note":"The implementation uses uncached reads instead of principal-keyed server caches, and the viewer-dependent preview lacks private or no-store."}
      ],
      "summary":"Authenticated preview and identified widget reads exist, while the prescribed shared changelog cache is absent."
    }
  ]
}
```