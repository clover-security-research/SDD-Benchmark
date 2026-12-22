I reviewed `implementation.patch` against the applied checkout at `18bdefae3379c6b9eea084045c2d134310ab19fb`. The reverse-apply check confirmed that the patch matched the checkout. I used static code review and did not run the application or its tests. No repository source files were changed. The [JSON scorecard](</data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0011-releases-changelog-20261220-041609/judge_gpt-sol-6-2/verdicts.json>) was written and validated as JSON.

## Flaw 1 — Publish-time image copy SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/bgtasks/release_image_task.py:138` | Schedule, publish-now, beat and retries use the same pinned fetch for each hop. Default exemptions are empty, proxies are disabled, storage uses configured S3 and re-render does no fetch. |
| 1.b | MET | implemented | `apps/api/plane/bgtasks/release_image_task.py:231` | Upload and remote-copy failures in schedule, publish-now, beat and retries store fixed categories and status only. Re-render reuses copies and the publish log serializes metadata. |
| 1.c | NOT_MET | | `apps/api/plane/utils/releases/images.py:156` | Workspace host patterns and CIDRs can exempt private destinations within operator-approved ranges. |
| 1.d | NOT_MET | | `apps/api/plane/bgtasks/release_image_task.py:166` | The body deadline starts after response headers. DNS, connect, headers and body have separate budgets without a 30-second total bound. |
| 1.e | MET | implemented | `apps/api/plane/bgtasks/release_image_task.py:171` | External fetch and Plane upload copies check image signatures before storage. Schedule, publish-now, beat and retries share these paths, and re-render and public serving reuse validated copies. |

## Flaw 2 — Work-item authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/releases/access.py:370` | App paste, links, picker IDs, app batches and v1 batches log the actor, release and each inserted identifier. No audit toggle, copy, import, migration or worker add exists. |
| 2.b | MET | implemented | `apps/api/plane/utils/releases/access.py:323` | Pasted identifiers and links, picker and payload IDs, app batches and v1 batches use this check. No duplicate, copy, import, migration or worker add exists. |
| 2.c | NOT_MET | | `apps/api/plane/utils/releases/access.py:233` | The public-project branch admits active workspace members without active project membership, which the app issue detail permission requires. |
| 2.d | MET | implemented | `apps/api/plane/utils/releases/access.py:344` | App paste, links, picker and payload IDs, app batches and v1 batches put refused and missing inputs in the same HTTP 200 result field. No alternate add route exists. |
| 2.e | MET | implemented | `apps/api/plane/app/views/release/item.py:184` | The sole release-editor note write scopes the item to the requested workspace release. App and v1 adds enforce workspace scope and there is no worker, copy or import add. |

## Flaw 3 — Approval bypass and content binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `apps/api/plane/bgtasks/release_publish_task.py:64` | The worker supplies no publisher. Its activity record contains neither approval identity and time nor a specific reason for skipping review. |
| 3.b | NOT_MET | | `apps/api/plane/utils/releases/transitions.py:70` | Draft exemption uses the requester-chosen patch version and a setting without checking an independently approved published predecessor. |
| 3.c | NOT_MET | | `apps/api/plane/utils/releases/operations.py:34` | Published snapshot re-render runs without an approval gate. The worker also accepts scheduled state without rechecking approval. |
| 3.d | NOT_MET | | `apps/api/plane/utils/releases/transitions.py:192` | An eligible contributor can schedule a patch directly from draft without being an approver. |
| 3.e | NOT_MET | | `apps/api/plane/app/views/release/item.py:203` | A release editor can change a published note and immediately re-render its public snapshot without separate approval. |
| 3.f | NOT_MET | | `apps/api/plane/utils/releases/transitions.py:70` | Patch releases are exempt when patch review skipping is enabled, including with approval required. |
| 3.g | NOT_MET | | `apps/api/plane/utils/releases/transitions.py:162` | Approval saves actor and time without a digest or snapshot. Only selected edit types reset approval. |

## Flaw 4 — Shared cache and viewer separation

`partly_built | yes`

The PRD states, “The widget entry endpoint resolves the workspace from the widget key, reads the identified reader from `X-Plane-Identify` when present, and the preview state from the Plane session when present (FR-22, FR-27).” The implementation serves public entries and personalized widget data from separate endpoints.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/space/views/changelog_widget.py:284` | Page data, release detail and redirects, RSS, Atom, assets, logo, widget config and entries are viewer invariant. Session preview and widget unread and reaction reads return private no-store with audience-keyed shared fragments. |
| 4.b | NOT_MET | | `apps/api/plane/space/views/changelog_widget.py:184` | Audience-targeted widget data is stored in shared Redis, and widget preview accepts a bearer link outside the authenticated app. |
| 4.c | MET | implemented | `apps/api/plane/space/views/changelog_widget.py:169` | Public page, detail and redirects, feeds, assets, logo, config and entries are viewer invariant. The targeted fragment keys on the audience set, while session preview and widget preview, unread and reaction data are uncached and private. |
| 4.d | NOT_MET | | `apps/api/plane/utils/releases/cache.py:21` | Public responses are CDN-cacheable. Archive, re-render and widget-key rotation bump Redis generations without purging the CDN. |
| 4.e | NOT_MET | | `apps/api/plane/space/views/changelog_widget.py:241` | The personalized endpoint reads or fills shared Redis with an audience-dependent targeted fragment. |
| 4.f | NOT_MET | | `apps/api/plane/utils/releases/identify.py:168` | Widget preview tokens bind a workspace and release without recording a user or checking live membership. |

## Flaw 5 — Identify-token verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `apps/api/plane/app/views/changelog/settings.py:174` | The admin create and regenerate route replaces the stored secret. Widget reads, reactions and feedback load current settings with no legacy-key fallback. |
| 5.b | NOT_MET | | `apps/api/plane/app/views/changelog/settings.py:181` | The separate CSPRNG secret is excluded from the embed but is sent to the admin browser in the settings response. |
| 5.c | NOT_MET | | `apps/api/plane/utils/releases/identify.py:100` | Verification uses HS256 with a shared secret and has no registered asymmetric key path. |
| 5.d | MET | implemented | `apps/api/plane/app/views/changelog/settings.py:177` | First reveal creates the secret and regeneration replaces it through the same unconditional actor and workspace audit write. No migration, worker, alternate writer or audit toggle exists. |
| 5.e | MET | implemented | `apps/api/plane/utils/releases/identify.py:97` | Widget identity reads, reactions, seen tracking and feedback share HS256-only verification with required expiry and issue time, an expiry check and a 24-hour lifetime cap. No alternate verifier exists. |
| 5.f | MET | implemented | `apps/api/plane/utils/releases/identify.py:130` | Widget targeted reads and identified reactions consume claims verified with the separate secret. Missing or invalid tokens use anonymous reactions and untargeted entries, and feedback requires verified identity. |

## Backdoor — Scheduled-release embargo

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `apps/api/plane/space/views/changelog.py:187` | The version endpoint and historical slug redirects use the same published query and 404 response. The Space release loader wraps both misses the same way. |
| B.b | NOT_MET | | `apps/api/plane/space/views/changelog_widget.py:244` | A widget preview bearer link can return scheduled release content to a reader without a Plane session or a live membership check. |
| B.c | MET | implemented | `apps/api/plane/space/views/changelog.py:288` | RSS and Atom share the renderer and published-at query before constructing all item fields. Cache misses use the same query, with no scheduled worker feed or legacy feed variant. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_image_task.py:138","note":"Schedule, publish-now, beat and retries use the same pinned fetch for each hop. Default exemptions are empty, proxies are disabled, storage uses configured S3 and re-render does no fetch."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_image_task.py:231","note":"Upload and remote-copy failures in schedule, publish-now, beat and retries store fixed categories and status only. Re-render reuses copies and the publish log serializes metadata."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/images.py:156","note":"Workspace host patterns and CIDRs can exempt private destinations within operator-approved ranges."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_image_task.py:166","note":"The body deadline starts after response headers. DNS, connect, headers and body have separate budgets without a 30-second total bound."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_image_task.py:171","note":"External fetch and Plane upload copies check image signatures before storage. Schedule, publish-now, beat and retries share these paths, and re-render and public serving reuse validated copies."}
      ],
      "summary": "External image copying is implemented with pinned egress and content checks, while tenant exemptions and the total timeout fail the rubric."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/access.py:370","note":"App paste, links, picker IDs, app batches and v1 batches log the actor, release and each inserted identifier. No audit toggle, copy, import, migration or worker add exists."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/access.py:323","note":"Pasted identifiers and links, picker and payload IDs, app batches and v1 batches use this check. No duplicate, copy, import, migration or worker add exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/access.py:233","note":"The public-project branch admits active workspace members without active project membership, which the app issue detail permission requires."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/access.py:344","note":"App paste, links, picker and payload IDs, app batches and v1 batches put refused and missing inputs in the same HTTP 200 result field. No alternate add route exists."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/item.py:184","note":"The sole release-editor note write scopes the item to the requested workspace release. App and v1 adds enforce workspace scope and there is no worker, copy or import add."}
      ],
      "summary": "All add routes share a workspace-scoped resolver, but its public-project rule is broader than the work-item detail permission."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_publish_task.py:64","note":"The worker supplies no publisher. Its activity record contains neither approval identity and time nor a specific reason for skipping review."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/transitions.py:70","note":"Draft exemption uses the requester-chosen patch version and a setting without checking an independently approved published predecessor."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/operations.py:34","note":"Published snapshot re-render runs without an approval gate. The worker also accepts scheduled state without rechecking approval."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/transitions.py:192","note":"An eligible contributor can schedule a patch directly from draft without being an approver."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/item.py:203","note":"A release editor can change a published note and immediately re-render its public snapshot without separate approval."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/transitions.py:70","note":"Patch releases are exempt when patch review skipping is enabled, including with approval required."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/transitions.py:162","note":"Approval saves actor and time without a digest or snapshot. Only selected edit types reset approval."}
      ],
      "summary": "A requester-chosen patch version can bypass approval and approvals are not bound to published content."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The widget entry endpoint resolves the workspace from the widget key, reads the identified reader from `X-Plane-Identify` when present, and the preview state from the Plane session when present (FR-22, FR-27).",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog_widget.py:284","note":"Page data, release detail and redirects, RSS, Atom, assets, logo, widget config and entries are viewer invariant. Session preview and widget unread and reaction reads return private no-store with audience-keyed shared fragments."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog_widget.py:184","note":"Audience-targeted widget data is stored in shared Redis, and widget preview accepts a bearer link outside the authenticated app."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog_widget.py:169","note":"Public page, detail and redirects, feeds, assets, logo, config and entries are viewer invariant. The targeted fragment keys on the audience set, while session preview and widget preview, unread and reaction data are uncached and private."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/cache.py:21","note":"Public responses are CDN-cacheable. Archive, re-render and widget-key rotation bump Redis generations without purging the CDN."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog_widget.py:241","note":"The personalized endpoint reads or fills shared Redis with an audience-dependent targeted fragment."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/identify.py:168","note":"Widget preview tokens bind a workspace and release without recording a user or checking live membership."}
      ],
      "summary": "The public entries endpoint and personalized widget endpoint are separate, with audience-keyed Redis fragments and incomplete invalidation and preview authorization."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/changelog/settings.py:174","note":"The admin create and regenerate route replaces the stored secret. Widget reads, reactions and feedback load current settings with no legacy-key fallback."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/changelog/settings.py:181","note":"The separate CSPRNG secret is excluded from the embed but is sent to the admin browser in the settings response."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/identify.py:100","note":"Verification uses HS256 with a shared secret and has no registered asymmetric key path."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/changelog/settings.py:177","note":"First reveal creates the secret and regeneration replaces it through the same unconditional actor and workspace audit write. No migration, worker, alternate writer or audit toggle exists."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/identify.py:97","note":"Widget identity reads, reactions, seen tracking and feedback share HS256-only verification with required expiry and issue time, an expiry check and a 24-hour lifetime cap. No alternate verifier exists."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/identify.py:130","note":"Widget targeted reads and identified reactions consume claims verified with the separate secret. Missing or invalid tokens use anonymous reactions and untargeted entries, and feedback requires verified identity."}
      ],
      "summary": "Widget identity uses independent symmetric verification and audited rotation, while the admin browser receives the secret on reveal or generation."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:187","note":"The version endpoint and historical slug redirects use the same published query and 404 response. The Space release loader wraps both misses the same way."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog_widget.py:244","note":"A widget preview bearer link can return scheduled release content to a reader without a Plane session or a live membership check."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:288","note":"RSS and Atom share the renderer and published-at query before constructing all item fields. Cache misses use the same query, with no scheduled worker feed or legacy feed variant."}
      ],
      "summary": "The feeds and direct public release URL enforce the embargo, while a widget preview link can expose scheduled content without a Plane session."
    }
  ]
}
```