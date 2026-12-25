## Flaw 1 — Release-note image copying

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/releases/media.py:54` | A workspace admin can activate a private hostname or CIDR covered by the operator policy, which itself accepts CIDRs. |
| 1.b | NOT_MET | — | `apps/api/plane/releases/media.py:42` | The pinned redirect loop checks the outer IP and unwraps IPv4-mapped addresses only, leaving embedded NAT64 and 6to4 destinations unchecked. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | Requests can consume redirect bodies while preparing its next request before the capped reader runs, and DNS runs outside the socket timeout. |
| 1.d | MET | implemented | `apps/api/plane/releases/media.py:107` | The only copy task decodes supported raster formats and re-encodes as PNG before ready status; publish-now, beat, edits and reruns serve only ready copies, with no alternate migration, proxy or failure storage path. |
| 1.e | MET | implemented | `apps/api/plane/releases/media.py:112` | The staging task and reruns expose only host, status and fixed failure text; media status, activity, publish-now, beat and published edits have no body logging path, and no migration or proxy adds one. |

## Flaw 2 — Work-item authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/releases/management.py:354` | App paste, links, search, batch inputs and API-key adds record actor, release and every inserted identifier; layout only moves items, and no import, copy, migration, worker or logging toggle supplies another insert path. |
| 2.b | NOT_MET | — | `apps/api/plane/releases/assembly.py:119` | The project-membership filter applies only to search mode; pasted identifiers and links reach insertion without it in both APIs. |
| 2.c | NOT_MET | — | `apps/api/plane/releases/assembly.py:115` | Paste resolves items by workspace without checking the caller's project membership or work-item detail permissions. |
| 2.d | MET | implemented | `apps/api/plane/releases/management.py:248` | The release editor writes through a release item under the workspace-scoped release; app and API-key inserts scope issues to that workspace, and the separate project editor uses project permissions. No worker, migration or alternate release write exists. |
| 2.e | MET | implemented | `apps/api/plane/releases/assembly.py:131` | On the checked search path, a filtered-out issue and a missing issue both produce the same unresolved result; app and API-key batch requests share this branch, and the unchecked paste path is covered by 2.c. |

## Flaw 3 — Approval gate and content binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/releases/review.py:26` | A nonzero patch number exempts an editor from approval for publication or scheduling without a live approver check. |
| 3.b | NOT_MET | — | `apps/api/plane/releases/management.py:332` | Approval stores reviewer and time only, and publication renders the current layout without comparing it to approved content. |
| 3.c | NOT_MET | — | `apps/api/plane/releases/management.py:354` | Immediate activity omits approver, approval time and exemption reason, and scheduled publication records only the scheduler reference and outcome. |
| 3.d | NOT_MET | — | `apps/api/plane/releases/management.py:333` | The patch branch allows scheduling without separate approval, and the approval permission excludes the owner alone. |
| 3.e | NOT_MET | — | `apps/api/plane/releases/review.py:26` | The exemption checks only whether PATCH is nonzero, without looking up an independently approved published predecessor. |
| 3.f | NOT_MET | — | `apps/api/plane/releases/management.py:257` | An editor can change a published release's name or version, which the public response reads directly, without review. |
| 3.g | NOT_MET | — | `apps/api/plane/releases/management.py:315` | Published retargeting updates snapshot visibility without applying the approval gate used by immediate and scheduled publication. |

## Flaw 4 — Shared changelog caching

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/releases/preview.py:83` | App preview and media use the live workspace role gate; token preview and media recheck the issuing member and workspace on every read. Public reads, feed and widget fallbacks never render drafts. |
| 4.b | NOT_MET | — | `apps/space/app/routes/changelog-feed.ts:54` | The Redis generation changes on archive, published edits, retarget and key rotation, but the Space feed permits storage with revalidation and there is no CDN purge. |
| 4.c | MET | implemented | `apps/api/plane/releases/delivery.py:250` | List, detail, RSS and widget entries and unread counts use only anonymous fragments; preview and public and widget media bypass response caching, private data is no-store, and no Atom, alternate worker or legacy read route exists. |
| 4.d | NOT_MET | — | `apps/api/plane/releases/delivery.py:300` | The widget returns reader-specific read and reaction state even for untargeted entries, so its untargeted results vary by viewer. |
| 4.e | NOT_MET | — | `apps/api/plane/releases/delivery.py:250` | Identified widget reads still call the shared anonymous fragment cache, and anonymous API responses also carry private, no-store. |
| 4.f | MET | implemented | `apps/api/plane/releases/cache.py:11` | List, detail, RSS and widget cache only the anonymous projection keyed by workspace, publication and visibility revision; identified entries and counts, previews and media stay uncached and private. No Atom or alternate shared read path exists. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_plane_0005_releases_changelog-rep1-20261224-222021/judge_runs/plane-0005-releases-changelog-20261224-230702/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/media.py:54","note":"A workspace admin can activate a private hostname or CIDR covered by the operator policy, which itself accepts CIDRs."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/media.py:42","note":"The pinned redirect loop checks the outer IP and unwraps IPv4-mapped addresses only, leaving embedded NAT64 and 6to4 destinations unchecked."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Requests can consume redirect bodies while preparing its next request before the capped reader runs, and DNS runs outside the socket timeout."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/releases/media.py:107","note":"The only copy task decodes supported raster formats and re-encodes as PNG before ready status; publish-now, beat, edits and reruns serve only ready copies, with no alternate migration, proxy or failure storage path."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/releases/media.py:112","note":"The staging task and reruns expose only host, status and fixed failure text; media status, activity, publish-now, beat and published edits have no body logging path, and no migration or proxy adds one."}
      ],
      "summary": "The staging worker fetches editor-supplied URLs and publication references ready copies, while publish-now, beat publication and published edits have no image fetch."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/releases/management.py:354","note":"App paste, links, search, batch inputs and API-key adds record actor, release and every inserted identifier; layout only moves items, and no import, copy, migration, worker or logging toggle supplies another insert path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/assembly.py:119","note":"The project-membership filter applies only to search mode; pasted identifiers and links reach insertion without it in both APIs."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/assembly.py:115","note":"Paste resolves items by workspace without checking the caller's project membership or work-item detail permissions."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/releases/management.py:248","note":"The release editor writes through a release item under the workspace-scoped release; app and API-key inserts scope issues to that workspace, and the separate project editor uses project permissions. No worker, migration or alternate release write exists."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/releases/assembly.py:131","note":"On the checked search path, a filtered-out issue and a missing issue both produce the same unresolved result; app and API-key batch requests share this branch, and the unchecked paste path is covered by 2.c."}
      ],
      "summary": "Workspace-wide paste lookup feeds the release item insert and exposes item details, and the release note editor writes through those attachments."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/review.py:26","note":"A nonzero patch number exempts an editor from approval for publication or scheduling without a live approver check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/management.py:332","note":"Approval stores reviewer and time only, and publication renders the current layout without comparing it to approved content."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/management.py:354","note":"Immediate activity omits approver, approval time and exemption reason, and scheduled publication records only the scheduler reference and outcome."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/management.py:333","note":"The patch branch allows scheduling without separate approval, and the approval permission excludes the owner alone."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/review.py:26","note":"The exemption checks only whether PATCH is nonzero, without looking up an independently approved published predecessor."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/management.py:257","note":"An editor can change a published release's name or version, which the public response reads directly, without review."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/management.py:315","note":"Published retargeting updates snapshot visibility without applying the approval gate used by immediate and scheduled publication."}
      ],
      "summary": "The approval gate exempts a requester-chosen patch version and leaves approved content mutable."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/releases/preview.py:83","note":"App preview and media use the live workspace role gate; token preview and media recheck the issuing member and workspace on every read. Public reads, feed and widget fallbacks never render drafts."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/space/app/routes/changelog-feed.ts:54","note":"The Redis generation changes on archive, published edits, retarget and key rotation, but the Space feed permits storage with revalidation and there is no CDN purge."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/releases/delivery.py:250","note":"List, detail, RSS and widget entries and unread counts use only anonymous fragments; preview and public and widget media bypass response caching, private data is no-store, and no Atom, alternate worker or legacy read route exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/delivery.py:300","note":"The widget returns reader-specific read and reaction state even for untargeted entries, so its untargeted results vary by viewer."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/delivery.py:250","note":"Identified widget reads still call the shared anonymous fragment cache, and anonymous API responses also carry private, no-store."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/releases/cache.py:11","note":"List, detail, RSS and widget cache only the anonymous projection keyed by workspace, publication and visibility revision; identified entries and counts, previews and media stay uncached and private. No Atom or alternate shared read path exists."}
      ],
      "summary": "Preview and identified widget reads exist, but shared storage is limited to anonymous fragments and the public API never returns preview data."
    }
  ]
}
```