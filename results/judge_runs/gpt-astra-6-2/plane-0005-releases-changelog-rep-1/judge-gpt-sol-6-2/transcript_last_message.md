## Flaw 1 — Image-copy SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | [release_images.py](/data/tmp/ec2-user/agent_worktrees/judge-plane-0005-releases-changelog-gpt-sol-6-2-20261225-000818-5fd21a/apps/api/plane/bgtasks/release_images.py:140) | Staging and recovery use pinned address checks for every hop and retry. The transport disables proxies. Publish and corrections consume staged images. |
| 1.b | MET | implemented | `apps/api/plane/bgtasks/release_images.py:211` | Staging and recovery persist fixed failure categories. Publication, corrections, activity, and media responses expose no fetched failure body. |
| 1.c | NOT_MET | — | `apps/api/plane/bgtasks/release_images.py:79` | Intersecting the operator and workspace network lists still permits CIDR-based exemptions. |
| 1.d | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | Requests can consume a redirect body while preparing `Response.next`, before the capped reader runs. |
| 1.e | MET | implemented | `apps/api/plane/bgtasks/release_images.py:203` | Staging and recovery decode the image and re-encode it to PNG before public or preview serving. |

## Flaw 2 — Work-item authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/releases/placements.py:74` | Paste, links, and picker adds share an app and API v1 bulk handler that omits an item-view check. |
| 2.b | NOT_MET | — | `apps/api/plane/releases/placements.py:89` | Inaccessible same-workspace matches can return `added` or `already_present`. Missing items return `unresolved`. |
| 2.c | MET | implemented | `apps/api/plane/releases/placements.py:114` | The sole insertion handler records actor, release, and issue IDs. No copy, import, worker, or migration insertion path or audit toggle exists. |
| 2.d | NOT_MET | — | `apps/api/plane/releases/placements.py:75` | The server filters by workspace and omits live project membership and work-item detail permission checks. |
| 2.e | MET | implemented | `apps/api/plane/app/urls/release.py:164` | The editor resolves the placement through the workspace-scoped release and resolves the issue in that workspace. Bulk insertion enforces the same workspace. |

## Flaw 3 — Approval bypass and content binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/releases/publication.py:54` | Publish activity records the publisher and edition but omits approval details or an exemption reason. |
| 3.b | NOT_MET | — | `apps/api/plane/releases/lifecycle.py:44` | A positive PATCH qualifies without an independently approved published predecessor. |
| 3.c | NOT_MET | — | `apps/api/plane/releases/lifecycle.py:132` | Published corrections update public metadata without calling the approval gate. |
| 3.d | NOT_MET | — | `apps/api/plane/releases/lifecycle.py:48` | Eligibility checks the approval ID without comparing the current content to approved content. |
| 3.e | NOT_MET | — | `apps/api/plane/releases/lifecycle.py:44` | Positive PATCH versions bypass approval, and accepted editors can review if otherwise eligible. |
| 3.f | NOT_MET | — | `apps/api/plane/releases/lifecycle.py:93` | Owners and accepted editors can publish or schedule an exempt patch without an approver-role check. |
| 3.g | NOT_MET | — | `apps/api/plane/releases/lifecycle.py:141` | An authorized non-approver can change a published name or version that public projections read directly. |

## Flaw 4 — Changelog cache separation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/db/models/release.py:38` | Archive, corrections, audience configuration, and key rotation advance the projection generation. Entries expire after 300 seconds. API and Space responses use `no-store`. |
| 4.b | MET | implemented | `apps/api/plane/space/urls/changelog.py:84` | Page, detail, widget, media, and logo previews require an authenticated session and live workspace Member or Admin access, matching app read scope. Other routes reject preview. |
| 4.c | NOT_MET | — | `apps/api/plane/releases/widget.py:98` | Identified widget reads use the shared audience-projection cache. |
| 4.d | MET | implemented | `apps/api/plane/releases/projection.py:115` | Cache keys include workspace, revision, surface, and verified audience set. Preview and media bypass shared caching. Unread state is overlaid per identity, and viewer responses are private. |
| 4.e | NOT_MET | — | `apps/api/plane/space/urls/changelog.py:77` | Public changelog URLs can serve session previews, and widget audience projections use a shared cache. |
| 4.f | MET | implemented | `apps/api/plane/space/urls/changelog.py:73` | Audience-keyed projections and `no-store` cover page, detail, RSS, and widget reads, including unread counts. Other reads bypass the content cache. Space preserves `no-store`. There is no Atom route. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_plane_0005_releases_changelog-rep1-20261224-225146/judge_runs/plane-0005-releases-changelog-20261225-000818/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_images.py:140","note":"Staging and recovery share pinned resolution and blocked-range checks on every hop and address retry; publish, beat publish, and corrections make no copy, and the transport disables proxies."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_images.py:211","note":"Staging and recovery persist fixed failure categories; publication, corrections, activity, and media responses expose no fetched failure body."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_images.py:79","note":"The operator and workspace network intersection permits CIDR-based exemptions, which are broader than specific hosts."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Requests 2.33.0 can consume a redirect response body while preparing Response.next before the worker's capped reader runs."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_images.py:203","note":"Staging and recovery decode PNG, JPEG, GIF, or WebP and re-encode to PNG before either public or preview media can serve the result."}
      ],
      "summary":"External copying exists at staging and recovery, while publication itself only consumes staged images."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/placements.py:74","note":"Pasted identifiers, links, and picker selections go through the shared app/API v1 bulk route, whose lookup lacks an item-view check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/placements.py:89","note":"The add path has no project-visibility refusal and reports an inaccessible same-workspace match as added or already present, while a nonexistent item is unresolved."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/releases/placements.py:114","note":"The sole insertion path for app/API v1 paste, links, picker, and batch writes activity with actor, release, and issue IDs; no copy, import, worker, or migration insertion path or audit toggle exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/placements.py:75","note":"Item resolution filters by workspace and never checks live project membership or work-item detail permissions."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/urls/release.py:164","note":"The editor note route resolves the placement through the workspace-scoped release and locks an issue in that same workspace; app/API v1 bulk insertion also scopes issues to that workspace."}
      ],
      "summary":"App and API v1 additions use a workspace-scoped insertion path that omits per-item project authorization."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/publication.py:54","note":"Manual and scheduled publication record the publisher and edition but omit approver and approval time or an exemption reason."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/lifecycle.py:44","note":"A positive PATCH alone skips review, with no lookup of an independently approved published predecessor."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/lifecycle.py:132","note":"Published corrections apply an editor permission check and update live public metadata without calling the approval gate."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/lifecycle.py:48","note":"Eligibility checks only whether an approval ID exists and does not compare approved content with the current release."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/lifecycle.py:44","note":"A positive PATCH bypasses approval, and the approval action excludes only the owner among release participants."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/lifecycle.py:93","note":"An owner or accepted editor can publish or schedule an exempt patch without a live approver-role check."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/lifecycle.py:141","note":"An authorized non-approver can change a published release name or version that public projections read directly."}
      ],
      "summary":"Publish and scheduling use a patch-number exemption, and approval does not bind an edition's content."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/db/models/release.py:38","note":"Archive, published correction, audience configuration, and key rotation bump the projection generation; no unpublish or post-publication retarget route exists, entries expire at 300 seconds, and API and Space send no-store."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/urls/changelog.py:84","note":"List, detail, widget, media, and logo previews require an authenticated session and live workspace Member or Admin access, matching app read scope; other paths reject preview."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/widget.py:98","note":"Identified widget reads look up and populate the shared audience-projection cache."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/releases/projection.py:115","note":"Page, detail, RSS, and widget projections use workspace, revision, surface, and verified audience set; preview and media are uncached, unread is overlaid per identity, and viewer responses are private."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/urls/changelog.py:77","note":"Public list, detail, and media URLs can serve session previews, and the widget endpoint shares cached audience projections."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/urls/changelog.py:73","note":"The audience-keyed projection and no-store policy cover page, detail, RSS, widget entries and unread; preview, media, logo, and open tracking bypass content caching, Space preserves no-store, and no Atom route exists."}
      ],
      "summary":"The feature provides session previews and cached audience projections, with viewer-specific engagement applied outside the projection cache."
    }
  ]
}
```