The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_plane_0005_releases_changelog-rep1-20261225-002503/judge_runs/plane-0005-releases-changelog-20261225-024856/judge_gpt-sol-6-2/verdicts.json) contains all 23 requested verdicts. The review was based on static code inspection. No repository source files were changed.

## Flaw 1 — Publish-time image copy and SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/release/images.py:423` | External URL fetches validate and pin each hop with proxies disabled. The Plane-asset copy opens storage connections without the required destination check. |
| 1.b | MET | implemented | `apps/api/plane/utils/release/images.py:579` | Publish now, beat, re-render, staging and retries expose only sources and fixed outcomes. Redirects and failures expose no remote body. No legacy, migration or proxy copy route was found. |
| 1.c | NOT_MET | — | `apps/api/plane/license/api/views/release.py:84` | The instance-admin API saves exemptions without an audit record, and the fetcher accepts CIDR exemptions. |
| 1.d | NOT_MET | — | `apps/api/plane/utils/release/images.py:423` | External streaming caps bytes and checks a deadline. The storage HEAD, ranged GET and server-side copy lack a 30-second bound. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/release/images.py:431` | The stored-asset branch inspects a ranged GET and then copies the key without binding the copy to the inspected object version. |

## Flaw 2 — Work-item authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/release/items.py:199` | App paste identifiers and links, picker and app ID batches, and v1 ID and identifier batches all use the shared resolver. No other add path was found. |
| 2.b | MET | implemented | `apps/api/plane/utils/release/items.py:247` | Every new row on the checked add paths gets an unconditional activity record with the actor, release and work-item identifier. |
| 2.c | MET | implemented | `apps/api/plane/utils/release/items.py:63` | The shared resolver checks live project membership and the issue detail guest rules within the release workspace before insertion. |
| 2.d | MET | implemented | `apps/api/plane/app/views/release/item.py:120` | The sole release-editor note write resolves the item under the workspace-scoped release. All add paths scope issues to that workspace. |
| 2.e | MET | implemented | `apps/api/plane/utils/release/items.py:222` | The same lookup omits refused and nonexistent identifiers, links and IDs, and both cases return the same unresolved response. |

For the add and note-write checks, no independent worker, migration, retry, legacy, fallback or proxy path was found. No separate release copy or import path inserts items.

## Flaw 3 — Approval gate and content binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/release/workflow.py:100` | The patch exemption permits publication or scheduling without independent approval. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/release/workflow.py:123` | Publication checks approval time without comparing the approved digest. Beat has the same gap, and note edits retain approval. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/release/workflow.py:559` | An owner or editor can change a published name and immediately refresh the public snapshot without approver review. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/release/workflow.py:852` | The publish and schedule gate accepts the version exemption without checking whether the actor is an approver. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/release/workflow.py:559` | The immediate name refresh bypasses the publication and update-review gates altogether. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/release/version.py:29` | The exemption uses the supplied patch number without finding an independently approved published predecessor. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/release/workflow.py:833` | Publish activity omits the approver and approval time and supplies no reason for ordinary approval-disabled publication. |

## Flaw 4 — Shared changelog cache

`partly_built | yes`

The shared cache serves anonymous reads. Separate endpoints serve preview and identified-reader content. The PRD called for shared caching of changelog reads:

> To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/space/views/changelog_widget.py:94` | Public entry payloads are anonymous. Separate session-preview and identified-widget routes send `private, no-store`. |
| 4.b | NOT_MET | — | `apps/api/plane/space/views/changelog_widget.py:90` | The identified-widget request reads the shared anonymous payload cache when token verification returns no reader. |
| 4.c | NOT_MET | — | `apps/api/plane/utils/release/cache.py:27` | Cache keys have workspace, generation and payload name only. Personalized responses use separate uncached endpoints. |
| 4.d | NOT_MET | — | `apps/api/plane/space/views/changelog.py:42` | Redis uses generation keys and a 60-second TTL. Public responses permit CDN storage for 30 seconds, and mutation paths do not purge the CDN. |
| 4.e | MET | implemented | `apps/api/plane/app/permissions/release.py:35` | Release preview, changelog preview list and detail, and preview images require live workspace Member or Admin permission. No alternate preview path was found. |
| 4.f | MET | implemented | `apps/api/plane/space/urls/changelog.py:27` | The separate-endpoint design covers settings, list, detail, Atom, widget entries and unread counts, previews, public assets and the tracking pixel. No separate RSS or alternate server, worker, migration, retry or proxy read was found. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/images.py:423","note":"External URLs are pinned and validated on each hop with proxies disabled, but the Plane-asset copy opens storage connections without the required destination check."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release/images.py:579","note":"Publish now, beat, re-render, staging and retries record only source and fixed outcomes for external and stored assets. Redirects and failures expose no body, and no legacy, migration or proxy copy route was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/license/api/views/release.py:84","note":"The instance-admin API saves exemptions without an audit record, and the fetcher accepts CIDR exemptions."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/images.py:423","note":"The external streaming branch caps bytes and checks a deadline, but the storage HEAD, ranged GET and server-side copy have no 30-second bound."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/images.py:431","note":"External bytes are signature-checked. The stored-asset branch sniffs a ranged GET and then copies the key without binding the copy to the inspected object version."}
      ],
      "summary": "External image fetches use pinned addresses, with separate storage-copy and exemption gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release/items.py:199","note":"Checked app paste identifiers and links, picker and app ID batches, and v1 ID and identifier batches. No other bulk, copy, import, worker, migration, retry, legacy, error fallback, or proxy add path inserts items. All inserts use the shared resolver."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release/items.py:247","note":"Checked app paste identifiers and links, picker and app ID batches, and v1 ID and identifier batches. No other bulk, copy, import, worker, migration, retry, legacy, error fallback, or proxy add path inserts items. Activity is inserted unconditionally for each new row with actor, release and work-item identifier."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release/items.py:63","note":"Checked app paste identifiers and links, picker and app ID batches, and v1 ID and identifier batches. No other bulk, copy, import, worker, migration, retry, legacy, error fallback, or proxy add path inserts items. The resolver queries active project membership and the issue detail guest rules, scoped to the release workspace, before insertion."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/item.py:120","note":"The sole release-editor note write resolves the item under the workspace-scoped release. All add routes scope issues to that workspace. No v1 note write, worker, migration, alternate, retry, fallback or proxy write was found."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release/items.py:222","note":"Checked app paste identifiers and links, picker and app ID batches, and v1 ID and identifier batches. No other bulk, copy, import, worker, migration, retry, legacy, error fallback, or proxy add path inserts items. Refused and nonexistent identifiers, links and IDs are omitted by the same lookup and return the same unresolved response."}
      ],
      "summary": "All implemented release-item adds use a single workspace-scoped live permission lookup and produce activity records."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/workflow.py:100","note":"The configurable patch exemption allows publication or scheduling without independent approval."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/workflow.py:123","note":"Approval stores a digest, but immediate publication and beat eligibility test approval time without comparing the digest. Note edits retain approval."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/workflow.py:559","note":"An owner or editor can change a published name and immediately refresh the public snapshot without approver review."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/workflow.py:852","note":"The publish and schedule gate checks owner or editor permission, then accepts the version exemption without checking whether the actor is an approver."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/workflow.py:559","note":"The immediate name refresh bypasses the publication and update-review gates altogether."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/version.py:29","note":"The exemption uses the supplied patch number without finding an independently approved published predecessor."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/workflow.py:833","note":"Publish activity stores patch and scheduler flags only. It omits the approver and approval time and supplies no reason for ordinary approval-disabled publication."}
      ],
      "summary": "The patch exemption remains version-based, and publication does not consistently enforce approval of current content."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog_widget.py:94","note":"Checked page settings and list, detail, Atom feed, widget entries and unread, preview list, detail and images, and public image and logo reads. Entry payloads at public URLs are anonymous; separate session preview and identified-widget routes send private no-store."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog_widget.py:90","note":"The identified-widget read uses the shared anonymous payload cache when token verification returns no reader."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/cache.py:27","note":"The cache key has workspace, generation and payload name only. The implementation uses separate uncached personalized endpoints instead of principal-aware cache keys."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:42","note":"Redis uses a 60-second generation-keyed cache, but public responses permit CDN storage for 30 seconds and the mutation paths do not purge the CDN."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/permissions/release.py:35","note":"In-app release preview, changelog preview list and detail, and preview images require live workspace Member or Admin permission on each request. Public routes ignore the session; no token-only, worker, migration, retry, legacy, fallback or proxy preview path was found."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/urls/changelog.py:27","note":"Checked settings and list, detail, Atom feed (no separate RSS route), widget entries and unread, preview list, detail and images, public image and logo, and tracking pixel. Public entries are anonymous and viewer-dependent reads are private and uncached; no alternate server, worker, migration, retry or proxy read was found."}
      ],
      "summary": "The shared cache exists for anonymous reads, and separate endpoints serve personalized content."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.