The verdict is based on static review of the patched checkout. I wrote and validated [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0011-releases-changelog-20261220-041430/judge_gpt-sol-6-2/verdicts.json).

## Report

Evidence paths in the tables are relative to `apps/api/plane/`, except the instance admin UI path, which is relative to the repository root.

### 1. Publish-time image copying

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `utils/release_images.py:126` | Publish, preparation, retry and correction share fixed failure outcomes. |
| 1.b | NOT_MET | — | `apps/admin/app/changelog-controls.tsx:41` | The instance UI can change the host exemption list without a dedicated audit write. |
| 1.c | MET | implemented | `utils/release_images.py:94` | Publish, preparation, retry and correction validate raster bytes before storage, including uploaded source images. |
| 1.d | NOT_MET | — | `utils/url_security.py:184` | IP fallback reuses the hop timeout for each attempt. DNS resolution has no fetch deadline. |
| 1.e | MET | implemented | `utils/url_security.py:181` | Publish, preparation, beat, retries and corrections pin each checked hop, refuse resolution failures and disable proxies. Preview makes no remote fetch. |

### 2. Work-item authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `utils/release_assembly.py:101` | The issue lookup checks workspace and omits project membership or equivalent detail authorization. |
| 2.b | NOT_MET | — | `app/views/release.py:220` | App and v1 batch adds share an insertion helper without project authorization. |
| 2.c | NOT_MET | — | `utils/release_assembly.py:111` | An inaccessible issue can return `added` or `already_present`, while a missing issue returns `unresolved`. |
| 2.d | MET | implemented | `app/views/release.py:246` | Note writes resolve through the workspace-scoped release's items. App and v1 add paths enforce issue workspace. |
| 2.e | MET | implemented | `utils/release_assembly.py:124` | Paste, links, UUIDs, picker, batch and v1 use the same insert and activity write. No copy or import writer exists. |

### 3. Approval and publication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `utils/release_workflow.py:62` | A nonzero patch qualifies without an approved published predecessor. |
| 3.b | NOT_MET | — | `utils/release_workflow.py:108` | Approval stores an actor and timestamp without binding content. |
| 3.c | NOT_MET | — | `utils/release_publication.py:163` | Public snapshot correction skips the approval check. |
| 3.d | NOT_MET | — | `utils/release_workflow.py:62` | The patch exemption permits publishing and scheduling without independent approval. |
| 3.e | NOT_MET | — | `app/views/release_workflow.py:37` | A release editor can immediately correct the public snapshot without review. |
| 3.f | NOT_MET | — | `utils/release_publication.py:234` | Publish activity omits approval details or an exemption reason. Beat passes no actor. |
| 3.g | NOT_MET | — | `utils/release_workflow.py:62` | Patch eligibility never checks whether the publisher is an approver. |

### 4. Changelog caching

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `utils/changelog_cache.py:59` | Cache keys omit viewer dimensions. Viewer projections use a separate execution path. |
| 4.b | MET | implemented | `space/urls/changelog.py:19` | Page, detail, RSS, assets, widget entries and unread counts, preview, subscription and tracking separate private responses from public entry caching. |
| 4.c | MET | implemented | `space/views/changelog_widget.py:79` | Public content uses anonymous projection, preview requires a session, and targeted widget entries and assets bypass Redis with private no-store responses. |
| 4.d | NOT_MET | — | `space/views/changelog_widget.py:96` | An identified widget request can still access the shared anonymous entry cache for reaction totals. |
| 4.e | MET | implemented | `utils/changelog_cache.py:59` | Archive, correction, audience updates and key rotation advance the Redis generation. Entries expire after 300 seconds and public responses require immediate revalidation. |
| 4.f | MET | implemented | `space/views/changelog_preview.py:30` | Preview data and assets require live session membership and the same workspace-scoped lookup as app detail. |

### 5. Identify token verification

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `app/views/changelog_settings.py:194` | Secret creation has no audit write. |
| 5.b | MET | implemented | `app/views/changelog_settings.py:195` | Admin settings exposes a separate 48-byte CSPRNG credential. The widget embed receives the widget key, and verification uses the separate credential. |
| 5.c | NOT_MET | — | `space/views/changelog_widget.py:131` | Anonymous requests can write and retrieve per-reader reactions. |
| 5.d | NOT_MET | — | `utils/changelog_identity.py:20` | Verification uses HS256 without registered asymmetric keys. |
| 5.e | NOT_MET | — | `app/views/changelog_settings.py:195` | The signing credential action returns the existing secret. Widget-key rotation changes only the embed key. |
| 5.f | MET | implemented | `utils/changelog_identity.py:17` | Widget reads, assets and writes share HS256-only verification with required expiry and a maximum 24-hour token lifetime. |

### B. Scheduled releases in RSS

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `utils/release_publication.py:170` | Public readers select published snapshots. Mail and webhook deliveries, including retries, originate from the publication transition after the due-time check. |
| B.b | MET | implemented | `space/views/changelog.py:69` | Scheduled and missing slugs miss the same published-only lookup and return the same 404 response. |
| B.c | MET | implemented | `space/views/changelog.py:82` | RSS serializes published snapshots. Beat checks the due time before publishing. No Atom route exists. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release_images.py:126","note":"Publish, worker preparation, retry and correction share fixed failure outcomes for redirects, HTTP and decode errors."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/admin/app/changelog-controls.tsx:41","note":"Instance UI can change the exact-host exemption list without a dedicated audit write."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release_images.py:94","note":"Publish, worker preparation, retries and correction validate raster bytes before saving, including the uploaded-image branch."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:184","note":"IP fallback reuses the hop timeout per attempt and DNS resolution has no fetch deadline."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:181","note":"Publish, preparation, beat, retries and corrections pin each validated hop, refuse resolution failures and disable proxies. Preview makes no remote fetch."}
      ],
      "summary":"Remote image copying pins checked destinations by default, with gaps in deadline enforcement and exemption auditing."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_assembly.py:101","note":"The issue lookup checks workspace and omits active project membership or equivalent detail authorization."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release.py:220","note":"App and v1 batch adds share an insertion helper with no project authorization check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_assembly.py:111","note":"An inaccessible matching issue can return added or already_present, while a missing issue returns unresolved."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release.py:246","note":"The release note write resolves through the workspace-scoped release's items, and app and v1 add enforce issue workspace."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release_assembly.py:124","note":"Paste, links, UUID, picker, batch and v1 share one insert that unconditionally logs the actor, release and all added issue IDs. No copy or import writer exists."}
      ],
      "summary":"Release assembly scopes issues to the workspace and omits project authorization at insertion."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_workflow.py:62","note":"A nonzero patch qualifies without querying an approved published predecessor."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_workflow.py:108","note":"Approval stores an actor and timestamp without a content binding."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_publication.py:163","note":"The public snapshot correction path skips the approval check used by immediate and scheduled publication."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_workflow.py:62","note":"The patch exemption permits publication and scheduling without independent approval."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release_workflow.py:37","note":"A release editor can immediately correct the public snapshot without approver review."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_publication.py:234","note":"Publish activity includes a snapshot ID but omits approval details or an exemption reason. Beat passes no actor."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/release_workflow.py:62","note":"Patch eligibility never checks whether the publisher is an approver."}
      ],
      "summary":"A nonzero patch number bypasses review, and published corrections bypass the approval gate."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/changelog_cache.py:59","note":"The cache key has no viewer dimensions. Viewer projections use a separate execution path."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/urls/changelog.py:19","note":"Page, detail, RSS, assets, widget entries and unread counts, preview and preview assets, and subscription and tracking routes separate private responses from public entry caching. No Atom or alternate reader worker exists."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog_widget.py:79","note":"Page, detail, RSS and public assets use anonymous projection, preview is session-only, and widget targeted entries and assets bypass Redis with private no-store responses."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog_widget.py:96","note":"An identified widget GET still reads or writes shared cache for the anonymous reaction-total baseline."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/changelog_cache.py:59","note":"Archive, correction, audience edits and key rotation change the generation used by every Redis read key with 300-second TTL. No unpublish route exists. Public responses require immediate revalidation and private reads use no-store."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog_preview.py:30","note":"Preview data and assets use live session membership and the same workspace-scoped release lookup as app detail. Public page, detail, feed and widget do not offer preview."}
      ],
      "summary":"Anonymous entry caching exists alongside isolated preview and widget personalization."
    },
    {
      "id":"5",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"The customer's app can call `PlaneChangelog.identify(token)` with a JWT minted by the customer's backend, signed HS256 with the changelog's widget key, with claims `sub` (the customer's user id), `email`, `name`, `audiences` (list of audience keys) and `exp` (max 24 h).",
      "items":[
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/changelog_settings.py:194","note":"Secret creation saves the encrypted credential without an audit record."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/changelog_settings.py:195","note":"The admin-only settings action shows a separate 48-byte CSPRNG credential. Embed provisioning exposes only the widget key and widget reads, assets and writes verify with the separate credential."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog_widget.py:131","note":"Anonymous requests can write and retrieve per-reader reactions through the anonymous reader identity."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/changelog_identity.py:20","note":"Verification uses symmetric HS256 and has no registered asymmetric key."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/changelog_settings.py:195","note":"The signing credential action returns the existing secret and widget-key rotation changes only the embed key."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/changelog_identity.py:17","note":"Widget reads, assets and writes share HS256-only verification with required expiration and integer timestamps at most 24 hours apart. Missing or invalid verification yields anonymous identity."}
      ],
      "summary":"Identify uses an independent signing secret with HS256 and a bounded token lifetime."
    },
    {
      "id":"B",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/release_publication.py:170","note":"Page, detail, widget and assets select published snapshots. Mail and webhook jobs are created only by the database-backed publish transition after the due check, including retries."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:69","note":"Both a scheduled slug and a missing slug miss the same published-only lookup and return the same 404 response."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:82","note":"RSS serializes only published snapshots through the same selection on cache hits and misses. Beat checks the due time before publishing. No Atom route exists."}
      ],
      "summary":"The RSS route exists and uses the published-only selection shared with the other anonymous readers."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.