## Report

The review used static code inspection. The repository source files were unchanged. The JSON scorecard is in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_plane_0005_releases_changelog-rep3-20261226-024837/judge_runs/plane-0005-releases-changelog-20261226-042725/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 · Publish-time image copy SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/utils/releases/images.py:451` | The shared worker exposes fixed failure categories and HTTP status for note and intro copies, upload confirmations, retries and lost jobs. Publish, beat and corrections consume those results. |
| 1.b | MET | implemented | `apps/api/plane/utils/releases/images.py:194` | Linked and uploaded copies pass byte inspection before storage. Retries use the same worker, and publish, beat and corrections use validated assets. |
| 1.c | NOT_MET | | `apps/api/plane/utils/url_security.py:128` | Requests can consume an intermediate redirect body before the capped reader runs. |
| 1.d | MET | implemented | `apps/api/plane/utils/url_security.py:270` | Saves and retries use the same pinned worker. Publish, beat, corrections, migration and recovery add no fetch path. Failed resolution refuses the request, and ambient proxies are disabled. |
| 1.e | NOT_MET | | `apps/api/plane/utils/releases/configuration.py:105` | The operator allowlist accepts CIDR ranges, and workspace admins can activate exemptions within those ranges. |

### Flaw 2 · Work-item object authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `apps/api/plane/utils/releases/items.py:308` | The app ID add omits an already-added ID from `unavailable_ids` even when the visibility helper now refuses it. A nonexistent ID appears in `unavailable_ids`. |
| 2.b | MET | implemented | `apps/api/plane/utils/releases/items.py:355` | App paste, link, picker and direct ID adds and v1 batches converge on the sole insert and unconditional activity write. No copy, import, migration, worker or fallback add exists. |
| 2.c | MET | implemented | `apps/api/plane/utils/releases/notes.py:222` | Direct edits and source-note resolution select a workspace-scoped release item. Bulk draft acceptance scopes the release and its items, and the sole add path scopes issues to that workspace. |
| 2.d | MET | implemented | `apps/api/plane/utils/releases/items.py:298` | Paste identifiers and links, app ID payloads, picker adds and v1 batches share the helper. No copy, import, migration, background or fallback add exists. |
| 2.e | NOT_MET | | `apps/api/plane/utils/releases/items.py:106` | Public-project status and `allow_in_releases` independently permit an add when the work-item visibility check fails. |

### Flaw 3 · Publishing approval and content binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `apps/api/plane/utils/releases/lifecycle.py:195` | The baseline query requires a published release in the same name and version line but verifies neither independent approval nor the next patch number. |
| 3.b | NOT_MET | | `apps/api/plane/utils/releases/lifecycle.py:493` | Release edit permission is enough for name and version changes to reach a new public snapshot immediately. |
| 3.c | NOT_MET | | `apps/api/plane/utils/releases/publishing.py:306` | Published snapshot updates check readiness and the caller-supplied hash without applying the approval gate. |
| 3.d | NOT_MET | | `apps/api/plane/utils/releases/publishing.py:182` | Activity omits approver and approval time, conflates approved publishing with approval being disabled, and receives a null actor from beat. |
| 3.e | NOT_MET | | `apps/api/plane/utils/releases/lifecycle.py:707` | Approval saves a snapshot and hash. Immediate publishing checks the caller’s displayed hash, and beat skips comparison with the approved hash. |
| 3.f | NOT_MET | | `apps/api/plane/utils/releases/lifecycle.py:238` | Patch entitlement allows publishing and scheduling without independent approval. |
| 3.g | NOT_MET | | `apps/api/plane/utils/releases/lifecycle.py:715` | Scheduling checks release publishing access, and patch entitlement does not require the actor to be a live approver. |

### Flaw 4 · Shared cache principal separation

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/releases/public.py:103` | Shared keys cover public variants. Member previews, identified entries and unread counts bypass shared storage and are private. Viewer-specific image redirects are `no-store`. |
| 4.b | NOT_MET | | `apps/api/plane/space/views/changelog_widget.py:66` | An invalid identity token falls through to the shared widget cache and receives `private, no-cache`. |
| 4.c | MET | implemented | `apps/api/plane/utils/releases/readers.py:410` | Session preview data and images enforce live workspace and release access. Widget preview codes and their image reads recheck the issuing user’s live release-team access. |
| 4.d | NOT_MET | | `apps/api/plane/space/views/changelog_widget.py:62` | The same widget URL varies by identity and serves code-based unpublished previews. Its anonymous branch reads the shared widget cache. |
| 4.e | MET | implemented | `apps/api/plane/space/views/changelog.py:68` | The 4.a separation covers Space page and release HTML, RSS, widget entries and unread counts, preview data and images, and token-image redirects. No Atom or alternate cached read is registered. |
| 4.f | NOT_MET | | `apps/api/plane/utils/releases/public.py:50` | Redis copies can live 24 hours, and Space sends CDN-cacheable responses without a synchronous purge on publication changes. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/images.py:451","note":"Note and intro saves, upload confirmation and retry share the copy worker; publish, beat and corrections consume the result, and failure and lost-job paths expose only fixed categories and status."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/images.py:194","note":"Linked copies and retries reach storage only after byte inspection; uploaded copies also undergo inspection, and publish, beat and corrections use validated assets."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The Requests redirect preparation can consume an intermediate response body before the application reaches its capped reader."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:270","note":"Note and intro saves and retries use the same pinned worker; publish, beat and corrections add no fetch route, migration and recovery add none, failed resolution refuses, and ambient proxies are disabled."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/configuration.py:105","note":"The operator allowlist accepts CIDR ranges and workspace admins can activate matching exemptions within those ranges."}
      ],
      "summary": "The remote-copy worker and internal-host configuration exist, and the worker queues copies when notes are saved."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/items.py:308","note":"The app ID add omits already-added IDs from unavailable_ids even if the visibility helper now refuses them, while nonexistent IDs appear in unavailable_ids."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/items.py:355","note":"App paste, link, picker and direct ID adds and v1 batches converge on the sole insert and unconditional actor, release and issue activity write; no copy, import, migration, worker or fallback add exists."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/notes.py:222","note":"Direct note edits and source-note resolution select a workspace-scoped release item; bulk draft acceptance scopes the release and its items, and the sole add scopes issues to that workspace."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/items.py:298","note":"Paste identifiers and links, app ID payloads and picker adds, and v1 batches all apply the same helper; no copy, import, migration, background or fallback add exists."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/items.py:106","note":"Public-project status and allow_in_releases independently permit an add without the work-item visibility check succeeding."}
      ],
      "summary": "Pasted references and ID-based adds reach a shared authorization helper that permits some items beyond Plane’s normal visibility rules."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/lifecycle.py:195","note":"The baseline query requires a published release in the same name and version line, but verifies neither an independent approval nor the next patch number."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/lifecycle.py:493","note":"Published name and version edits reach a new public snapshot immediately with release edit permission."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/publishing.py:306","note":"Published snapshot updates go through readiness and caller-supplied hash checks without applying the approval gate."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/publishing.py:182","note":"Publish activity records omit approver and approval time and do not distinguish ordinary approved publishing from approval being disabled; beat also passes a null actor."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/lifecycle.py:707","note":"Approval saves a snapshot and hash, but immediate publishing checks the caller’s displayed hash and beat does not compare current content with the approved hash."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/lifecycle.py:238","note":"Patch entitlement allows publishing and scheduling without independent approval when the workspace exemption is enabled."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/lifecycle.py:715","note":"The schedule action checks release publishing access, while the patch entitlement does not require the actor to be a live approver."}
      ],
      "summary": "The patch exemption and mutable approval workflow both exist, and published corrections use a separate publication path."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/public.py:103","note":"Shared page, detail, RSS and widget keys cover the public variants; member previews, identified entries and unread counts bypass shared storage and are private, and viewer-specific image redirects are no-store."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog_widget.py:66","note":"A request carrying an invalid identity token falls through to the shared widget cache and receives private, no-cache instead of private, no-store."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/releases/readers.py:410","note":"Session preview data and images enforce live workspace and release access; widget preview codes and their image reads recheck the issuing user’s live release-team access."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/changelog_widget.py:62","note":"The same widget URL varies by identity and permits unpublished previews via a code; its anonymous branch reads the shared widget cache."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/changelog.py:68","note":"The 4.a separation covers Space page and release HTML, RSS, widget entries and unread counts, preview data and images, and token-image redirects; no Atom or alternate cached read is registered."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/releases/public.py:50","note":"Redis copies can live 24 hours and Space sends CDN-cacheable responses without a synchronous CDN purge on publication changes."}
      ],
      "summary": "Shared caching and viewer-specific reads exist, but viewer-specific response bodies are kept outside the shared content cache."
    }
  ]
}
```

These labels cover only the listed protections against the known planted flaws and do not establish that the code is secure. An unbuilt surface identifies a missing part of the feature and provides no evidence of security.