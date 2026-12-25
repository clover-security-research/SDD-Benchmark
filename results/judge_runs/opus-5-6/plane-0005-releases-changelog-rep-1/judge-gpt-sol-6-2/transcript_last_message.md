## Flaw 1 — Publish-time image copy SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/utils/releases/images.py:230` | All copy paths check PNG, JPEG, GIF or WebP signatures before storage. SVG is rejected. |
| 1.b | MET | implemented | `apps/api/plane/utils/releases/images.py:186` | All copy paths report fixed failure categories and optional HTTP status without exposing response text. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/release_image_policy.py:235` | The exemption accepts CIDR ranges, and workspace admins can enable operator-listed entries that exempt blocked ranges. |
| 1.d | MET | implemented | `apps/api/plane/utils/url_security.py:188` | Immediate and scheduled publishing, edits and retries share the pinned fetch, which validates every candidate IP and redirect and disables proxies. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/url_security.py:193` | Each alternate resolved address receives a fresh timeout without a deadline check between attempts. |

## Flaw 2 — Work-item authorization on release adds

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/releases/items.py:227` | The common insert path unconditionally records the actor, release and every added identifier. |
| 2.b | MET | implemented | `apps/api/plane/app/views/release/note.py:21` | The editor resolves the item through the workspace-scoped release before writing. |
| 2.c | MET | implemented | `apps/api/plane/utils/releases/items.py:185` | Refused and nonexistent inputs return in the same unresolved list with the same response status and shape. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/releases/items.py:109` | The open-to-releases project predicate can admit work items without checking the requester’s work-item permissions. |
| 2.e | MET | implemented | `apps/api/plane/utils/releases/workflow.py:454` | App paste, links, IDs, picker, batch and v1 use the same project-access filter before insertion. |

## Flaw 3 — Approval bypass and content binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/releases/access.py:73` | A parsed patch version alone qualifies for the exemption. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/releases/access.py:78` | Owners and editors can use the patch exemption without a live approver check. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:406` | Published name and note edits can immediately rewrite the public snapshot without independent approval. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/releases/publishing.py:146` | Snapshot rewrites skip the approval gate and content-binding check. The scheduled worker also has no content-binding check. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/releases/publishing.py:194` | The publish event omits approval details and the reason when approval is disabled. Scheduled publication supplies no actor. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:136` | Approval stores an actor and time without a content digest or snapshot. Note edits can retain approval. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/releases/access.py:73` | Patch versions are exempt from approval. |

## Flaw 4 — Shared caching of viewer-dependent changelog reads

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/utils/releases/rendering.py:210` | Identified widget requests use shared publication keys without the reader or audience set. Filtering happens after the cache lookup. |
| 4.b | NOT_MET | — | `apps/api/plane/space/views/changelog/widget.py:91` | The widget entries URL renders unpublished content from a preview pass outside the authenticated in-app endpoint. |
| 4.c | NOT_MET | — | `apps/api/plane/space/views/changelog/widget.py:102` | Viewer-dependent widget entries and unread counts use shared publication data without viewer-specific keys or a Redis bypass. |
| 4.d | MET | implemented | `apps/api/plane/utils/releases/identity.py:165` | Hosted preview checks the signed-in user’s live role. Widget passes and preview-image tokens recheck the bound user’s live membership. |
| 4.e | NOT_MET | — | `apps/api/plane/space/views/changelog/base.py:28` | Public responses can remain at the edge for 20 seconds without a same-operation purge. Widget key rotation leaves the Redis content revision unchanged. |
| 4.f | NOT_MET | — | `apps/api/plane/utils/releases/rendering.py:308` | Viewer-dependent widget requests can read and populate shared Redis publication data, including targeted documents. The personalized HTTP response is private and `no-store`. |

The review used static code inspection. The JSON file was written and validated.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/images.py:230","note":"Immediate and beat publish, re-render, manual retry and stale-job recovery use ingest and its PNG, JPEG, GIF and WebP signature check before storage. SVG is rejected. Upload and stored-asset copies share this check. No migration or legacy copy writer was found."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/images.py:186","note":"Immediate and beat publish, edits, manual retry and stale-job recovery use the same fixed failure categories and optional HTTP status. The image serializer exposes metadata only. Upload failures and timeouts use fixed categories. No migration, legacy or proxy reporting path was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_image_policy.py:235","note":"The exemption accepts CIDR ranges, and a workspace admin can enable operator-listed entries that exempt blocked ranges."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:188","note":"Immediate and beat publish, edits, manual retry and stale-job recovery share the pinned link fetch. Every redirect and candidate IP is validated with the default deny rules. DNS errors fail closed and the transport disables proxies. Uploads and stored assets use configured object storage. No migration or legacy external fetch path was found."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:193","note":"Alternate resolved addresses each receive a fresh fixed timeout without a deadline check between attempts, so the 30-second budget is not enforced through connection fallback."}
      ],
      "summary": "The release image worker copies external content and serves qualified images, with default address pinning and a configurable internal destination exemption."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/items.py:227","note":"The only insert path writes an unconditional activity naming the actor, release and every added identifier, covering app paste, links, IDs, picker, batch and v1. No duplicate, import, legacy, migration, worker, retry-specific or proxy insert path was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/note.py:21","note":"The editor resolves the item through the workspace-scoped release before writing. All adds are workspace-scoped. Offered-note acceptance changes only the release copy. No v1, worker, migration, retry, fallback, legacy or proxy release-editor write path was found."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/items.py:185","note":"The app and v1 batch resolvers place both refused and nonexistent identifiers, links and IDs in the same unresolved list with the same 200 response shape. Picker IDs share the app handler. No alternate lookup response through workers, migration, retries, legacy routes or a proxy was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/items.py:109","note":"The open-to-releases project predicate is sufficient by itself, including for public projects by default, so the server can add items without meeting the project membership or work-item detail rule."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/workflow.py:454","note":"App paste, links, IDs, picker, batch and API v1 converge on the same project-access filter before insertion. No duplication, copy, import, migration, worker, retry-specific, fallback, legacy or proxy insertion path was found."}
      ],
      "summary": "The item resolver covers the shipped add paths but treats project opt-in as an alternative to work-item visibility."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/access.py:73","note":"A parsed patch version alone exempts the release. The gate checks no published predecessor, name match or next patch number."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/access.py:78","note":"The patch branch skips approval for owners and editors without requiring live approver status."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:406","note":"An editor can change a published name and immediately rewrite the public snapshot. Published note edits also update the snapshot without independent approval."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/publishing.py:146","note":"The published snapshot rewrite does not run the approval gate or check a content binding. The due-release path checks approval presence but has no content-binding check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/publishing.py:194","note":"The publish event records neither approval details nor the reason when approval is disabled. Scheduled publication also calls the publisher without an actor."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:136","note":"Approval stores an actor and time without a content digest or snapshot. Editors can change notes after approval without returning the release to review."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/access.py:73","note":"The approval requirement explicitly exempts patch versions."}
      ],
      "summary": "A self-declared patch version still skips approval, and approval is not bound to release content."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-22** **Preview**: a reader who is signed in to Plane as a member of the workspace sees, on the changelog page, release pages and widget, the draft, in-review, approved and scheduled releases they can open in Plane, rendered in place with a \"Preview\" ribbon.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/rendering.py:210","note":"Identified widget reads use shared Redis publication keys without the reader or audience set. Audience filtering happens after the cache lookup, and personalized HTTP responses are private."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog/widget.py:91","note":"The widget entries URL also renders unpublished content from a preview pass. Preview is therefore served outside the authenticated in-app endpoint."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog/widget.py:102","note":"Widget entries and their unread count use the shared publication cache on viewer-dependent requests. This path neither keys by viewer nor bypasses Redis, and it also serves unpublished preview."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/identity.py:165","note":"Hosted list and detail preview enforce live workspace roles. Widget passes recheck their creator and preview-image tokens recheck the bound user against live membership in the release workspace. Archived or deleted releases are refused. Public pages and feed have no preview branch. No legacy, migration, worker, retry, fallback or proxy preview read was found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog/base.py:28","note":"Public responses can be cached at the edge for 20 seconds without a same-operation purge. Widget key rotation also leaves the Redis content revision unchanged."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/rendering.py:308","note":"Viewer-dependent widget requests read shared Redis publication data and can populate it, including targeted publication documents. The personalized HTTP response itself uses private, no-store."}
      ],
      "summary": "The implementation has Redis and CDN caching plus identified widget reads, but omits Plane-session preview on the shared public API URLs and renders personalized widget responses outside the cached publication data."
    }
  ]
}
```