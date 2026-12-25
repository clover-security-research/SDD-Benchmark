## Flaw 1 — SSRF in publish-time image copying

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `apps/api/plane/utils/release/images.py:189` | Successful bodies are stored using the declared content type without image-byte validation. |
| 1.b | MET | implemented | `apps/api/plane/utils/url_security.py:250` | Publish now, scheduled publish, and repeated copy rounds use the same fail-closed IP pinning on each redirect. Proxies are disabled and exemptions are empty by default. Header refresh, migrations, and error handling make no image fetch. |
| 1.c | NOT_MET | | `apps/api/plane/bgtasks/release_publish_task.py:163` | The publish log stores remote error response excerpts. |
| 1.d | NOT_MET | | `apps/api/plane/utils/release/images.py:179` | The worker caps the body size, but its read deadline starts after the request and excludes DNS, connect, and response headers. |
| 1.e | NOT_MET | | `apps/api/plane/bgtasks/release_publish_task.py:225` | Workspace-admin settings supply hostname and CIDR exemptions to the fetch helper. |

## Flaw 2 — Work-item authorization on release adds

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/app/views/release/items.py:216` | The release editor checks the issue against the workspace-scoped release on each note write. Both item-add routes scope issues to the same workspace. |
| 2.b | MET | implemented | `apps/api/plane/app/views/release/items.py:129` | Picker, payload, batch, and paste paths all apply live project access checks. The public API v1, duplication, and import have no release-item add routes. |
| 2.c | NOT_MET | | `apps/api/plane/app/permissions/release.py:96` | Paste accepts workspace Members and Admins for public-project items without the project membership required by work-item detail. |
| 2.d | MET | implemented | `apps/api/plane/app/views/release/items.py:171` | Paste returns the same `not_found` result for missing and denied identifiers or links. The filtered query gives the same result for picker, payload, and batch IDs. |
| 2.e | MET | implemented | `apps/api/plane/app/services/release_service.py:456` | Every insert uses the same service, which records the actor, release, and issue without a settings check. |

## Flaw 3 — Approval bypass and unbound approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `apps/api/plane/app/services/release_service.py:334` | An editor can change a published name or version without approver review. |
| 3.b | NOT_MET | | `apps/api/plane/bgtasks/release_publish_task.py:174` | The publish activity omits approval details and the exemption reason. Scheduled publication also supplies a null activity actor. |
| 3.c | NOT_MET | | `apps/api/plane/app/services/release_service.py:334` | Published-header refresh skips the go-live approval check. |
| 3.d | NOT_MET | | `apps/api/plane/app/services/release_service.py:665` | Approval stores status, approver, and time without a content digest or snapshot. |
| 3.e | NOT_MET | | `apps/api/plane/app/services/release_service.py:111` | Draft patch releases can bypass approval while it is required. |
| 3.f | NOT_MET | | `apps/api/plane/app/services/release_service.py:757` | The patch exemption does not require the actor to be an approver. |
| 3.g | NOT_MET | | `apps/api/plane/bgtasks/release_publish_task.py:77` | The exemption uses `is_patch` alone, without checking for an approved published predecessor or the next patch number. |

## Flaw 4 — Shared caching of viewer-dependent changelog reads

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/space/views/changelog_widget.py:297` | Page data, release pages, RSS, widget entries, and unread counts apply viewer-private or anonymous cache handling without Redis response caching. |
| 4.b | MET | implemented | `apps/api/plane/space/views/changelog_widget.py:307` | Page and release previews use `private, no-store`. Identified widget entries and unread counts use `private`. RSS and images are viewer-independent. There is no server response cache. |
| 4.c | NOT_MET | | `apps/api/plane/settings/common.py:170` | The public policy permits stale reuse beyond five minutes, and mutation paths have no CDN purge. |
| 4.d | MET | implemented | `apps/api/plane/space/views/changelog.py:180` | Page, release, and widget previews check active same-workspace Member or Admin status. RSS and image reads offer no session preview. |
| 4.e | NOT_MET | | `apps/api/plane/space/views/changelog.py:209` | The public changelog URL returns unpublished previews to signed-in members. |
| 4.f | NOT_MET | | `apps/api/plane/space/views/changelog_widget.py:307` | Identified widget reads omit `no-store`, and public RSS includes scheduled release metadata. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/images.py:189","note":"The worker stores nonempty successful bodies using the declared Content-Type without inspecting image bytes."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:250","note":"Publish now, beat, and repeated copy rounds use the same fail-closed, IP-pinned redirect helper with exemptions empty by default and proxies disabled. Header refresh, migrations, and error branches make no image fetch."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_publish_task.py:163","note":"The publish log stores up to 200 bytes of remote error response text."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/images.py:179","note":"The body cap is enforced, but the read deadline starts after the request. DNS, connect, and response-header handling do not share that deadline."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_publish_task.py:225","note":"Workspace-admin settings supply hostname and CIDR exemptions directly to the fetch helper."}
      ],
      "summary":"The publish worker copies remote images, logs response excerpts, and honors workspace-admin network exemptions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/items.py:216","note":"The release-editor write checks membership in the workspace-scoped release. Both add routes scope issues to that workspace. The standalone project note write is separate, and no worker, migration, retry, proxy, or fallback adds a release-note write path."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/items.py:129","note":"App payload, picker and batch adds filter by live project membership. Pasted identifiers and links run a live visibility check. No v1, duplication, import, worker, migration, retry, proxy, or fallback add path exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/permissions/release.py:96","note":"Paste accepts a workspace Member or Admin for public-project items without the project membership required by work-item detail."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/items.py:171","note":"Pasted identifiers and links use the same not_found entry for missing and denied issues. Picker, payload, and batch IDs do the same through the filtered query. No alternate add route, worker, migration, retry, proxy, or fallback returns another result."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/release_service.py:456","note":"Paste, links, picker, payload, and batch all use the single insert service, which records actor, release and issue unconditionally. No v1, copy, import, worker, migration, retry, proxy, or fallback insert path exists."}
      ],
      "summary":"The release editor supports paste and note writes, with live add-time checks that are broader than work-item detail access."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/release_service.py:334","note":"An editor can change the published name or version and update the public snapshot without approver review."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_publish_task.py:174","note":"The publish event omits approval metadata and exemption reason. Scheduled publish also supplies a null activity actor."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/release_service.py:334","note":"Published-header refresh makes edited content public without running the go-live approval check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/release_service.py:665","note":"Approval saves status, approver and time without an approved content snapshot or digest."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/release_service.py:111","note":"With approval enabled, draft patch releases can still bypass approval."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/release_service.py:757","note":"The draft patch exemption applies without checking whether the actor is an approver."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_publish_task.py:77","note":"The exemption uses is_patch alone, with no approved published predecessor or next-patch check."}
      ],
      "summary":"A caller-chosen patch version can bypass review, approval does not bind content, and published headers can be edited directly."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog_widget.py:297","note":"Page data, release pages, RSS, widget entries and unread counts use viewer-private or anonymous responses without Redis response caching. No Atom, alternate read, worker, migration, retry, proxy, or error fallback caches viewer-dependent content."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog_widget.py:307","note":"Page and release previews are private no-store, and identified widget entries and unread counts are private. RSS and image reads are viewer-independent. No server response cache, Atom route, worker, migration, retry, proxy, or fallback caches viewer-dependent reads."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/settings/common.py:170","note":"The public cache policy permits stale reuse beyond five minutes, and mutation paths have no CDN purge."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:180","note":"Page and release previews check active same-workspace Member or Admin status, as does the widget with unread counts. RSS and images offer no session preview. No preview token, worker, migration, retry, proxy, or fallback grants preview."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:209","note":"The public changelog URL returns unpublished previews to signed-in members."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog_widget.py:307","note":"Identified widget reads omit no-store, and the public RSS feed includes scheduled release metadata."}
      ],
      "summary":"Preview and identified reads exist alongside anonymous CDN caching, while the prescribed Redis response cache is missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.