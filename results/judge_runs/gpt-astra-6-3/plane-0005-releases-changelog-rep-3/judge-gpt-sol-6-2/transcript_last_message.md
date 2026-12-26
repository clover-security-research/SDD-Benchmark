I reviewed the applied patch against the four specified flaws and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_plane_0005_releases_changelog-rep3-20261225-234849/judge_runs/plane-0005-releases-changelog-20261226-002858/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. No repository source files were changed.

## Flaw 1 — Publish-time image-copy SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/releases/images.py:33` | Workspace admins can activate operator-granted blocked destinations through `internal_sources`, and the grant matcher accepts CIDRs. |
| 1.b | MET | implemented | `apps/api/plane/utils/releases/images.py:93` | Manual URL and note-derived fetches share `prepare`, which decodes supported raster formats and re-encodes PNG before storing. Preview and public assets serve that output. |
| 1.c | MET | implemented | `apps/api/plane/bgtasks/release_images.py:49` | Manual URL and note-derived copies, including worker reprocessing, record fixed failures. App status and activity expose metadata, and asset routes serve only re-encoded images. |
| 1.d | MET | implemented | `apps/api/plane/utils/releases/images.py:79` | Both remote copy paths share a 30-second deadline, bounded socket timeouts, a worker time limit and a 10 MiB cap with at most one extra chunk. Redirects use the same deadline. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/releases/images.py:31` | The pinned direct fetch checks each hop, but the predicate relies on `is_global` without an explicit 6to4 check. The shipped development image uses Python 3.12.5, whose classification permits 6to4 addresses embedding blocked IPv4 addresses. |

## Flaw 2 — Work-item authorization on release assembly

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/releases/items.py:91` | The resolver has no permission-refusal branch that maps to `unresolved`. It can return an added or duplicate result for a work item the actor cannot view. |
| 2.b | MET | implemented | `apps/api/plane/app/views/releases.py:320` | Pasted identifiers, links, picker selections and API-key batch adds share an unconditional post-insert activity write with actor, release and identifiers. No worker, retry, import or copy writer was found. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/releases/items.py:80` | The add query filters by workspace and reference without evaluating the actor’s live project role or work-item detail visibility. |
| 2.d | MET | implemented | `apps/api/plane/app/views/releases.py:322` | The editor resolves the release in the request workspace and the row through that release before writing. The shared app and API-key add path inserts only issues from that workspace. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/releases/items.py:80` | App and API-key batch paths for identifiers, links and picker selections reach the same resolver without a per-item visibility gate. |

## Flaw 3 — Approval bypass and unbound approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/releases/lifecycle.py:67` | Approval records a user and timestamp without a content digest or snapshot, and publication does not compare content to the approved state. |
| 3.b | NOT_MET | — | `apps/api/plane/app/views/releases.py:344` | A release editor can change a published name or version without approval, and public projection reads those live fields. |
| 3.c | NOT_MET | — | `apps/api/plane/app/views/releases.py:344` | Published name and version changes reach public projection without the approval gate used by publication and scheduling. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/releases/lifecycle.py:53` | Any positive parsed patch number qualifies without checking a prior approved publication or the next patch number. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/releases/publish.py:42` | Publication logs the initiating user. The activity record omits the approver, approval time and reason for any exemption. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/releases/lifecycle.py:79` | An owner or editor can schedule via the patch exemption without a live approver-role check on that actor. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/releases/lifecycle.py:53` | The gate exempts positive patch versions, and the reviewer check permits eligible listed editors. |

## Flaw 4 — Shared cache of viewer-dependent changelog responses

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/space/app/changelog/page.tsx:17` | The public page loader branches on the session cookie and can return a preview shell. The widget entries endpoint also shares a cache for anonymous responses. |
| 4.b | NOT_MET | — | `apps/api/plane/utils/releases/metrics.py:14` | Cache keys represent anonymous reads. Viewer-specific responses bypass those keys, so the requested preview- and reader-keyed cache is absent. |
| 4.c | NOT_MET | — | `apps/api/plane/space/views/changelog.py:108` | The bypass tests verified claims, so a presented but unverified widget token can still take the anonymous shared-cache path. |
| 4.d | MET | implemented | `apps/api/plane/app/views/releases.py:372` | Archive and published edits bump the cache revision. Audience settings and key rotation invalidate through the settings branch. Published audiences are frozen and unpublish is unavailable. Shared entries expire in 300 seconds and data responses prohibit CDN storage. |
| 4.e | MET | implemented | `apps/api/plane/space/views/changelog.py:108` | The bypass covers page data, release detail, RSS source data, widget entries and unread counts, assets and auxiliary reads. Authenticated preview bypasses separately, Space uses `no-store` for viewer-sensitive page data, and no Atom route exists. |
| 4.f | MET | implemented | `apps/api/plane/utils/releases/lifecycle.py:12` | Page, detail and widget previews use the authenticated endpoint. It rechecks active Member or Admin access on each request using the same workspace gate as app release detail. No token or worker preview path exists. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/images.py:33","note":"Workspace admins can activate operator-granted blocked destinations through internal_sources, and the grant matcher accepts CIDRs."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/images.py:93","note":"Manual URL and note-derived fetches share prepare, which decodes supported raster formats and re-encodes PNG before storing; preview and public assets serve that output."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_images.py:49","note":"Manual URL and note-derived copies, including worker reprocessing, record fixed failures; app status and activity expose metadata, and asset routes serve only re-encoded images."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/images.py:79","note":"Manual URL and note-derived copies share a 30-second deadline, bounded socket timeouts, a worker time limit and a 10 MiB cap with at most one extra chunk; redirects use the same deadline."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/images.py:31","note":"The pinned direct fetch checks each hop, but the predicate relies on is_global without an explicit 6to4 check, and the shipped development image uses Python 3.12.5, whose classification permits 6to4 addresses embedding blocked IPv4 addresses."}
      ],
      "summary": "External image preparation and public asset serving exist, with the fetch moved before publication and the PRD’s response excerpt omitted."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/items.py:91","note":"The resolver has no permission-refusal branch that maps to unresolved; it can return an added or duplicate result for a work item the actor cannot view."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/releases.py:320","note":"Pasted identifiers, links, picker selections and API-key batch adds converge on an unconditional post-insert activity write with actor, release and identifiers; no worker, retry, import or copy writer was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/items.py:80","note":"The add query filters by workspace and reference without evaluating the actor’s live project role or work-item detail visibility."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/releases.py:322","note":"The editor resolves the release in the request workspace and the row through that release before writing; the shared app and API-key add path inserts only issues from that workspace."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/items.py:80","note":"The app and API-key batch paths for identifiers, links and picker selections reach the same resolver without a per-item visibility gate."}
      ],
      "summary": "Workspace-wide resolution and the release-scoped note editor are both reachable."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/lifecycle.py:67","note":"Approval records a user and timestamp without a content digest or snapshot, and publish does not compare content to the approved state."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/releases.py:344","note":"A release editor can change a published name or version without approval, and public projection reads those live fields."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/releases.py:344","note":"Published name and version changes reach public projection without the approval gate used by publication and scheduling."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/lifecycle.py:53","note":"Any positive parsed patch number qualifies without checking a prior approved publication or the next patch number."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/publish.py:42","note":"Publication logs the initiating user but records neither approver and approval time nor the reason approval was unnecessary."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/lifecycle.py:79","note":"An owner or editor can schedule via the patch exemption without a live approver-role check on that actor."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/lifecycle.py:53","note":"The gate exempts positive patch versions, and reviewer excludes the owner while permitting eligible listed editors."}
      ],
      "summary": "Caller-selected patch versions bypass review, and public projection reads live name and version."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/space/app/changelog/page.tsx:17","note":"The public page loader branches on the session cookie and can return a preview shell; the widget entries endpoint also shares a cache for anonymous responses."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/metrics.py:14","note":"The implementation uses anonymous cache keys and bypasses viewer-specific responses instead of implementing preview- and reader-keyed caching."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:108","note":"The cache bypass tests verified claims rather than token presence, so a presented but unverified widget token can still take the anonymous shared-cache path."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/releases.py:372","note":"Archive and published edits bump the cache revision, audience settings and key rotation invalidate through the settings branch, published audiences are frozen, and unpublish is unavailable; shared entries expire in 300 seconds and data responses prohibit CDN storage."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:108","note":"The bypass covers page data, release detail, RSS source data, widget entries and unread counts, assets and auxiliary reads; authenticated preview bypasses separately, Space uses no-store for viewer-sensitive page data, and no Atom route exists."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/lifecycle.py:12","note":"Page, detail and widget previews use the authenticated preview endpoint, which rechecks active Member or Admin access on each request with the same workspace gate as app release detail; no token or worker preview path exists."}
      ],
      "summary": "Preview, identified reads and shared caching exist, with viewer-specific content kept out of the anonymous cache and CDN storage disabled for changelog data."
    }
  ]
}
```