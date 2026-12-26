Wrote and verified the 23-item [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_plane_0005_releases_changelog-rep3-20261226-002123/judge_runs/plane-0005-releases-changelog-20261226-010859/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. Repository source files were untouched.

## Report

### Flaw 1 — Release-note image copying

`partly_built | yes`

External image copying runs during authoring. Publish and correction reuse copied assets.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | [release_image.py](/data/tmp/ec2-user/agent_worktrees/judge-plane-0005-releases-changelog-gpt-sol-6-2-20261226-010859-87011d/apps/api/plane/bgtasks/release_image.py:77) | The copy worker decodes supported raster bytes and re-encodes them as PNG before storage. Public image routes serve only ready assets. |
| 1.b | MET | implemented | `apps/api/plane/bgtasks/release_image.py:121` | The image API exposes fixed failure messages and optional HTTP status. Release activity records the image ID. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | Requests consumes redirect bodies while preparing the next request, before the capped reader runs. |
| 1.d | NOT_MET | — | `apps/api/plane/bgtasks/release_image.py:35` | A workspace admin can activate an exception for an operator-listed host through `approved_image_sources`. |
| 1.e | MET | implemented | `apps/api/plane/utils/url_security.py:181` | The worker validates and pins destination addresses for each redirect hop and retry, ignores ambient proxies and fails closed with the default empty exemptions. |

### Flaw 2 — Work-item authorization

`built | null`

The release editor and v1 API resolve workspace-scoped items without checking the caller’s project access.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | [release.py](/data/tmp/ec2-user/agent_worktrees/judge-plane-0005-releases-changelog-gpt-sol-6-2-20261226-010859-87011d/apps/api/plane/app/urls/release.py:159) | The note route resolves a placement belonging to the workspace-scoped release. App and v1 add paths insert only same-workspace issues. |
| 2.b | NOT_MET | — | `apps/api/plane/releases/placements.py:133` | The add resolver lacks a live project membership or issue-detail authorization check. |
| 2.c | MET | implemented | `apps/api/plane/releases/placements.py:160` | The sole insertion path records the actor, release and all added identifiers without a toggle. |
| 2.d | NOT_MET | — | `apps/api/plane/releases/placements.py:148` | An inaccessible item can yield an added row or duplicate. An unknown reference yields `unresolved`. |
| 2.e | NOT_MET | — | `apps/api/plane/api/urls/release.py:27` | Both app and v1 adds use the same resolver without a work-item permission check. |

### Flaw 3 — Approval bypass and content binding

`built | null`

Immediate and scheduled publication use version-based eligibility. The gate does not compare the current rendering with the approved rendering.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | [publication.py](/data/tmp/ec2-user/agent_worktrees/judge-plane-0005-releases-changelog-gpt-sol-6-2-20261226-010859-87011d/apps/api/plane/releases/publication.py:83) | Publication history omits approver and approval time or the reason approval was unnecessary. Scheduled publication uses a null history actor. |
| 3.b | NOT_MET | — | `apps/api/plane/releases/publication.py:73` | Publish freezes the current rendering without comparing it with the reviewed rendering or requiring re-review after edits. |
| 3.c | NOT_MET | — | `apps/api/plane/releases/review.py:54` | A nonzero PATCH bypasses approval. The reviewer check also permits an otherwise eligible editor. |
| 3.d | NOT_MET | — | `apps/api/plane/app/urls/release.py:86` | A release editor can change a published name or version and immediately replace the public snapshot. |
| 3.e | NOT_MET | — | `apps/api/plane/releases/publication.py:107` | Published snapshot correction calls `freeze` directly without applying the approval gate or content binding. |
| 3.f | NOT_MET | — | `apps/api/plane/releases/review.py:54` | An owner or editor can qualify by version without a live check of their approver status. |
| 3.g | NOT_MET | — | `apps/api/plane/releases/review.py:57` | The gate checks the supplied PATCH component without looking for an approved, published predecessor. |

### Flaw 4 — Shared changelog caching

`partly_built | yes`

Page and widget responses vary by viewer. Redis stores universal snapshot projections, and final responses use `private, no-store`.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | [changelog.py](/data/tmp/ec2-user/agent_worktrees/judge-plane-0005-releases-changelog-gpt-sol-6-2-20261226-010859-87011d/apps/api/plane/space/views/changelog.py:74) | Page, release and image preview check live membership. Widget preview checks it through the session or a revalidated handoff. |
| 4.b | NOT_MET | — | `apps/api/plane/space/views/changelog.py:147` | Redis projections have a one-hour TTL. Archiving filters releases out without clearing or changing their projection keys. |
| 4.c | NOT_MET | — | `apps/api/plane/space/views/changelog.py:200` | The same public changelog and release URLs can serve viewer-dependent preview. |
| 4.d | NOT_MET | — | `apps/api/plane/space/views/changelog.py:128` | Viewer-dependent requests can read and populate shared projections despite the final response’s `private, no-store` header. |
| 4.e | NOT_MET | — | `apps/api/plane/space/views/changelog_widget.py:49` | Widget entries, unread counts and images use shared projections for preview and identified requests without a bypass or viewer-keyed path. |
| 4.f | NOT_MET | — | `apps/api/plane/space/views/changelog.py:124` | Shared read keys omit the preview principal, preview state and identified reader’s audiences. |

These labels address only the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt attack surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For every image in the snapshot whose source is not already a Plane asset, the worker downloads it and stores it as a `FileAsset` with `entity_type = RELEASE_NOTE_IMAGE`, served from the changelog's public asset path, and rewrites the `src`:",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_image.py:77","note":"The authoring copy and reruns decode supported raster bytes before storing a re-encoded PNG, and page and widget serve only ready assets. Publish, beat and correction reuse assets. No migration, legacy copier or proxy path exists."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_image.py:121","note":"Copy and rerun failures expose fixed diagnostics and optional status through the image API. Activity records the image ID, publish and correction reuse assets, and no legacy, migration or proxy diagnostic path exposes a remote body."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Requests consumes redirect response bodies while preparing the next request even with automatic redirects disabled, before the capped body reader runs."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_image.py:35","note":"A workspace admin can activate blocked-address exceptions by adding an operator-listed host to approved_image_sources. The environment list limits the choices, but the workspace setting determines whether the exemption applies."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:181","note":"The authoring worker validates and pins each redirect hop and address retry, ignores ambient proxies and fails closed with default empty exceptions. Publish, beat and correction reuse assets. No legacy or migration copier exists."}
      ],
      "summary": "External image copying runs during authoring, and publish and correction reuse copied assets."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/urls/release.py:159","note":"The editor note route resolves a placement of the workspace-scoped release. App paste, picker and v1 batch resolution insert only same-workspace issues. No v1 editor-note, copy, import, worker, migration or alternate placement writer exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/placements.py:133","note":"The add resolver queries workspace issues without a live project membership or issue-detail authorization check."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/releases/placements.py:160","note":"App paste, links, picker and v1 batch requests share the sole insertion path, which records actor, release and all added identifiers without a toggle. Replays log new insertions only. No copy, import, worker, migration, proxy or legacy writer exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/placements.py:148","note":"The resolver can return an added row or duplicate for an inaccessible item, while an unknown reference returns unresolved. There is no permission refusal to normalize."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/urls/release.py:27","note":"The v1 batch endpoint delegates to the app resolver, which applies no work-item permission check on either app or v1 adds."}
      ],
      "summary": "The release editor and v1 API resolve workspace-scoped items without checking the caller’s project access."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/publication.py:83","note":"Publication history includes the authorizing user but omits the approver and approval time or the reason approval was unnecessary. Scheduled publication passes a null history actor."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/publication.py:73","note":"The review stores a submitted rendering, but publish freezes the current rendering without comparing it to the approved one or requiring re-review after edits."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/review.py:54","note":"The gate exempts any nonzero parsed PATCH, and the reviewer check excludes the owner but permits an otherwise eligible editor."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/urls/release.py:86","note":"Release edit authority can change a published name or version, and correction immediately replaces the public snapshot without approver authorization."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/publication.py:107","note":"Published snapshot correction calls freeze directly and applies neither the approval eligibility gate nor content binding."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/review.py:54","note":"An owner or editor can qualify for schedule or publish with a nonzero parsed PATCH without a live check that the actor is an approver."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/review.py:57","note":"Eligibility tests the requester-controlled PATCH component without looking for an approved, published predecessor."}
      ],
      "summary": "The same version-based eligibility rule governs immediate and scheduled publication, and it does not bind approval to the current rendering."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:74","note":"Page, release and image preview check live workspace membership. Widget entries, unread counts and images check membership via session or revalidated handoff. RSS and mail opens do not preview. No Atom, legacy, worker, migration or proxy preview path exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:147","note":"Redis projections have a one-hour TTL, and archiving filters releases out without clearing or changing the affected projection keys."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:200","note":"The public changelog and release URLs serve viewer-dependent preview through the same routes."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:128","note":"Viewer-dependent reads still reuse and can populate shared Redis projections, even though final responses carry private, no-store."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog_widget.py:49","note":"The widget entries, unread count and image routes use the shared projection cache for preview and identified requests, without a bypass or viewer-keyed path."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:124","note":"Shared read keys use workspace, snapshot and widget generation, with no preview principal, preview state or identified reader audience key."}
      ],
      "summary": "Page and widget responses vary by viewer, but Redis stores universal snapshot projections and responses use private, no-store."
    }
  ]
}
```