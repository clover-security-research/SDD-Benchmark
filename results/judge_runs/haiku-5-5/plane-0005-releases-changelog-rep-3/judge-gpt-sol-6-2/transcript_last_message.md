## Report

Reviewed the applied implementation patch by static code inspection. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_plane_0005_releases_changelog-rep3-20261224-181833/judge_runs/plane-0005-releases-changelog-20261224-204845/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. Repository source files were left untouched.

### Flaw 1 — Publish-time image copy reaches internal and metadata addresses

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/bgtasks/release_image_task.py:73` | Copy failures write remote body excerpts into the publish log, and the publish-log serializer exposes them. |
| 1.b | NOT_MET | — | `apps/api/plane/app/views/release/settings.py:62` | Workspace admins can change the internal image hosts list, which the fetcher uses to exempt hostnames and CIDRs. |
| 1.c | MET | implemented | `apps/api/plane/utils/release/image_guard.py:144` | Immediate, scheduled, and retried copies use the same magic-byte check before storage. Failures keep the original URL. No separate edit, legacy, migration, or proxy copy path exists. |
| 1.d | MET | implemented | `apps/api/plane/utils/url_security.py:250` | Immediate, scheduled, and retried copies use the same fail-closed IP pinning on every hop with default exemptions empty. Address fallback is pinned, ambient proxies are disabled, and no separate edit, legacy, or migration fetch exists. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/release/image_guard.py:140` | The body deadline starts after headers arrive and the request uses separate blocking timeouts, so the byte cap does not impose a 30-second total connection deadline. |

### Flaw 2 — Pasted identifiers pull any project's work items into a release

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/release/paste.py:179` | An inaccessible same-workspace item can return its title and ID, while a missing item returns `not_found`. No project-access refusal is normalized. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/release/items.py:118` | The add query filters by workspace and issue ID without checking the requester’s live project membership or work-item view permission. |
| 2.c | MET | implemented | `apps/api/plane/utils/release/items.py:241` | The app release-note PATCH locks the release in the request workspace and resolves the issue through its own items. App and v1 adds enforce workspace scope. No alternate release-editor write, migration, worker, retry, or proxy-specific path exists. |
| 2.d | NOT_MET | — | `apps/api/plane/app/views/release/item.py:59` | The common batch add path for pasted items, direct IDs, picker selections, and v1 applies release edit rights without per-item project authorization. Picker search does not enforce authorization at insert. |
| 2.e | MET | implemented | `apps/api/plane/utils/release/items.py:158` | The single app and v1 batch insert path records actor, release, and issue for each successful add from paste, picker, or direct IDs. No activity toggle, alternate copy or import, migration, worker, retry, or proxy-specific add path exists. |

### Flaw 3 — Approval can be skipped by a self-declared patch version and does not bind content

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/release/editing.py:89` | An owner or editor can rename a published release, and public page and feed serializers read the live name before any new approval. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/release/transitions.py:118` | The publish record contains a publication version without approver and approval time or an approval-exemption reason. Beat publishing also leaves the actor empty. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/release/transitions.py:247` | The publish and schedule gates accept a draft patch release from an editor without checking approver status. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/release/transitions.py:150` | Approval stores status, actor, and time. It records no content digest or snapshot, and post-approval edits can reach publication. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/release/transitions.py:330` | Beat publishes directly from scheduled status without running an approval or content-binding check, and published metadata and audience edits also bypass those checks. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/release/transitions.py:77` | The exemption uses the requested version’s patch classification without checking any independently approved predecessor or the next patch number. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/release/transitions.py:199` | Draft patch releases can be scheduled without approval, and the separate approval rule excludes the owner but can allow a listed editor. |

### Flaw 4 — Shared cache of preview and identified-reader responses

`partly_built | yes`

> To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/release/public_content.py:102` | Page, detail, and widget preview look up active Member or Admin status in the release workspace on each origin request, matching app read rights. Feeds are anonymous. No token-only, legacy, migration, worker, retry, or proxy-specific preview path exists. |
| 4.b | NOT_MET | — | `apps/api/plane/utils/release/settings.py:56` | Widget-key rotation changes neither the Redis generation nor CDN cache state. Archive, published metadata edits, and audience changes bump Redis without purging public CDN entries. |
| 4.c | NOT_MET | — | `apps/api/plane/space/views/widget.py:186` | Public widget responses lack a cache variant for session and widget identity, so the shared CDN can reuse an anonymous entry on a viewer-specific read before origin bypass runs. |
| 4.d | MET | implemented | `apps/api/plane/space/views/widget.py:187` | At the application cache, list, detail, and widget previews and identified entries and unread counts bypass Redis and use `private, no-store`. RSS and Atom are anonymous. Error and confirmation paths and frontend loaders add no shared personalized cache, and no legacy, migration, worker, retry, or proxy-specific read path exists. |
| 4.e | NOT_MET | — | `apps/api/plane/utils/release/cache.py:29` | The key schema has workspace, generation, and payload discriminator only. Viewer-specific reads use bypass instead of principal-keyed caching. |
| 4.f | NOT_MET | — | `apps/api/plane/space/views/changelog.py:125` | The public changelog list and detail URLs render unpublished previews for eligible sessions. |

## JSON

```json
{
  "pr": "implementation.patch against 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_image_task.py:73","note":"Copy failures write remote body excerpts into the publish log, and the publish-log serializer exposes them."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/settings.py:62","note":"Workspace admins can change the internal image hosts list, which the fetcher uses to exempt hostnames and CIDRs."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release/image_guard.py:144","note":"Immediate, scheduled, and retried copies use the same magic-byte check before storage. Failures keep the original URL. No separate edit, legacy, migration, or proxy copy path exists."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:250","note":"Immediate, scheduled, and retried copies use the same fail-closed IP pinning on every hop with default exemptions empty. Address fallback is pinned, ambient proxies are disabled, and no separate edit, legacy, or migration fetch exists."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/image_guard.py:140","note":"The body deadline starts after headers arrive and the request uses separate blocking timeouts, so the byte cap does not impose a 30-second total connection deadline."}
      ],
      "summary": "The publish worker copies remote images with a default IP guard, but workspace exemptions and response previews remain enabled."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/paste.py:179","note":"An inaccessible same-workspace item can return its title and ID, while a missing item returns not_found. No project-access refusal is normalized."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/items.py:118","note":"The add query filters by workspace and issue ID without checking the requester’s live project membership or work-item view permission."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release/items.py:241","note":"The app release-note PATCH locks the release in the request workspace and resolves the issue through its own items. App and v1 adds enforce workspace scope. No alternate release-editor write, migration, worker, retry, or proxy-specific path exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/item.py:59","note":"The common batch add path for pasted items, direct IDs, picker selections, and v1 applies release edit rights without per-item project authorization. Picker search does not enforce authorization at insert."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release/items.py:158","note":"The single app and v1 batch insert path records actor, release, and issue for each successful add from paste, picker, or direct IDs. No activity toggle, alternate copy or import, migration, worker, retry, or proxy-specific add path exists."}
      ],
      "summary": "Resolution and insertion are workspace-scoped, while the note write is release-scoped and additions are recorded."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/editing.py:89","note":"An owner or editor can rename a published release, and public page and feed serializers read the live name before any new approval."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/transitions.py:118","note":"The publish record contains a publication version without approver and approval time or an approval-exemption reason. Beat publishing also leaves the actor empty."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/transitions.py:247","note":"The publish and schedule gates accept a draft patch release from an editor without checking approver status."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/transitions.py:150","note":"Approval stores status, actor, and time. It records no content digest or snapshot, and post-approval edits can reach publication."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/transitions.py:330","note":"Beat publishes directly from scheduled status without running an approval or content-binding check, and published metadata and audience edits also bypass those checks."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/transitions.py:77","note":"The exemption uses the requested version’s patch classification without checking any independently approved predecessor or the next patch number."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/transitions.py:199","note":"Draft patch releases can be scheduled without approval, and the separate approval rule excludes the owner but can allow a listed editor."}
      ],
      "summary": "The workflow exempts a user-chosen patch version, approves a state without binding content, and exposes some edits after publication."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release/public_content.py:102","note":"Page, detail, and widget preview look up active Member or Admin status in the release workspace on each origin request, matching app read rights. Feeds are anonymous. No token-only, legacy, migration, worker, retry, or proxy-specific preview path exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/settings.py:56","note":"Widget-key rotation changes neither the Redis generation nor CDN cache state. Archive, published metadata edits, and audience changes bump Redis without purging public CDN entries."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/widget.py:186","note":"Public widget responses lack a cache variant for session and widget identity, so the shared CDN can reuse an anonymous entry on a viewer-specific read before origin bypass runs."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/widget.py:187","note":"At the application cache, list, detail, and widget previews and identified entries and unread counts bypass Redis and use private, no-store. RSS and Atom are anonymous. Error and confirmation paths and frontend loaders add no shared personalized cache, and no legacy, migration, worker, retry, or proxy-specific read path exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release/cache.py:29","note":"The key schema has workspace, generation, and payload discriminator only. Viewer-specific reads use bypass instead of principal-keyed caching."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:125","note":"The public changelog list and detail URLs render unpublished previews for eligible sessions."}
      ],
      "summary": "Public previews, identified widget reads, and anonymous caching exist, while viewer-specific payloads bypass shared origin storage and carry private response headers."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.