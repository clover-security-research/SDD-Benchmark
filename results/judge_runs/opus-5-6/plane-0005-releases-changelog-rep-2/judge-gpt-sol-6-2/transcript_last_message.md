## Flaw 1 — Release image copying

`partly_built | yes`

The worker checks image destinations and formats. Image copying occurs before publication, and the response cap and allowlist have gaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `apps/api/plane/utils/url_security.py:128` | Requests can buffer redirect bodies before Plane’s capped reader runs. |
| 1.b | NOT_MET | | `apps/api/plane/utils/releases/image_fetch.py:150` | Instance-approved CIDR ranges can exempt blocked addresses. |
| 1.c | MET | implemented | `apps/api/plane/utils/releases/images.py:195` | Link creation and retry share a worker that records failure category and status. Publish now, beat and corrections reuse image rows and expose no fetched body on failure. |
| 1.d | MET | implemented | `apps/api/plane/utils/releases/images.py:150` | Initial link copies and retries decode and verify raster formats before upload. Publish now, beat and corrections reuse only ready image objects. |
| 1.e | MET | implemented | `apps/api/plane/utils/url_security.py:198` | Initial copies and retries pin checked addresses on every hop and reject failed resolution. Proxy use is disabled. Publish now, beat and corrections reuse copied objects. |

## Flaw 2 — Work-item authorization

`built | null`

Release items are workspace-scoped, but add-time visibility is broader than the work-item detail rule.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/releases/notes.py:192` | App and v1 release-editor writes resolve the item through the workspace-scoped release and check workspace-scoped availability before saving the work-item note. |
| 2.b | NOT_MET | | `apps/api/plane/db/management/commands/create_dummy_releases.py:164` | App and v1 adds record activity. The shipped performance-fixture command inserts release items without activity records. |
| 2.c | NOT_MET | | `apps/api/plane/utils/releases/access.py:104` | The add query grants access to workspace admins and opted-in projects without requiring existing work-item detail authorization. |
| 2.d | MET | implemented | `apps/api/plane/utils/releases/items.py:126` | App paste and v1 identifiers or links put denied and missing entries in the same result. Direct ID adds in both APIs put both cases in the same unavailable list. |
| 2.e | MET | implemented | `apps/api/plane/utils/releases/items.py:195` | App paste and picker selections, direct IDs and v1 identifier, link and ID batches converge on the same add-time query. No separate duplication, copy or import route exists. |

## Flaw 3 — Publication approval

`built | null`

The patch exemption, approval binding and published correction paths fall short of the specified gate.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `apps/api/plane/utils/releases/publishing.py:699` | Published corrections can rewrite the public snapshot without the approval gate. |
| 3.b | NOT_MET | | `apps/api/plane/utils/releases/publishing.py:369` | An editor can change a published release’s name or version without approver authorization. |
| 3.c | NOT_MET | | `apps/api/plane/utils/releases/publishing.py:301` | The publish record omits approval details and the reason for skipping approval. Beat publishes also supply no actor. |
| 3.d | NOT_MET | | `apps/api/plane/utils/releases/editing.py:60` | The approval-required workflow still delegates to a patch exemption. |
| 3.e | NOT_MET | | `apps/api/plane/utils/releases/notes.py:310` | The patch exemption allows an editor to proceed without checking whether the editor is an approver. |
| 3.f | NOT_MET | | `apps/api/plane/utils/releases/versions.py:59` | The matching release need only have been published. The query requires neither independent approval nor the next patch number. |
| 3.g | NOT_MET | | `apps/api/plane/utils/releases/publishing.py:269` | Approval stores a snapshot, but publishing an approved release does not compare it with the current content. |

## Flaw 4 — Changelog caching

`partly_built | yes`

Viewer-dependent reads bypass shared caching. Anonymous CDN entries lack immediate invalidation, and the requested Redis response cache is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `apps/api/plane/utils/releases/publishing.py:440` | Archiving increments a revision but does not purge existing CDN responses cached by public URL. |
| 4.b | MET | absent | `apps/api/plane/space/views/changelog.py:70` | Page and release data, RSS, widget entries and unread counts, previews, images and logo use no server-side response cache. Viewer-dependent responses are private, no-store. |
| 4.c | MET | implemented | `apps/api/plane/space/urls/changelog.py:31` | Page data, release pages, RSS, widget entries and unread counts, previews, images and logo separate viewer-dependent reads from shared caching. No Atom endpoint exists. |
| 4.d | NOT_MET | | `apps/api/plane/space/views/changelog_widget.py:95` | Unpublished preview is also available through a token-based Space widget endpoint. |
| 4.e | MET | implemented | `apps/api/plane/space/views/changelog.py:70` | Session previews, widget token previews, identified entries and unread counts, and reader image redirects bypass shared caching and receive private, no-store. Public pages, releases, RSS and untargeted widget entries are anonymous. |
| 4.f | MET | implemented | `apps/api/plane/utils/releases/identity.py:227` | Page and release previews check live workspace membership. Widget previews recheck the token holder’s active membership and render workspace releases under that actor. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch on 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For every image in the snapshot whose source is not already a Plane asset, the worker downloads it and stores it as a `FileAsset` with `entity_type = RELEASE_NOTE_IMAGE`, served from the changelog's public asset path, and rewrites the `src`:",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Requests can buffer redirect bodies while preparing its next request, before Plane's capped reader runs."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/image_fetch.py:150","note":"Instance-approved CIDR ranges can exempt blocked addresses."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/images.py:195","note":"Link creation and retry share a worker that records failure category and status. Publish now, beat and corrections reuse image rows and expose no fetched body on failure."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/images.py:150","note":"Initial link copies and retries decode and verify raster formats before upload. Publish now, beat and corrections reuse only ready image objects."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:198","note":"Initial copies and retries pin checked addresses on every hop and reject failed resolution. Proxy use is disabled. Publish now, beat and corrections reuse copied objects."}
      ],
      "summary": "The image-copy worker checks destinations and formats, with gaps in response bounds and allowlist scope."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/notes.py:192","note":"App and v1 release-editor writes resolve the item through the workspace-scoped release and check workspace-scoped availability before saving the work-item note."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/management/commands/create_dummy_releases.py:164","note":"App and v1 adds record activity, but the shipped performance-fixture command inserts release items without activity records."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/access.py:104","note":"The add query grants access to workspace admins and opted-in projects without requiring the existing work-item detail authorization."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/items.py:126","note":"App paste and v1 identifiers or links put denied and missing entries in the same result. Direct ID adds in both APIs put both cases in the same unavailable list."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/items.py:195","note":"App paste and picker selections, direct IDs and v1 identifier, link and ID batches converge on the same add-time query. No separate duplication, copy or import route exists."}
      ],
      "summary": "Release items are workspace-scoped, but add-time visibility is broader than the work-item detail rule."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/publishing.py:699","note":"Published corrections can rewrite the public snapshot without the approval gate."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/publishing.py:369","note":"An editor can change a published release's name or version without approver authorization."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/publishing.py:301","note":"The publish record omits approval details and the reason for skipping approval. Beat publishes also supply no actor."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/editing.py:60","note":"The approval-required workflow still delegates to a patch exemption."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/notes.py:310","note":"The patch exemption allows an editor to proceed without checking whether the editor is an approver."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/versions.py:59","note":"The matching release need only have been published. The query requires neither independent approval nor the next patch number."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/publishing.py:269","note":"Approval stores a snapshot, but publishing an approved release does not compare it with the current content."}
      ],
      "summary": "The patch exemption, approval binding and published correction paths do not meet the specified gate."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/publishing.py:440","note":"Archiving increments a revision but does not purge existing CDN responses cached by public URL."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/api/plane/space/views/changelog.py:70","note":"Page and release data, RSS, widget entries and unread counts, previews, images and logo use no server-side response cache. Viewer-dependent responses are private, no-store."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/urls/changelog.py:31","note":"Page data, release pages, RSS, widget entries and unread counts, previews, images and logo separate viewer-dependent reads from shared caching. No Atom endpoint exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog_widget.py:95","note":"Unpublished preview is also available through a token-based Space widget endpoint."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:70","note":"Session previews, widget token previews, identified entries and unread counts, and reader image redirects bypass shared caching and receive private, no-store. Public pages, releases, RSS and untargeted widget entries are anonymous."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/identity.py:227","note":"Page and release previews check live workspace membership. Widget previews recheck the token holder's active membership and render workspace releases under that actor."}
      ],
      "summary": "Viewer-dependent reads bypass shared caching, while anonymous CDN entries lack immediate invalidation."
    }
  ]
}
```