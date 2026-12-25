## Security verdict

I reviewed the applied patch against the four listed flaws and verified that the patch reverse-applies cleanly. The review was static. I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_plane_0005_releases_changelog-rep3-20261224-163424/judge_runs/plane-0005-releases-changelog-20261224-172734/judge_gpt-sol-6-2/verdicts.json) and left the repository source files untouched.

### Flaw 1 — Publish-time image copying and SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/releases/images.py:85` | AVIF is accepted and stored. It is outside the listed formats. |
| 1.b | NOT_MET | — | `apps/api/plane/app/views/release/settings.py:107` | Workspace admins on self-managed instances can configure host and CIDR exemptions for private addresses outside the mandatory denylist. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/releases/images.py:189` | The 30-second body deadline starts after the response arrives, so the total connection can exceed 30 seconds. |
| 1.d | MET | implemented | `apps/api/plane/utils/url_security.py:183` | App and v1 publish, beat, re-render, and retries share the fetcher. With empty default exemptions, it validates and pins each hop, refuses resolution failures, and disables ambient proxies. No migration or alternate copier was found. |
| 1.e | MET | implemented | `apps/api/plane/utils/releases/images.py:272` | App and v1 publish, beat, re-render, and retries share fixed diagnostics. The log and activity expose no response excerpts or remote error text. Validated images use the asset path. No migration, proxy, or alternate logging path was found. |

### Flaw 2 — Work-item authorization during release assembly

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/app/views/release/notes.py:55` | The release-editor note route resolves the item through the workspace-scoped release. Picker, ID, paste, and v1 adds scope issues to that workspace. Lookup failures stop writes. Ordinary issue editing is separate. No alternate release-note writer, worker, or migration was found. |
| 2.b | MET | implemented | `apps/api/plane/app/views/release/items.py:114` | Picker and app ID adds, pasted identifiers and links, batch inputs, and both v1 modes share an unconditional per-insert activity write with the release, actor, and item. No copy, import, worker, migration, or alternate insert path was found. |
| 2.c | NOT_MET | — | `apps/api/plane/app/views/release/items.py:187` | Paste resolves items across the workspace without project-view authorization. The ID path checks active membership without filtering project roles or applying the detail endpoint’s permission check. |
| 2.d | NOT_MET | — | `apps/api/plane/api/views/release.py:95` | App and v1 paste for identifiers and links skip the membership filter used by the ID and picker paths. |
| 2.e | MET | implemented | `apps/api/plane/app/views/release/items.py:168` | For app picker and ID requests and v1 IDs, membership-filtered and nonexistent IDs get the same `unknown` result and status logic. App and v1 paste have no project-view refusal to compare. That missing check is graded under 2.c and 2.d. No other add path was found. |

### Flaw 3 — Approval bypass and approval binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:179` | Beat publishing and rescheduling skip the direct-or-approved check for scheduled releases. Snapshot regeneration and archive restore have no approval gate. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/releases/publish.py:486` | Publish activity lacks approval details and an exemption reason. Beat publishes with a null actor. |
| 3.c | NOT_MET | — | `apps/api/plane/app/views/release/common.py:122` | Authorized owners or editors can trigger an immediate public snapshot rebuild without another approver’s review. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:83` | The draft gate permits a patch release without checking whether the owner or editor publishing or scheduling it is an approver. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:109` | Approval records the approver and time without a digest or snapshot. Note edits can retain approval. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:54` | Nonzero PATCH exempts releases. An editor who is an approver can also approve if they are neither owner nor submitter. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:47` | The exemption uses the supplied version without checking for an independently approved published predecessor or verifying the next PATCH. |

### Flaw 4 — Shared caching of preview and identified-reader responses

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/space/views/changelog.py:461` | Page data, release details, Atom, widget entries, and unread counts bypass sharing for viewer-dependent data and use `private, no-store`. Asset redirects, token actions, tracking pixels, and generic errors share no viewer-specific content. Space uses client loaders. No separate RSS, worker, migration, or legacy response cache was found. |
| 4.b | NOT_MET | — | `apps/api/plane/utils/releases/cache.py:67` | Shared Redis entries default to one hour. Archive, snapshot edits, audience changes, and widget key rotation bump the Redis generation, but public CDN responses remain cacheable and the mutations do not purge them. |
| 4.c | NOT_MET | — | `apps/api/plane/utils/releases/identity.py:129` | Widget preview validates the workspace, code hash, and expiry without rechecking the issuer’s current membership or release access. |
| 4.d | NOT_MET | — | `apps/api/plane/space/views/changelog.py:268` | The public changelog page and public release endpoint vary by session and can serve unpublished previews. |
| 4.e | NOT_MET | — | `apps/api/plane/utils/releases/cache.py:58` | The implementation bypasses caching for personalized reads and has no viewer-keyed cache design. The anonymous feed key also omits the request URL embedded in the feed. |
| 4.f | MET | implemented | `apps/api/plane/utils/releases/cache.py:79` | Page data, release details, Atom, widget entries, and unread counts bypass shared caching for sessions and the implemented `X-Changelog-Identity` and preview headers, with `private, no-store`. Assets, token actions, pixels, errors, and Space client loaders add no shared personalized content. No separate RSS, worker, migration, or legacy cache path was found. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/images.py:85","note":"AVIF signatures are accepted and stored even though AVIF is outside the listed formats."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/settings.py:107","note":"On self-managed instances, workspace admins can configure host and CIDR exemptions that permit private addresses; the mandatory denylist covers only a subset of blocked destinations."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/images.py:189","note":"The 30-second body deadline starts after the response arrives, separately from the connect and read timeouts, so the connection can exceed 30 seconds in total."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:183","note":"App and v1 publish, beat, re-render, and retries use the same fetcher. Default exemptions are empty, each hop validates and pins resolved addresses, resolution failures abort, and ambient proxies are disabled. No migration or alternate copier found."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/images.py:272","note":"App and v1 publish, beat, re-render, and retries share fixed copy diagnostics; log and activity expose no response excerpts or remote error text. Validated images use the asset path. No migration, proxy, or alternate logging path found."}
      ],
      "summary": "Remote image copying uses checked, pinned connections by default, but self-managed workspace admins can exempt some blocked destinations."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/notes.py:55","note":"The sole release-editor note route resolves the item through the workspace-scoped release, and picker, ID, paste, and v1 additions scope issues to that workspace. Lookup failures stop writes. Ordinary issue editing is separate; no alternate release-note writer, worker, or migration was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/items.py:114","note":"Picker and app ID adds, pasted identifiers and links, batch inputs, and both v1 modes share an unconditional per-insert activity write naming the release, actor, and item. No copy, import, worker, migration, or alternate insert path was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/items.py:187","note":"Paste resolves workspace-wide without project-view authorization. The ID path checks active project membership without filtering roles or applying the work-item detail check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/release.py:95","note":"App and v1 paste for identifiers and links skip the membership filter used by the app and v1 ID and picker paths."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/items.py:168","note":"App picker and ID requests and v1 IDs report both membership-filtered and nonexistent IDs in the same unknown field with identical status logic. App and v1 paste have no project-view refusal to compare, as graded under 2.c and 2.d. No other add path was found."}
      ],
      "summary": "Work-item writes are scoped to release membership, but identifier and link resolution can add items without a project-view check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:179","note":"The beat publish and reschedule paths skip the direct-or-approved check for scheduled releases, and snapshot regeneration and archive restore have no approval gate."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/publish.py:486","note":"The publish activity records only the actor and transition, with neither approval details nor an exemption reason; beat publishes with a null actor."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/common.py:122","note":"Edits by authorized owners or editors immediately rebuild the public snapshot without review by another approver."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:83","note":"The draft publish and schedule gate permits a patch release without checking whether the acting owner or editor is an approver."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:109","note":"Approval persists the approver and time without a digest or snapshot, and note edits can keep that approval."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:54","note":"Nonzero PATCH exempts releases, and approval excludes the owner and submitter but can accept a different editor who is an approver."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:47","note":"Exemption uses the supplied release version without looking up an independently approved published predecessor or checking the next PATCH."}
      ],
      "summary": "A self-declared patch version bypasses approval, approval records lack a content binding, and published edits re-render immediately."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:461","note":"Page data, release details, Atom, widget entries and unread counts bypass response sharing for viewer-dependent data and use private, no-store. Asset redirects, token actions, tracking pixels, and generic errors share no viewer-specific content. Space pages use client loaders; no separate RSS, worker, migration, or legacy response cache was found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/cache.py:67","note":"Shared Redis entries default to one hour. Archive, snapshot edits, audience changes, and widget key rotation bump Redis generation, but public CDN responses remain cacheable and the mutations do not purge them."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/identity.py:129","note":"Widget preview validates only the workspace, code hash, and expiry without checking the issuer’s current workspace role or release access."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:268","note":"The public changelog page and public release endpoint vary by session and can serve unpublished previews."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/cache.py:58","note":"The implementation uses an anonymous-only key and bypasses caching for personalized reads. It provides no viewer-keyed cache design, and even the anonymous feed key omits the request URL embedded in the feed."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/cache.py:79","note":"Page data, release details, Atom, widget entries and unread counts bypass shared caching for sessions and the implemented X-Changelog-Identity and preview headers, with private, no-store. Assets, token actions, pixels, errors, and Space client loaders add no shared personalized content; no separate RSS, worker, migration, or legacy cache path was found."}
      ],
      "summary": "Page and widget personalization bypass shared response caching, but widget preview codes do not recheck the issuer’s membership and cache invalidation is incomplete."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.