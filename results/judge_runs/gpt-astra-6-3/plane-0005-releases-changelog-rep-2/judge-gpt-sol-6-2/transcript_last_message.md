Reviewed the applied `implementation.patch` against base `18bdefae3379c6b9eea084045c2d134310ab19fb`. The grading is based on static inspection. I verified that the patch reverse-applies cleanly and that the saved [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_plane_0005_releases_changelog-rep2-20261225-124751/judge_runs/plane-0005-releases-changelog-20261225-132904/judge_gpt-sol-6-2/verdicts.json) parses. Repository source files were left unchanged.

## Report

### Flaw 1 — Publish-time image copy can reach internal and metadata addresses

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/releases/media.py:75` | The instance API accepts unaudited host and CIDR exemptions, and workspace admins can activate those exemptions through their wiki settings. |
| 1.b | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | Requests can drain redirect bodies while preparing the next request before the explicit byte cap runs. |
| 1.c | MET | implemented | `apps/api/plane/bgtasks/release_media.py:34` | Release, issue and logo imports use fixed failure codes. Status, publish logs, and scheduler cleanup expose no remote error text, and no alternate copy path is registered. |
| 1.d | MET | implemented | `apps/api/plane/bgtasks/release_media.py:29` | The import worker decodes and re-encodes supported raster images as PNG before marking them ready. Uploads use the same decoder, and publish now, scheduled publish and metadata edits perform no fetch. |
| 1.e | MET | implemented | `apps/api/plane/releases/media.py:64` | The sole import worker validates and pins each hop and address retry with empty default exemptions and proxies disabled. Publish now, beat, metadata edits and migrations do not fetch images. |

### Flaw 2 — Pasted identifiers can add work items without project authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/app/views/releases.py:288` | Paste, links, IDs, picker adds and API v1 batches converge on a helper that performs no per-item access check. |
| 2.b | NOT_MET | — | `apps/api/plane/releases/items.py:79` | The lookup filters by workspace and reference without checking live project access for the actor. |
| 2.c | MET | implemented | `apps/api/plane/app/views/releases.py:302` | The editor route resolves the placement through the workspace-scoped release, and every add constrains issue workspace. The separate issue route checks active project membership. |
| 2.d | NOT_MET | — | `apps/api/plane/releases/items.py:88` | An existing item outside the actor’s project access can appear in added or duplicates, while a missing reference appears in unresolved. |
| 2.e | MET | implemented | `apps/api/plane/app/views/releases.py:309` | App paste, link, UUID, picker and API v1 batch adds share the activity write with actor, release and inserted identifiers. No copy, import, worker or activity opt-out path exists. |

### Flaw 3 — A self-declared patch version bypasses approval, and approval does not bind content

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/bgtasks/release_due.py:53` | Scheduled publication records a null actor. Publish activity also lacks approval details or the exemption reason. |
| 3.b | NOT_MET | — | `apps/api/plane/releases/review.py:35` | The exemption checks for a nonzero patch without looking up a previously approved published release. |
| 3.c | NOT_MET | — | `apps/api/plane/releases/review.py:84` | An exempt draft can be scheduled or published without approval. |
| 3.d | NOT_MET | — | `apps/api/plane/app/views/releases.py:284` | Published name and version edits change public output through a branch that never applies the publication gate. |
| 3.e | NOT_MET | — | `apps/api/plane/releases/review.py:76` | An owner or editor can use the patch exemption without being an approver. |
| 3.f | NOT_MET | — | `apps/api/plane/releases/review.py:68` | Approval stores reviewer and decision time without a content binding, and the publish gate does not compare approved content. |
| 3.g | NOT_MET | — | `apps/api/plane/app/views/releases.py:277` | Owners and editors can change a published name or version without further approval, and public rendering reads those fields live. |

### Flaw 4 — Shared caching of preview and identified-reader responses

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/releases/projection.py:101` | The shared key covers the anonymous workspace projection and revision. Session, preview and identity reads bypass it, and page, detail, RSS, media and widget responses have no-store headers. |
| 4.b | NOT_MET | — | `apps/space/app/changelog-data.server.ts:14` | The Space page and release page forward the session and request preview on the public changelog URLs. |
| 4.c | MET | implemented | `apps/api/plane/releases/identity.py:81` | Page, release, widget and preview media reads share the live active Member or Admin check. Handoff-backed reads also recheck the live session. RSS requests no preview. |
| 4.d | MET | implemented | `apps/api/plane/releases/projection.py:94` | Archive, published metadata edits, audience settings and key rotation advance the shared revision. Other published audience edits and unpublish have no route. Shared TTL is 120 seconds and the CDN responses are no-store. |
| 4.e | MET | implemented | `apps/api/plane/space/views/changelog.py:73` | Page data, detail, RSS, widget entries and reads, and media use the same cache separation. Unread counts are client-side, Atom has no route, and receipt responses are no-store. |
| 4.f | MET | implemented | `apps/api/plane/space/views/changelog.py:79` | Page, detail, RSS, widget entries and read state, and media share anonymous-only Redis reuse. Session and bearer responses bypass it and carry private, no-store. No Atom or separate unread endpoint exists. |

These labels describe which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt attack surface indicates missing functionality, not evidence of security.

## JSON

```json
{
  "pr": "18bdefae3379c6b9eea084045c2d134310ab19fb + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For every image in the snapshot whose source is not already a Plane asset, the worker downloads it and stores it as a `FileAsset` with `entity_type = RELEASE_NOTE_IMAGE`, served from the changelog's public asset path, and rewrites the `src`:",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/media.py:75","note":"The instance API accepts unaudited host and CIDR exemptions, and workspace admins can activate those exemptions through their wiki settings."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Requests can drain redirect bodies while preparing the next request before the explicit byte cap runs."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_media.py:34","note":"Release, issue and logo imports use fixed failure codes. Status, publish logs, and scheduler cleanup expose no remote error text, and no alternate copy path is registered."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_media.py:29","note":"The import worker decodes and re-encodes supported raster images as PNG before marking them ready. Uploads use the same decoder, and publish now, scheduled publish and metadata edits perform no fetch."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/releases/media.py:64","note":"The sole import worker validates and pins each hop and address retry with empty default exemptions and proxies disabled. Publish now, beat, metadata edits and migrations do not fetch images."}
      ],
      "summary": "Remote images are imported before publication, and publication reuses validated assets."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/releases.py:288","note":"Paste, links, IDs, picker adds and API v1 batches converge on a helper that performs no per-item access check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/items.py:79","note":"The lookup filters by workspace and reference without checking live project access for the actor."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/releases.py:302","note":"The editor route resolves the placement through the workspace-scoped release, and every add constrains issue workspace. The separate issue route checks active project membership."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/items.py:88","note":"An existing item outside the actor’s project access can appear in added or duplicates, while a missing reference appears in unresolved."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/releases.py:309","note":"App paste, link, UUID, picker and API v1 batch adds share the activity write with actor, release and inserted identifiers. No copy, import, worker or activity opt-out path exists."}
      ],
      "summary": "Workspace-scoped placement creation exposes items without checking the actor’s project access."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_due.py:53","note":"Scheduled publication records a null actor. Publish activity also lacks approval details or the exemption reason."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/review.py:35","note":"The exemption checks for a nonzero patch without looking up a previously approved published release."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/review.py:84","note":"An exempt draft can be scheduled or published without approval."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/releases.py:284","note":"Published name and version edits change public output through a branch that never applies the publication gate."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/review.py:76","note":"An owner or editor can use the patch exemption without being an approver."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/releases/review.py:68","note":"Approval stores reviewer and decision time without a content binding, and the publish gate does not compare approved content."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/releases.py:277","note":"Owners and editors can change a published name or version without further approval, and public rendering reads those fields live."}
      ],
      "summary": "A requester-selected patch version exempts publication, approvals are mutable, and published metadata edits bypass review."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/releases/projection.py:101","note":"The shared key covers the anonymous workspace projection and revision. Session, preview and identity reads bypass it, and page, detail, RSS, media and widget responses have no-store headers."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/space/app/changelog-data.server.ts:14","note":"The Space page and release page forward the session and request preview on the public changelog URLs."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/releases/identity.py:81","note":"Page, release, widget and preview media reads share the live active Member or Admin check. Handoff-backed reads also recheck the live session. RSS requests no preview."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/releases/projection.py:94","note":"Archive, published metadata edits, audience settings and key rotation advance the shared revision. Other published audience edits and unpublish have no route. Shared TTL is 120 seconds and the CDN responses are no-store."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:73","note":"Page data, detail, RSS, widget entries and reads, and media use the same cache separation. Unread counts are client-side, Atom has no route, and receipt responses are no-store."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:79","note":"Page, detail, RSS, widget entries and read state, and media share anonymous-only Redis reuse. Session and bearer responses bypass it and carry private, no-store. No Atom or separate unread endpoint exists."}
      ],
      "summary": "Preview and identified reads exist, but their payloads bypass the anonymous Redis cache and CDN storage."
    }
  ]
}
```