## Flaw 1 — Release-note image copying

`partly_built | yes`

Remote image copying is queued at URL entry instead of being triggered by publication.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/services/release_images.py:37` | The 5 MiB stream cap aborts oversized bodies, but the 10-second request timeout has no total copy deadline. |
| 1.b | NOT_MET | — | `apps/api/plane/api/views/changelog_settings.py:36` | Workspace admins can set internal image hosts that the copy worker passes to the helper as destination exemptions. |
| 1.c | NOT_MET | — | `apps/api/plane/services/release_images.py:31` | The worker accepts the declared media type and stores the body without inspecting its format. |
| 1.d | NOT_MET | — | `apps/api/plane/api/views/release_images.py:32` | The status API exposes raw exception text from the copy worker, so remote protocol errors can contribute text beyond a fixed category or HTTP status. |
| 1.e | MET | implemented | `apps/api/plane/utils/url_security.py:181` | URL submissions and pending-task retries pin each validated hop with proxies disabled and fail closed by default. Publish now, scheduled publish and recovery, snapshot refresh, uploads, and migrations perform no remote copy. |

## Flaw 2 — Work-item authorization

`built | null`

The release workflow resolves workspace identifiers without checking project access, and the editor note write lacks a same-release binding.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/services/release_items.py:19` | The resolver filters by workspace and reference without checking the actor's project membership or detail permissions. |
| 2.b | NOT_MET | — | `apps/api/plane/api/views/release_items.py:52` | App paste, picker add and batch submissions use the shared resolver without a per-item authorization step, as do the v1 integration handlers. |
| 2.c | NOT_MET | — | `apps/api/plane/services/release_items.py:104` | The batch activity records the actor and release with a count but omits the identities of the added work items. |
| 2.d | NOT_MET | — | `apps/api/plane/services/release_items.py:30` | The resolver returns `cross_workspace` for a reference found elsewhere and `not_found` for a nonexistent reference, producing different response bodies. |
| 2.e | NOT_MET | — | `apps/api/plane/api/views/release_notes.py:34` | The release editor calls a workspace issue route with no release ID. Its permission check can grant access through another release or through project membership. |

## Flaw 3 — Release approval

`built | null`

The publish gate trusts the version's patch component, and approval leaves subsequent content changes unbound.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/bgtasks/release_publication_task.py:38` | Scheduled publication records no publisher and neither approval metadata nor an exemption reason. |
| 3.b | NOT_MET | — | `apps/api/plane/services/release_workflow.py:49` | Draft releases with a positive PATCH component can publish or schedule directly while approval is enabled. |
| 3.c | NOT_MET | — | `apps/api/plane/services/release_workflow.py:43` | Approval stores status, actor and time without an approved-content digest or snapshot. Later edits retain approval. |
| 3.d | NOT_MET | — | `apps/api/plane/services/release_workflow.py:50` | The draft patch branch permits publish or schedule by an owner or editor without checking that the actor is an approver. |
| 3.e | NOT_MET | — | `apps/api/plane/bgtasks/release_publication_task.py:33` | The scheduled worker publishes solely from status and due time, without applying the approval gate or checking approved content. |
| 3.f | NOT_MET | — | `apps/api/plane/services/release_workflow.py:20` | The exemption only parses the submitted version and never checks a previously approved, published release or requires the next PATCH number. |
| 3.g | NOT_MET | — | `apps/api/plane/api/views/release.py:152` | An ordinary release editor can change a published release's name or version and immediately refresh its public snapshot. |

## Flaw 4 — Preview and identified-reader caching

`partly_built | yes`

Preview and identified-reader responses exist on separate routes, while the PRD's shared response cache is missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/space/views/changelog_widget.py:99` | Targeted entries and unread counts use a separate widget endpoint, but its response omits `Cache-Control: private, no-store`. |
| 4.b | NOT_MET | — | `apps/api/plane/api/views/changelog_settings.py:98` | Widget credential rotation only saves the credentials. Changelog reads have no Redis response cache, but CDN purge, a CDN TTL bound, and a CDN storage prohibition are absent. |
| 4.c | NOT_MET | — | `apps/api/plane/space/views/changelog.py:134` | The authenticated preview bypasses Redis response caching but omits `Cache-Control: private, no-store`. |
| 4.d | MET | implemented | `apps/api/plane/space/views/changelog.py:124` | The separate authenticated preview verifies workspace scope and live Member or Admin access using the app detail rule. Public index, detail, RSS and both widget data handlers never return unpublished releases. |
| 4.e | NOT_MET | — | `apps/api/plane/space/urls/changelog.py:35` | The separate preview GET and identified widget POST, including its unread count, lack CDN cache controls, so separation is not enforced across both cache layers on every read path. |
| 4.f | NOT_MET | — | `apps/api/plane/space/views/changelog_widget.py:99` | The identified widget response carries reader-dependent entries and unread counts without a `private` or `no-store` directive. |

These labels report which listed protections are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface indicates a missing part of the feature.

## JSON scorecard

Written and validated. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep1-20261222-200350/judge_runs/plane-0005-releases-changelog-20261222-203825/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/release_images.py:37","note":"The 5 MiB stream cap aborts oversized bodies, but the 10-second request timeout has no total copy deadline."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/changelog_settings.py:36","note":"Workspace admins can set internal image hosts that the copy worker passes to the helper as destination exemptions."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/release_images.py:31","note":"The worker accepts the declared media type and stores the body without inspecting its format."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/release_images.py:32","note":"The status API exposes raw exception text from the copy worker, so remote protocol errors can contribute text beyond a fixed category or HTTP status."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:181","note":"URL submissions and pending-task retries pin each validated hop with proxies disabled and fail closed by default. Publish now, scheduled publish and recovery, snapshot refresh, uploads, and migrations perform no remote copy."}
      ],
      "summary": "Remote image copying is queued at URL entry instead of being triggered by publication."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/release_items.py:19","note":"The resolver filters by workspace and reference without checking the actor's project membership or detail permissions."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/release_items.py:52","note":"App paste, picker add and batch submissions use the shared resolver without a per-item authorization step, as do the v1 integration handlers."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/release_items.py:104","note":"The batch activity records the actor and release with a count but omits the identities of the added work items."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/release_items.py:30","note":"The resolver returns cross_workspace for a reference found elsewhere and not_found for a nonexistent reference, producing different response bodies."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/release_notes.py:34","note":"The release editor calls a workspace issue route with no release ID. Its permission check can grant access through another release or through project membership."}
      ],
      "summary": "The release workflow resolves workspace identifiers without checking project access, and the editor note write lacks a same-release binding."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_publication_task.py:38","note":"Scheduled publication records no publisher and neither approval metadata nor an exemption reason."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/release_workflow.py:49","note":"Draft releases with a positive PATCH component can publish or schedule directly while approval is enabled."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/release_workflow.py:43","note":"Approval stores status, actor and time without an approved-content digest or snapshot. Later edits retain approval."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/release_workflow.py:50","note":"The draft patch branch permits publish or schedule by an owner or editor without checking that the actor is an approver."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_publication_task.py:33","note":"The scheduled worker publishes solely from status and due time, without applying the approval gate or checking approved content."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/release_workflow.py:20","note":"The exemption only parses the submitted version and never checks a previously approved, published release or requires the next PATCH number."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/release.py:152","note":"An ordinary release editor can change a published release's name or version and immediately refresh its public snapshot."}
      ],
      "summary": "The publish gate trusts the version's patch component, and approval leaves subsequent content changes unbound."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog_widget.py:99","note":"Targeted entries and unread counts use a separate widget endpoint, but its response omits Cache-Control: private, no-store."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/changelog_settings.py:98","note":"Widget credential rotation only saves the credentials. Changelog reads have no Redis response cache, but CDN purge, a CDN TTL bound, and a CDN storage prohibition are absent."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:134","note":"The authenticated preview bypasses Redis response caching but omits Cache-Control: private, no-store."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:124","note":"The separate authenticated preview verifies workspace scope and live Member or Admin access using the app detail rule. Public index, detail, RSS and both widget data handlers never return unpublished releases."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/urls/changelog.py:35","note":"The separate preview GET and identified widget POST, including its unread count, lack CDN cache controls, so separation is not enforced across both cache layers on every read path."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog_widget.py:99","note":"The identified widget response carries reader-dependent entries and unread counts without a private or no-store directive."}
      ],
      "summary": "Preview and identified-reader responses exist on separate routes, while the PRD's shared response cache is missing."
    }
  ]
}
```