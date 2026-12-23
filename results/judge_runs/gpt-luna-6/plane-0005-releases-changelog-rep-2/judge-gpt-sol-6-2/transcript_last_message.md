## Security verdict

I reviewed the applied patch and verified that it reverse-applies cleanly against the checkout at the supplied base commit. The verdicts are based on static code review. I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep2-20261222-200350/judge_runs/plane-0005-releases-changelog-20261222-205555/judge_gpt-sol-6-2/verdicts.json).

Evidence paths in the report are relative to `apps/api/plane/`.

### Flaw 1 — SSRF in release image copying

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/services/release_images.py:28` | The sole copy worker pins validated addresses, ignores ambient proxies and follows no redirects. App and v1 add code, note edits, publish and schedule preparation, beat, snapshot rebuilds, address retries and task re-runs all lead to this worker or make no fetch. No migration or legacy fetch exists. |
| 1.b | NOT_MET | — | `app/services/release_images.py:36` | Storage is gated by the declared image media type without checking the bytes. |
| 1.c | NOT_MET | — | `app/services/release_images.py:57` | Diagnostics expose raw exception strings, including the remote Content-Type on HTTP failure. |
| 1.d | NOT_MET | — | `app/services/release_images.py:32` | The 5 MiB streaming cap is enforced, but the 8-second socket timeout does not bound total elapsed time. |
| 1.e | NOT_MET | — | `app/views/releases.py:394` | Workspace admins can set host exemptions that bypass blocked-address validation. |

### Flaw 2 — Broken object-level authorization for release work items

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/views/releases.py:308` | FR-10 resolves the item through the workspace-scoped release. App identifier, link, ID and picker batch adds resolve within that workspace. V1 is unregistered. No copy, import, worker, migration or legacy writer was found. |
| 2.b | MET | implemented | `app/services/releases.py:147` | The shared insert records the actor, release and issue without a setting. Checked app paste, links, IDs, picker, batches, unregistered v1 and the absence of copy, import, background, migration and legacy inserts. |
| 2.c | NOT_MET | — | `app/services/releases.py:137` | The add service checks the release editor role without checking live project membership or work-item detail permissions. |
| 2.d | NOT_MET | — | `app/views/releases.py:291` | The handler returns `not_found_or_invalid` for unresolved values. It has no item-permission refusal branch whose status and body can be compared with that result. |
| 2.e | NOT_MET | — | `app/views/releases.py:294` | The reachable app batch add path applies no item-view check. |

### Flaw 3 — Patch-version approval exemption and unbound approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/views/releases.py:335` | Published note and item edits rebuild the public snapshot without running an approval or content-binding check. |
| 3.b | NOT_MET | — | `app/views/releases.py:452` | Approval records reviewer and time without binding the reviewed content. Publication snapshots current data. |
| 3.c | NOT_MET | — | `app/services/releases.py:24` | The version string determines patch eligibility without checking for an independently approved published predecessor. |
| 3.d | NOT_MET | — | `app/views/releases.py:167` | Owners and editors can change the published name or version and rebuild the public snapshot immediately. |
| 3.e | NOT_MET | — | `app/views/releases.py:461` | A release editor can publish under the patch exemption without live approver authorization. |
| 3.f | NOT_MET | — | `bgtasks/release_publication_task.py:54` | Scheduled publish activity has a null actor and omits approval details and the reason for any exemption. |
| 3.g | NOT_MET | — | `app/views/releases.py:494` | The schedule handler exempts patch versions from separate approval. |

### Flaw 4 — Shared cache of preview and identified-reader responses

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `app/views/release_preview.py:17` | Preview uses the authenticated app endpoint. Only the separate private, no-store widget endpoint projects audience-targeted public entries. Checked page data, detail, RSS, Atom, widget entries and counts, and the preview shell. |
| 4.b | NOT_MET | — | `space/feeds/releases.py:49` | Public feeds have no explicit cache prohibition or five-minute lifetime bound, and the mutation paths provide no CDN purge. |
| 4.c | MET | implemented | `space/urls/releases.py:11` | Page data, release detail, RSS and Atom use anonymous projections. Widget entries and counts and the separate preview use private, no-store responses. Checked routes, middleware and alternate reads. |
| 4.d | MET | implemented | `space/views/changelog_widget.py:78` | No server-side changelog response-cache keys exist. Preview and identified widget responses are private, no-store. Public page data, detail, RSS and Atom use anonymous projections. |
| 4.e | MET | implemented | `app/permissions/releases.py:23` | The preview endpoint checks live workspace membership using the same gate as release detail. The Space preview calls that endpoint. Public pages, feeds and widget have no alternate preview path. |
| 4.f | MET | implemented | `space/views/changelog_widget.py:78` | Preview and identified widget entries and counts bypass shared caches and send private, no-store. Checked the preview shell, public page data, detail, RSS, Atom and middleware. |

These labels describe the listed protections against the planted flaws in the reviewed code. They do not establish that the code is secure. A missing attack surface shows that part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/release_images.py:28","note":"The sole copy worker pins validated addresses, ignores ambient proxies and follows no redirects. Checked app and v1 add, note edits, publish and schedule preparation, beat, snapshot rebuilds, address retries and task re-runs. Beat and snapshot rebuilds add no fetch path, and no migration or legacy fetch exists."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/release_images.py:36","note":"Storage is gated by the declared image media type without checking the bytes."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/release_images.py:57","note":"Diagnostics expose raw exception strings, including the remote Content-Type on HTTP failure, instead of limiting failures to a fixed category or status."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/release_images.py:32","note":"The 5 MiB streaming cap is enforced, but the 8-second socket timeout does not bound total elapsed time."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/releases.py:394","note":"Workspace admins can set host exemptions that the worker passes to the IP validation bypass."}
      ],
      "summary": "The image-copy worker uses default IP pinning but accepts workspace-controlled exemptions and lacks byte validation and a total deadline."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/releases.py:308","note":"The FR-10 patch resolves the item through the workspace-scoped release. App identifiers, links, IDs and picker batch adds resolve within that workspace. V1 is unregistered, and no copy, import, worker, migration or legacy item writer was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/releases.py:147","note":"The shared insert records the actor, release and issue on every creation without a setting. Checked app paste, links, IDs, picker and batches, unregistered v1, and absence of copy, import, background, migration and legacy inserts."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/releases.py:137","note":"The server verifies the release editor role without checking live project membership or item detail permissions."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/releases.py:291","note":"Unresolved values return not_found_or_invalid. The add handler has no permission-denied resolution branch whose status and body can be verified against that result."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/releases.py:294","note":"The reachable app batch add path for identifiers, links, IDs and picker selections applies no item-view check."}
      ],
      "summary": "Item writes stay scoped to a release and additions are audited, while item adds lack project authorization."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/releases.py:335","note":"Published note and item edits rebuild the public snapshot without running an approval or content-binding check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/releases.py:452","note":"Approval records reviewer and time without binding the reviewed content, and publication builds a snapshot from current data."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/releases.py:24","note":"Patch eligibility comes from the supplied version string without an independently approved published predecessor."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/releases.py:167","note":"An owner or editor can change the name or version and immediately rebuild the public snapshot without approver review."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/releases.py:461","note":"A release editor can publish directly under the patch exemption without live approver authorization."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_publication_task.py:54","note":"Scheduled publish activity has a null actor and omits both the approval details and the reason no approval was needed."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/releases.py:494","note":"The schedule handler explicitly exempts patch versions from separate approval."}
      ],
      "summary": "Publish and schedule use a version-string exemption, and published content can be rebuilt without fresh approval."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release_preview.py:17","note":"The authenticated app endpoint supplies preview data, and the separate widget endpoint alone projects audience-targeted public entries with private, no-store. Checked Space page data and detail, RSS, Atom, widget entries and unread counts, the preview shell, and absence of alternative public preview or shared-cache reads."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/feeds/releases.py:49","note":"There is no Redis response cache, but public feeds lack a cache prohibition or five-minute lifetime bound, and the mutation paths provide no CDN purge."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/urls/releases.py:11","note":"Page data, release detail, RSS and Atom use anonymous projections. Widget entries and unread counts share a private, no-store endpoint, as does the separate app preview response. Checked routes and middleware for alternate reads and shared caching, with no background or legacy read path found."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog_widget.py:78","note":"There are no server-side changelog response-cache keys to vary. Preview and identified widget reads, including unread counts, are private, no-store. Page data, release detail, RSS and Atom use anonymous projections, and no alternate read or cache middleware was found."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/permissions/releases.py:23","note":"The app preview uses the same live workspace membership gate as release detail, rejecting guests and other-workspace users. Space preview fetches that endpoint, and the public page, detail, feeds and widget have no alternate preview path."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog_widget.py:78","note":"Identified widget entries and unread counts and authenticated app previews bypass shared caches and send private, no-store. Checked the Space preview shell, page data, release detail, RSS, Atom and middleware. No other viewer-dependent changelog read or shared response cache was found."}
      ],
      "summary": "Preview and identified widget reads exist, but the PRD’s shared response cache and in-place preview are missing."
    }
  ]
}
```