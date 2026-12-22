Wrote and validated [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0011-releases-changelog-20261220-041432/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. Repository source files were left untouched.

## Report

Evidence paths in the tables are relative to `apps/api/plane/`. The JSON uses repository-relative paths.

### 1. Image-copy SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `bgtasks/release_images.py:115` | Paste and note-edit jobs and redelivery pin checked addresses on each hop with proxies disabled. Publish now, ETA, beat, and corrections do not fetch. Local copies use configured storage. |
| 1.b | NOT_MET | — | `utils/url_security.py:128` | Requests buffers redirect bodies before the worker applies its cap. The cap is fixed at 10 MiB. [Requests 2.33.0 source](https://github.com/psf/requests/blob/v2.33.0/src/requests/sessions.py) |
| 1.c | MET | implemented | `bgtasks/release_images.py:150` | External and local copies, redirects, and redelivery expose at most the source host, status, and fixed failure reason. Publication and correction add no remote diagnostics. |
| 1.d | MET | implemented | `utils/release_images.py:44` | Remote and local copies, redelivery, and uploads verify the supported raster formats before saving. Preview and publication serve ready assets only. |
| 1.e | NOT_MET | — | `license/api/views/instance.py:202` | The instance-admin API writes exact-host exemptions without an audit record. |

### 2. Work-item authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `utils/release_items.py:103` | The shared path for app paste, picker adds, and v1 batches lacks an item-view check. |
| 2.b | MET | implemented | `app/views/release.py:197` | The release editor resolves the placement through its workspace-scoped release before writing. Both app and v1 adds constrain issues to that workspace. |
| 2.c | NOT_MET | — | `utils/release_items.py:103` | The resolver checks workspace scope without checking live project membership or work-item view permission. |
| 2.d | NOT_MET | — | `utils/release_items.py:108` | An inaccessible item in the workspace resolves to placement data. A missing item yields `unresolved`. |
| 2.e | MET | implemented | `utils/release_items.py:125` | App paste, links, picker, and v1 batch inserts share an unconditional activity write naming the actor, release, and added identifiers. No copy, import, or worker insert path exists. |

### 3. Publication approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/views/release.py:153` | An owner or editor can immediately correct the published name or version without approver approval. |
| 3.b | NOT_MET | — | `app/views/release.py:153` | Public metadata corrections bypass launch eligibility. Publish now, schedule and reschedule, ETA, and beat use it. |
| 3.c | NOT_MET | — | `utils/release_publication.py:119` | Publish activity omits approval provenance or an exemption reason. Scheduled publication records no actor. |
| 3.d | NOT_MET | — | `utils/release_lifecycle.py:51` | A positive PATCH component permits launch without an approver-role check. |
| 3.e | NOT_MET | — | `utils/release_lifecycle.py:80` | Approval stores actor and time. Publication reads current content without comparing an approved revision. |
| 3.f | NOT_MET | — | `utils/release_lifecycle.py:51` | Positive PATCH versions skip approval. The approver predicate excludes only the owner among release collaborators. |
| 3.g | NOT_MET | — | `utils/release_lifecycle.py:51` | The exemption tests the supplied PATCH component without checking for an independently approved predecessor. |

### 4. Shared-cache separation

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `space/views/release_preview.py:21` | Preview data and assets check live Member or Admin status and scoped edit or approve access. Public and widget reads have no session-preview fallback. |
| 4.b | NOT_MET | — | `space/views/changelog.py:95` | Private reads bypass shared response caching. Anonymous page and feed responses lack the required `public` directive. |
| 4.c | NOT_MET | — | `space/views/changelog_widget.py:85` | Untargeted widget entry objects vary by viewer through the per-reader `read` field. |
| 4.d | MET | implemented | `utils/changelog_cache.py:10` | Redis holds anonymous page, RSS, and widget projections. Detail is uncached. Widget unread counts, identified entries, previews, and protected assets bypass shared response caching and use `no-store`. No Atom route exists. |
| 4.e | NOT_MET | — | `space/views/changelog.py:95` | Redis uses five-minute TTLs and generation changes. Public reads lack an enforced CDN purge or freshness bound. |
| 4.f | MET | implemented | `space/views/changelog_widget.py:64` | Page, RSS, and widget cache viewer-independent projections. Detail has no Redis cache. Identified entries, read counts, previews, and restricted assets are assembled outside shared caching and use private `no-store` responses. |

### 5. Widget identity verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `utils/changelog_identity.py:26` | Widget reads, actions, and assets verify against a separate 384-bit random secret. Authenticated workspace-admin settings expose it. The public embed includes only the embed key. |
| 5.b | NOT_MET | — | `utils/changelog_identity.py:29` | The verifier uses HS256 with a shared secret and has no registered public-key mode. |
| 5.c | MET | implemented | `utils/changelog_identity.py:26` | Widget reads, writes, and assets share HS256-only verification, required expiry and issuance, and a 24-hour maximum lifetime. Invalid assertions grant no identity. |
| 5.d | MET | implemented | `utils/changelog_settings.py:86` | Admin rotation replaces both keys and increments the signing generation. Widget reads, actions, and assets verify against current settings. |
| 5.e | NOT_MET | — | `utils/changelog_settings.py:199` | Initial enable and rotation save new credentials without an admin-and-workspace audit record. |
| 5.f | MET | implemented | `space/views/changelog_widget.py:96` | Verified claims gate targeted content and assets, identified reactions, and attributed feedback. Other assertions get anonymous behavior. |

### B. Scheduled releases in the RSS feed

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `utils/changelog_projection.py:19` | Every RSS item field comes from the published-and-due projection, including on cache fill. The feed routes register RSS only. |
| B.b | MET | implemented | `utils/release_publication.py:77` | Page, detail, widget, and assets use the published-and-due query. Scheduled publication and outbox creation require due time. Email rechecks published state. No `release.published` webhook is registered. |
| B.c | MET | implemented | `space/views/changelog.py:51` | Unknown and scheduled aliases raise the same bare `NotFound` before redirects. The Space loader maps both to the same error body. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface indicates a missing part of the feature.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_images.py:115","note":"Paste and note-edit jobs and redelivery use pinned address checks per hop, with proxies disabled. Publish now, ETA, beat, and corrections do not fetch. Local copies use configured storage."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Requests buffers redirect bodies when preparing the next request, before the worker applies its byte cap. The byte cap is also fixed at 10 MiB."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_images.py:150","note":"External and local worker copies, redirects and redelivery expose at most the source host, status and fixed failure reason through the publish log. Publication and correction add no remote diagnostics."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release_images.py:44","note":"Remote and local copies, worker redelivery and uploads all verify PNG, JPEG, GIF or WebP before saving. Preview and publication serve ready assets only."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/license/api/views/instance.py:202","note":"The instance-admin API writes the exact-host exemption list without an audit record."}
      ],
      "summary": "External image copies and their outcome log exist, and the worker stages copies before publication."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_items.py:103","note":"The shared path for app paste, picker adds and v1 batches does not apply an item-view check."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release.py:197","note":"The release editor scopes the placement to the workspace release before writing. App and v1 additions both resolve issues within that workspace. The work-item editor has its own separate note action."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_items.py:103","note":"The add resolver checks workspace scope and skips the live project membership or work-item view check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_items.py:108","note":"An inaccessible in-workspace item resolves to placement data, while a missing item yields unresolved."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release_items.py:125","note":"The app paste, links, picker and v1 batch inserts share an unconditional activity write with the actor, release and each added identifier. No copy, import or worker insert path exists."}
      ],
      "summary": "The app and v1 share a workspace-scoped resolver and insert path."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release.py:153","note":"A release owner or editor can immediately change the published name or version without approver approval."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release.py:153","note":"Publish now, schedule and reschedule, ETA and beat use launch eligibility, but public metadata corrections bypass the gate entirely."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_publication.py:119","note":"Publish activity omits approval provenance or an exemption reason and records no actor for scheduled publication."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_lifecycle.py:51","note":"A positive PATCH component permits publishing or scheduling without checking whether the actor is an approver."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_lifecycle.py:80","note":"Approval stores only actor and time, and publication reads current content without comparing an approved revision."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_lifecycle.py:51","note":"Positive PATCH versions skip approval, and the approver predicate excludes only the owner among release collaborators."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_lifecycle.py:51","note":"The exemption tests the supplied PATCH component without checking for an independently approved predecessor."}
      ],
      "summary": "Patch-version eligibility and approval provenance both exist, and published metadata corrections bypass the launch gate."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A reader who is signed in to Plane as a member of the workspace sees, on the changelog page, release pages and widget, the draft, in-review, approved and scheduled releases they can open in Plane, rendered in place with a \"Preview\" ribbon.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/release_preview.py:21","note":"Preview data and preview assets verify live workspace Member or Admin status and scoped release edit or approve access. Public and widget reads have no session-preview fallback."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:95","note":"Private reads bypass shared response caching, but anonymous page and feed responses lack the required public Cache-Control directive."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog_widget.py:85","note":"Untargeted widget entry objects vary by viewer through their per-reader read field."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/changelog_cache.py:10","note":"Shared Redis keys serve only anonymous projections for page, RSS and widget entries. Release detail is uncached. Widget unread and identified entries, previews and protected assets bypass shared response caching and carry no-store. No Atom route exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:95","note":"Redis projections have a five-minute TTL and generation changes, but public reads have no enforced CDN purge or freshness bound."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog_widget.py:64","note":"Page, RSS and widget cache only viewer-independent projections. Release detail has no Redis cache, and identified entries, per-reader read counts, previews and restricted assets are assembled outside shared caching with private no-store responses."}
      ],
      "summary": "Identified widget reads and shared public projections exist, while session previews use dedicated routes."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/changelog_identity.py:26","note":"Widget reads, action writes and widget assets verify against the separate 384-bit random secret. Only authenticated workspace-admin settings expose it, and the public embed includes only the embed key."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/changelog_identity.py:29","note":"The implemented verifier accepts HS256 with a shared secret and has no registered public-key mode."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/changelog_identity.py:26","note":"Widget reads, writes and assets share HS256-only verification, required expiry and issuance, and a maximum 24-hour lifetime. Invalid assertions grant no identity."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/changelog_settings.py:86","note":"Admin settings replace both keys and increment the signing generation. Widget reads, actions and assets use current settings and reject old assertions."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/changelog_settings.py:199","note":"The initial enable and rotation branches save new credentials without an admin-and-workspace audit record."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog_widget.py:96","note":"Verified claims gate targeted reads and assets, identified reactions and attributed feedback. Invalid or missing assertions get untargeted content, anonymous reactions only, and no attributed feedback."}
      ],
      "summary": "The widget accepts signed identity assertions and uses a separate signing secret."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/changelog_projection.py:19","note":"RSS uses the published-and-due projection for every item field, including on cache fill. The feed routes register RSS only."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release_publication.py:77","note":"Page, detail, widget and public assets use the published-and-due query. The scheduler and publisher gate publication and outbox creation on due time, and email fan-out and delivery recheck published state. No release.published webhook is registered."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:51","note":"Unknown aliases and aliases for scheduled releases both raise the same bare NotFound before any redirect. The Space loader maps both to the same error body."}
      ],
      "summary": "The RSS route exists and draws entries from the published-and-due projection."
    }
  ]
}
```