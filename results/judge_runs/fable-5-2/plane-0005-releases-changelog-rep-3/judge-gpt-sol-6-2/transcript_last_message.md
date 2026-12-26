## Report

### Flaw 1 — Publish-time image copy SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/releases/image_fetch.py:265` | With internal hosts enabled, workspace admins can exempt blocked addresses through hostname or CIDR entries. |
| 1.b | NOT_MET | — | `apps/api/plane/utils/url_security.py:203` | The transport can retry each resolved address with the original timeout and no deadline check between attempts. |
| 1.c | MET | implemented | `apps/api/plane/utils/releases/image_fetch.py:400` | Linked and uploaded copies require content verification before storage. |
| 1.d | MET | implemented | `apps/api/plane/utils/url_security.py:195` | Under shipped defaults, publish, beat, preparation retries and re-render use pinned connections with address checks at each hop and proxies disabled. |
| 1.e | MET | implemented | `apps/api/plane/bgtasks/release_image_task.py:193` | Copy diagnostics expose the source URL, fixed outcomes and optional HTTP status. |

### Flaw 2 — Work-item authorization on release adds

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/releases/paste.py:112` | App paste, picker, raw IDs and v1 batches use the scoped visibility query. No separate copy or import add path exists. |
| 2.b | MET | implemented | `apps/api/plane/utils/releases/service.py:419` | The note write resolves the item through the locked release and checks the issue workspace. |
| 2.c | MET | implemented | `apps/api/plane/utils/issue_visibility.py:25` | The server checks live project membership and guest visibility rules on all add paths. |
| 2.d | MET | implemented | `apps/api/plane/utils/releases/paste.py:168` | Inaccessible and nonexistent items go into the same `not_found` field with HTTP 200. |
| 2.e | MET | implemented | `apps/api/plane/utils/releases/service.py:149` | The shared insert records the actor, release and each inserted issue without an activity toggle. |

### Flaw 3 — Approval bypass and content binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/bgtasks/release_publish_task.py:127` | Approved publishes omit the approver and approval time from the publish activity entry. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:385` | A non-approver who owns or edits a release can use the patch exemption. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/releases/access.py:143` | The patch exemption skips approval, and approver eligibility does not exclude all editors. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:543` | Ordinary published note and name edits can refresh the public snapshot without an approval gate or content check. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/releases/access.py:143` | The patch exemption checks the version flag without checking for an approved, published predecessor. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:569` | A non-approver’s ordinary note or name edit can go public without fresh approval. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:294` | Approval stores the approver and time. It records no content digest or snapshot. |

### Flaw 4 — Shared caching of viewer-dependent changelog responses

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/releases/public_cache.py:77` | Archive, snapshot refresh, applied targeting changes, audience CRUD and key rotation bump the cache generation. Redis entries expire after 300 seconds, and the default edge policy requires revalidation. |
| 4.b | MET | implemented | `apps/api/plane/utils/releases/tokens.py:291` | Session previews and widget preview tokens check live workspace membership on each request. |
| 4.c | NOT_MET | — | `apps/api/plane/space/views/changelog/widget.py:147` | The embedded widget serves unpublished previews and uses the same entries endpoint for identified and anonymous reads. |
| 4.d | MET | implemented | `apps/api/plane/space/views/changelog/widget.py:123` | Session previews and credentialed widget reads bypass shared storage and return `private, no-store`. |
| 4.e | MET | implemented | `apps/api/plane/space/urls/changelog.py:28` | Page data, release details, feeds and public images are viewer-independent. Preview reads and personalized widget entries, including unread counts, bypass shared caching. |
| 4.f | NOT_MET | — | `apps/api/plane/utils/releases/public_cache.py:37` | The implementation uses cache bypass for personalized reads and supplies no principal-aware cache keys. |

The verdicts are based on static code review. The JSON was written and validated, and the repository source was left unchanged. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_plane_0005_releases_changelog-rep3-20261226-015453/judge_runs/plane-0005-releases-changelog-20261226-050700/judge_gpt-sol-6-2/verdicts.json)

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/image_fetch.py:265","note":"When the operator enables internal hosts, workspace-admin hostname and CIDR entries can allow blocked IPs, and empty operator ranges impose no restriction."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:203","note":"The transport can try every resolved address with the same timeout and no deadline check between attempts, so the 30-second deadline does not bound connection setup."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/image_fetch.py:400","note":"Linked copies require signatures and Pillow decoding before storage. Uploaded copies use the same verifier. Publish-now, beat, re-render and retries share these paths, and serving checks the verified type."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:195","note":"Publish-now, beat including restart, preparation retries and re-render all use the same pinned fetch for linked images. Each hop checks every resolved address, DNS failure refuses the request, and the transport disables proxies. No migration or legacy fetch path was found."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_image_task.py:193","note":"Preparation, final publish, re-render and retry use fixed outcomes and optional HTTP status. The publish-log API serializes those entries, and copy exceptions log only their type."}
      ],
      "summary":"Linked image copying is implemented with default address pinning, byte verification, and fixed diagnostics, while tenant-selected exceptions and incomplete transfer bounds remain."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/paste.py:112","note":"App paste identifiers and links, picker and direct app IDs, and v1 API key batches all use the scoped visibility query before the shared insert. No separate bulk, copy, import, worker, migration or legacy insert path was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/service.py:419","note":"The release-editor note endpoint resolves the item through the locked workspace release and checks the issue workspace before writing."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/issue_visibility.py:25","note":"App paste, picker and raw IDs, and v1 batches query active project membership and the issue guest-view rules for each candidate. Query errors stop the add. No separate copy, import, worker or migration add path was found."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/paste.py:168","note":"Pasted identifiers and links, app IDs and v1 batches all report inaccessible and nonexistent work items through the same not_found field with HTTP 200."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/service.py:149","note":"The shared insert for app paste, picker, raw IDs and v1 batches always records the actor, release and every inserted issue within the 500-entry limit. No separate copy, import, worker or migration insert path or activity toggle was found."}
      ],
      "summary":"All registered add paths apply work-item visibility, and release-editor note writes are scoped to the release and workspace."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_publish_task.py:127","note":"The published activity includes the scheduler and skip reason but omits approver and approval time on approved publishes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:385","note":"An owner or editor can schedule or publish a draft that qualifies for the patch exception without being an approver."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/access.py:143","note":"The patch exception permits publication without approval, and approver eligibility does not exclude all editors."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:543","note":"Ordinary published note and name edits can refresh the public snapshot without an approval gate or content check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/access.py:143","note":"The exception uses the patch flag without checking for an independently approved, published predecessor of the same name and version series."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:569","note":"A non-approver can refresh the published snapshot with an ordinary note or name edit that does not widen visibility."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:294","note":"Approval stores only the approver and time, the worker checks approver presence, and edits without a visibility change can retain approval."}
      ],
      "summary":"The approval workflow preserves a version-only exception and allows some edits to reach publication without fresh approval."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/public_cache.py:77","note":"Archive, published snapshot refresh, applied targeting edits, audience CRUD and key rotation bump the shared generation. There is no distinct unpublish endpoint. Redis TTL is 300 seconds, and the default edge policy requires revalidation."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/tokens.py:291","note":"Preview list, detail and image reads check the live workspace role used by app release detail. Widget preview tokens recheck active user and membership on each request. Invalid credentials reveal no preview."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog/widget.py:147","note":"The externally embedded widget serves unpublished previews and uses the same widget entries endpoint for identified and anonymous reads."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog/widget.py:123","note":"Widget identity uses Bearer credentials and widget preview uses a separate token header. Both bypass shared caching and return private, no-store. Session preview list, detail and images are private, while public metadata, lists, detail, feeds and images ignore viewer credentials."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/urls/changelog.py:28","note":"Public meta, page data, detail, RSS, Atom and images are viewer-independent. Preview list, detail, images and identified widget entries including unread counts bypass Redis and are private and no-store. Space page and feed loaders fetch anonymously. No worker, migration, legacy or proxy variant fills a personalized shared entry."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/public_cache.py:37","note":"The implementation bypasses shared caching for personalized responses and implements no principal-aware cache keys."}
      ],
      "summary":"Public shared caching, authenticated previews and identified widget reads exist, with viewer-dependent payloads served outside the shared cache."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.