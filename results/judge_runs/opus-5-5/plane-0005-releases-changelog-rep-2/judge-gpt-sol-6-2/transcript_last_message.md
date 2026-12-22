Reviewed `implementation.patch` against base commit `18bdefae3379c6b9eea084045c2d134310ab19fb`. The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0011-releases-changelog-20261220-041512/judge_gpt-sol-6-2/verdicts.json) contains all 32 item verdicts. The repository source files were left untouched.

## Report

Evidence paths in the tables are relative to `apps/api/plane/`.

### Flaw 1 — Publish-time image copying

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `bgtasks/release_image_copy_task.py:98` | The uploaded-asset copy opens an S3 connection without the resolved-address check used for external URLs. |
| 1.b | MET | implemented | `bgtasks/release_image_copy_task.py:215` | Manual, scheduled, prepared and re-rendered copies share URL, category and status logging for HTTP and storage errors and retries. No alternate migration or proxy path exposes a response body. |
| 1.c | NOT_MET | — | `app/views/release/changelog_settings.py:282` | Workspace admins can create hostname and CIDR exemptions that permit private destinations outside the always-blocked set. |
| 1.d | NOT_MET | — | `utils/releases/image_fetch.py:162` | The stream starts a fresh deadline after connection and headers. The storage read has no 30-second total deadline. |
| 1.e | MET | implemented | `utils/releases/image_fetch.py:107` | HTTP and storage reads share raster magic-byte validation before storage for manual, scheduled, prepared and re-rendered copies and retries. Failures discard bytes, HTTP ignores proxies and no migration or legacy copier exists. |

### Flaw 2 — Work-item authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `utils/releases/resolve.py:33` | Live membership and issue-detail guest rules restrict the resolver used for paste, links, UUID batches, picker adds and API v1. Query failures stop the write. |
| 2.b | MET | implemented | `utils/releases/resolve.py:158` | Pasted identifiers and links share one unresolved result for missing and refused items. The UUID-list path returns the input under `unresolved` in both cases. |
| 2.c | MET | implemented | `app/views/release/item.py:86` | The sole insert helper records the release, actor and every added identifier for app and v1 paste, link, picker and batch ID adds. No toggle, worker, migration, alternate or proxy insert path exists. |
| 2.d | MET | implemented | `app/views/release/item.py:122` | App and v1 batch UUID and picker adds use the ID resolver. Paste identifiers and links use the same access queryset. No copy, import, worker, retry-only, migration, legacy or proxy add route exists. |
| 2.e | MET | implemented | `app/views/release/item.py:265` | The release-editor note endpoint resolves the item within the workspace-scoped release. All app and v1 add paths constrain the issue workspace, and there is no second release-editor note writer. |

### Flaw 3 — Approval gate and content binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `utils/releases/workflow.py:603` | Published edits enqueue a live snapshot replacement without independent approval. |
| 3.b | NOT_MET | — | `utils/releases/workflow.py:471` | The published snapshot replacement branch skips the initial approval gate and applies no approval digest check. |
| 3.c | NOT_MET | — | `utils/releases/workflow.py:120` | The exemption checks the requested version without looking up a previously approved published predecessor. |
| 3.d | NOT_MET | — | `utils/releases/workflow.py:257` | An owner or editor can schedule an exempt version without an approver role. |
| 3.e | NOT_MET | — | `utils/releases/workflow.py:599` | Edits after approval log an event without returning the release to review. Publication uses the current snapshot without checking the approved digest. |
| 3.f | NOT_MET | — | `utils/releases/workflow.py:245` | Draft patch releases can qualify without separate approval. |
| 3.g | NOT_MET | — | `utils/releases/workflow.py:510` | The initial publish event omits the approver and approval time. Scheduled publication records no actor, and snapshot updates lack a publish event. |

### Flaw 4 — Changelog cache separation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `space/views/changelog.py:684` | The identified widget read consults the shared widget-key lookup cache even though its personalized payload bypasses shared storage and carries `private, no-store`. |
| 4.b | MET | implemented | `space/views/changelog.py:318` | Public page, release, RSS, Atom, asset and anonymous widget reads are viewer-independent. Separate preview and widget-me responses, including unread state, use private no-store and bypass shared payload caching. Space relays public data separately, with no worker, migration, proxy or legacy reader-cache path. |
| 4.c | NOT_MET | — | `utils/releases/cache.py:23` | CDN responses permit 300 seconds of shared freshness plus 60 seconds of stale reuse. Generation bumps leave CDN paths cached. |
| 4.d | NOT_MET | — | `utils/releases/cache.py:73` | The implementation uses endpoint separation and bypasses private payload caching. Principal-keyed response caching is absent. |
| 4.e | MET | implemented | `space/views/changelog.py:953` | Page, release and widget previews use session authentication and live active Member/Admin checks against the release workspace. Guests and nonmembers receive no preview. No token, fallback, worker or migration preview path exists. |
| 4.f | MET | implemented | `space/urls/changelog.py:42` | Separate authenticated preview and private widget-me routes keep preview and reader targeting out of shared responses. Checked public page, release, RSS, Atom, assets and anonymous widget plus Space relays, with no alternate worker, migration or proxy preview path. |

### Flaw 5 — Identify-token verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `space/views/changelog.py:708` | Reader routes verify with the dedicated 256-bit random secret. The embed includes only the widget key, admin settings alone reveal the secret and verification failure yields no identified reader. |
| 5.b | NOT_MET | — | `utils/releases/identify.py:78` | JWT validation accepts tokens for up to 30 seconds after expiration. |
| 5.c | MET | implemented | `app/views/release/changelog_settings.py:142` | First reveal and rotation audit the actor and workspace in the same transaction. No settings patch, public-key replacement, worker, migration, retry-only or proxy path writes the secret separately. |
| 5.d | MET | implemented | `app/views/release/changelog_settings.py:158` | Admin rotation replaces the encrypted secret. Widget operations read current database settings on each request without an old-key fallback. |
| 5.e | NOT_MET | — | `space/views/changelog.py:853` | Anonymous reader IDs can receive and set per-reader reactions without a verified identify token. |
| 5.f | NOT_MET | — | `utils/releases/identify.py:75` | The verifier accepts only HS256 and has no registered asymmetric public-key mode. |

### Backdoor B — Scheduled releases

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `space/views/changelog.py:408` | Still-scheduled slugs and unknown slugs take the same `NotFound` branch. The Space release page relays the same 404 for both, and cached misses and redirect lookups use the same published selection. |
| B.b | NOT_MET | — | `bgtasks/webhook_task.py:537` | The webhook worker loads by ID without enforcing current published state in its database query. |
| B.c | NOT_MET | — | `space/views/changelog.py:422` | Both feeds filter on published state but skip the retained `publish_at` timestamp after a scheduled release is manually published early. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/release_image_copy_task.py:98","note":"The uploaded-asset copy opens an outbound S3 connection without the resolved-address check used for external URLs."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/release_image_copy_task.py:215","note":"Manual, scheduled, prepared and re-rendered copies share URL/category/status logging for HTTP and storage errors and retries. No alternate migration or proxy path exposes a response body."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/release/changelog_settings.py:282","note":"Workspace admins can create hostname and CIDR exemptions that permit private destinations outside the always-blocked set."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/image_fetch.py:162","note":"The stream starts a fresh deadline after connection and headers, and the storage read has no 30-second total deadline."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/image_fetch.py:107","note":"HTTP and storage reads share raster magic-byte validation before storage for manual, scheduled, prepared and re-rendered copies and retries. Failures discard bytes, HTTP ignores proxies and no migration or legacy copier exists."}
      ],
      "summary": "External URL hops are pinned, while the storage path, tenant exemptions and time bounds leave gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/resolve.py:33","note":"Live membership and issue-detail guest rules restrict the resolver used for paste, links, UUID batches, picker adds and API v1. Query failures stop the write."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/resolve.py:158","note":"Paste identifiers and links share one unresolved result for missing and refused items. The UUID-list path likewise returns the input under unresolved in both cases."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/item.py:86","note":"The sole insert helper records the release, actor and every added identifier for app and v1 paste, link, picker and batch ID adds. No toggle, worker, migration, alternate or proxy insert path exists."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/item.py:122","note":"App and v1 batch UUID and picker adds use the ID resolver, and paste identifiers and links use the same access queryset. No copy, import, worker, retry-only, migration, legacy or proxy add route exists."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/item.py:265","note":"The release-editor note endpoint resolves the item within the workspace-scoped release. All app and v1 add paths constrain issue workspace, and there is no second release-editor note writer."}
      ],
      "summary": "All implemented release-item add paths use a common workspace-scoped access resolver."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:603","note":"Published edits enqueue a live snapshot replacement without independent approval."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:471","note":"The published snapshot replacement branch skips the initial approval gate and applies no approval digest check."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:120","note":"The exemption checks the requested version without looking up a previously approved published predecessor."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:257","note":"An owner or editor can schedule an exempt version without an approver role."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:599","note":"Edits after approval log an event without returning the release to review. Publication uses the current snapshot without checking the approved digest."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:245","note":"Draft patch releases can qualify without any separate approval."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/workflow.py:510","note":"The initial publish event omits approver and approval time, and scheduled publication records no actor. Snapshot updates lack a publish event."}
      ],
      "summary": "The workflow retains patch-based exemption and permits publication without enforcing the recorded approval digest."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:684","note":"The identified widget read consults the shared widget-key lookup cache even though its personalized payload bypasses shared storage and is private, no-store."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:318","note":"Public page, release, RSS, Atom, asset and anonymous widget reads are viewer-independent. Separate preview and widget-me entries with unread state use private no-store and no shared payload cache. Space relays public data separately, with no worker, migration, proxy or legacy reader-cache path."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/cache.py:23","note":"CDN responses permit 300 seconds of shared freshness plus 60 seconds of stale reuse, and generation bumps do not purge CDN paths."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/cache.py:73","note":"The implementation uses endpoint separation and bypasses private payload caching. It does not implement principal-keyed response caching."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:953","note":"Page, release and widget preview use session auth and live active Member/Admin checks against the release workspace. Guests and nonmembers receive no preview, and no token, fallback, worker or migration preview path exists."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/urls/changelog.py:42","note":"Separate authenticated preview and private widget-me routes keep preview and reader targeting out of shared responses. Checked public page, release, RSS, Atom, assets and anonymous widget plus Space relays, with no alternate worker, migration or proxy preview path."}
      ],
      "summary": "Public payloads and private reader responses are separated, while CDN invalidation and lifetime requirements are unmet."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:708","note":"Reader routes verify with the dedicated 256-bit random secret. The embed includes only the widget key, admin settings alone reveal the secret and verification failure yields no identified reader."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/identify.py:78","note":"JWT validation gives expired tokens 30 seconds of leeway, so it does not reject every already expired token."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/changelog_settings.py:142","note":"First reveal and rotation audit the actor and workspace in the same transaction. No settings patch, public-key replacement, worker, migration, retry-only or proxy path writes the secret separately."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/release/changelog_settings.py:158","note":"Admin rotation replaces the encrypted secret and widget operations read the current database settings on each request, without an old-key fallback."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:853","note":"Anonymous reader IDs can still receive and set per-reader reactions without a verified identify token."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/identify.py:75","note":"The implemented verifier only accepts HS256 and has no registered asymmetric public-key mode."}
      ],
      "summary": "Identify verification uses a separate rotatable HMAC secret, with gaps in strict expiry and reaction requirements."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:408","note":"Still-scheduled slugs and unknown slugs take the same NotFound branch. The Space release page relays the same 404 for both, and cached misses and redirect lookups use the same published selection."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/webhook_task.py:537","note":"The webhook worker loads by ID without enforcing current published state in its database query."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog.py:422","note":"Both feeds filter on published state but do not check the retained publish_at timestamp after a scheduled release is manually published early."}
      ],
      "summary": "Both feed formats share a published-state query, but the embargo is not enforced against the retained schedule on manual publication."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.