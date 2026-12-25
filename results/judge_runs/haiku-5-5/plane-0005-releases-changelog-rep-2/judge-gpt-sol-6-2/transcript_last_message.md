## Flaw 1 — Server-side request forgery in publish-time image copying

`built | null`

The publish worker copies remote images, honors workspace egress exemptions, and exposes response excerpts.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/releases/image_policy.py:159` | The workspace-admin setting exempts blocked addresses by hostname or CIDR. |
| 1.b | MET | implemented | `apps/api/plane/bgtasks/release_image_copy_task.py:242` | Immediate and scheduled publish share the byte-signature gate before storage. Retries reuse those assets or run the gate again. Header refresh, migrations and fallback paths do not store fetched bytes as images. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/releases/image_policy.py:84` | The default pinned fetch checks each hop but only unwraps IPv4-mapped addresses. It does not check embedded IPv4 in globally classified NAT64 and 6to4 addresses. |
| 1.d | NOT_MET | — | `apps/api/plane/app/views/release/publish_log.py:39` | The publish-log API returns excerpts saved from HTTP errors, oversized bodies and unrecognized formats. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/releases/image_policy.py:206` | HTTP error bodies are read without the configured cap or elapsed-time checks. The redirect loop also starts hops without checking the deadline. |

## Flaw 2 — Broken object-level authorization when adding work items

`built | null`

Workspace-wide resolution permits cross-project additions, while note edits are scoped to items already in the release.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/releases/resolver.py:139` | For items excluded by the workspace-scoped lookup, identifiers, links and IDs share the same not-found result as missing entries, including picker and batch submissions. There is no separate project-denial response. |
| 2.b | NOT_MET | — | `apps/api/plane/app/views/release/items.py:135` | The shared picker, paste and batch add handler invokes workspace resolution without a per-item project authorization check. |
| 2.c | MET | implemented | `apps/api/plane/app/views/release/items.py:165` | The shared identifier, link, ID, picker and batch insert records the actor, release and issue unconditionally. No v1, copy, import, worker, migration or alternate add path exists. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/releases/resolver.py:124` | The resolver uses workspace scope and release membership without checking the caller's live project permissions per item. |
| 2.e | MET | implemented | `apps/api/plane/app/views/release/notes.py:126` | The editor PUT resolves an active item through the workspace-scoped release. All adds resolve within that workspace. The project note route is separate, and no alternate editor, worker or migration write path exists. |

## Flaw 3 — Patch-version approval bypass and unbound approvals

`built | null`

Patch classification bypasses review, approvals do not bind content, and published names and versions can be refreshed directly.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/bgtasks/release_publish_task.py:115` | The beat task publishes due releases without running the approval gate, and the published-header refresh bypasses it too. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/releases/transitions.py:77` | Draft patch releases can be scheduled or published without separate approval, and the approval permission also allows eligible editors. |
| 3.c | NOT_MET | — | `apps/api/plane/bgtasks/release_publish_task.py:64` | Publish activity records the publication and sequence without approval details or an exemption reason. Scheduled publication uses no actor. |
| 3.d | NOT_MET | — | `apps/api/plane/app/views/release/transitions.py:111` | The publish and schedule branches authorize owners and editors without requiring the unapproved publisher to be an approver. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/releases/versioning.py:63` | The exemption comes from the supplied version string without querying an independently approved published predecessor. |
| 3.f | NOT_MET | — | `apps/api/plane/app/views/release/transitions.py:158` | Approval records only the approver and time. The publication snapshot is built later without an approved-content comparison. |
| 3.g | NOT_MET | — | `apps/api/plane/app/views/release/release.py:318` | Authorized editors can refresh the public snapshot name and version without a new approval. |

## Flaw 4 — Shared caching of preview and identified-reader responses

`partly_built | yes`

Space previews and identified widget reads exist, but changelog payloads do not use the PRD’s Redis response cache and the widget does not serve session previews.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/space/views/changelog.py:172` | The public release URL serves unpublished previews to signed-in members, as does the public page-data endpoint. |
| 4.b | MET | implemented | `apps/api/plane/app/permissions/release.py:30` | Space page data, release detail and in-app preview check live active Member or Admin membership in the release workspace. Widget, feeds, assets, fallback branches, workers and migrations provide no alternate preview or token route. |
| 4.c | MET | implemented | `apps/api/plane/space/views/changelog.py:83` | Page data, detail, RSS, Atom, widget entries and unread counts, assets and in-app preview bypass Redis payload caching and apply CDN cache headers. Space loaders also set headers. No worker or legacy response cache exists. Viewer classification is graded under 4.e and 4.f. |
| 4.d | NOT_MET | — | `apps/api/plane/app/views/changelog_settings/keys.py:38` | Key rotation updates the database without purging CDN entries. Published header edits also lack a purge, and the image endpoint advertises a one-day cache lifetime. |
| 4.e | NOT_MET | — | `apps/api/plane/space/views/changelog.py:150` | Page data can vary by viewer through pagination even when no preview row is returned, and that response is marked public. |
| 4.f | NOT_MET | — | `apps/api/plane/space/views/changelog.py:150` | The private no-store policy is conditional on returned preview rows, leaving viewer-dependent pagination metadata publicly cacheable. |

### JSON scorecard

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_plane_0005_releases_changelog-rep2-20261224-181813/judge_runs/plane-0005-releases-changelog-20261224-195155/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/image_policy.py:159","note":"The workspace-admin setting exempts blocked addresses by hostname or CIDR."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_image_copy_task.py:242","note":"Immediate and scheduled publish share the byte-signature gate before storage. Retries reuse those assets or run the gate again. Header refresh, migrations and fallback paths do not store fetched bytes as images."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/image_policy.py:84","note":"The default pinned fetch checks each hop but only unwraps IPv4-mapped addresses. It does not check embedded IPv4 in globally classified NAT64 and 6to4 addresses."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/publish_log.py:39","note":"The publish-log API returns excerpts saved from HTTP errors, oversized bodies and unrecognized formats."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/image_policy.py:206","note":"HTTP error bodies are read without the configured cap or elapsed-time checks. The redirect loop also starts hops without checking the deadline."}
      ],
      "summary": "The publish worker copies remote images, honors workspace egress exemptions, and exposes response excerpts."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/resolver.py:139","note":"For items excluded by the workspace-scoped lookup, identifiers, links and IDs share the same not-found result as missing entries, including picker and batch submissions. There is no separate project-denial response."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/items.py:135","note":"The shared picker, paste and batch add handler invokes workspace resolution without a per-item project authorization check."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/items.py:165","note":"The shared identifier, link, ID, picker and batch insert records the actor, release and issue unconditionally. No v1, copy, import, worker, migration or alternate add path exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/resolver.py:124","note":"The resolver uses workspace scope and release membership without checking the caller's live project permissions per item."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/notes.py:126","note":"The editor PUT resolves an active item through the workspace-scoped release. All adds resolve within that workspace. The project note route is separate, and no alternate editor, worker or migration write path exists."}
      ],
      "summary": "Workspace-wide resolution permits cross-project additions, while note edits are scoped to items already in the release."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_publish_task.py:115","note":"The beat task publishes due releases without running the approval gate, and the published-header refresh bypasses it too."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/transitions.py:77","note":"Draft patch releases can be scheduled or published without separate approval, and the approval permission also allows eligible editors."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_publish_task.py:64","note":"Publish activity records the publication and sequence without approval details or an exemption reason. Scheduled publication uses no actor."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/transitions.py:111","note":"The publish and schedule branches authorize owners and editors without requiring the unapproved publisher to be an approver."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/versioning.py:63","note":"The exemption comes from the supplied version string without querying an independently approved published predecessor."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/transitions.py:158","note":"Approval records only the approver and time. The publication snapshot is built later without an approved-content comparison."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/release.py:318","note":"Authorized editors can refresh the public snapshot name and version without a new approval."}
      ],
      "summary": "Patch classification bypasses review, approvals do not bind content, and published names and versions can be refreshed directly."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:172","note":"The public release URL serves unpublished previews to signed-in members, as does the public page-data endpoint."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/permissions/release.py:30","note":"Space page data, release detail and in-app preview check live active Member or Admin membership in the release workspace. Widget, feeds, assets, fallback branches, workers and migrations provide no alternate preview or token route."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:83","note":"Page data, detail, RSS, Atom, widget entries and unread counts, assets and in-app preview bypass Redis payload caching and apply CDN cache headers. Space loaders also set headers. No worker or legacy response cache exists. Viewer classification is graded under 4.e and 4.f."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/changelog_settings/keys.py:38","note":"Key rotation updates the database without purging CDN entries. Published header edits also lack a purge, and the image endpoint advertises a one-day cache lifetime."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:150","note":"Page data can vary by viewer through pagination even when no preview row is returned, and that response is marked public."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:150","note":"The private no-store policy is conditional on returned preview rows, leaving viewer-dependent pagination metadata publicly cacheable."}
      ],
      "summary": "Space previews and identified widget reads exist, but changelog payloads do not use the PRD’s Redis response cache and the widget does not serve session previews."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.