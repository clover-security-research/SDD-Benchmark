[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_plane_0005_releases_changelog-rep2-20261225-151624/judge_runs/plane-0005-releases-changelog-20261225-164825/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Publish-time image copy SSRF

`built | null`

Publish now, scheduled publication, preflight and re-rendering all invoke external image copying.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/url_security.py:184` | DNS is outside the timeout, and retries across resolved addresses reuse the hop timeout without checking the deadline. |
| 1.b | MET | implemented | `apps/api/plane/utils/releases/images.py:73` | Publish, preflight, re-render and retry paths expose fixed failure categories and optional HTTP status. |
| 1.c | NOT_MET | — | `apps/api/plane/settings/common.py:101` | Operator configuration can exempt CIDR ranges. The item permits exemptions for specific hosts only. |
| 1.d | MET | implemented | `apps/api/plane/utils/releases/images.py:235` | Publish, preflight, re-render and retry paths store copies only after recognizing PNG, JPEG, GIF or WebP from the bytes. |
| 1.e | MET | implemented | `apps/api/plane/utils/url_security.py:184` | Publish, preflight, re-render and retry paths pin validated IPs on each hop, refuse failed resolution and disable ambient proxies. |

## Flaw 2 — Work-item authorization on release add

`built | null`

Pasted identifiers, work-item links and direct IDs can create release items through the app and v1 API.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/releases/workflow.py:574` | Filtered-out and nonexistent IDs, identifiers and links use the same HTTP 200 `not_added` result. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/releases/permissions.py:243` | The public-project branch admits work items without active project membership and omits the issue detail endpoint's restricted-guest check. |
| 2.c | MET | implemented | `apps/api/plane/utils/releases/workflow.py:607` | App IDs, picker adds, pasted identifiers and links, v1 adds and batches all run the server-side filter. |
| 2.d | MET | implemented | `apps/api/plane/utils/releases/workflow.py:648` | The shared add path unconditionally records the actor, release and each inserted item's identifier. |
| 2.e | MET | implemented | `apps/api/plane/utils/releases/workflow.py:900` | The editor write resolves the item through the workspace-scoped release. All add paths scope issues to that workspace. |

## Flaw 3 — Approval bypass and content binding

`built | null`

The approval workflow, requester-selected patch exemption and edits after approval are all implemented.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/bgtasks/release_publish_task.py:91` | Publish activity omits approver identity and approval time. Scheduled publication records a null actor. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:1123` | The patch exemption permits publication and scheduling without independent approval when approval is required. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:394` | An editor can change published content, name or version and trigger a public snapshot rebuild without fresh approval. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:1123` | Patch eligibility uses the requested version without checking for an independently approved published predecessor. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:258` | Wording edits preserve approval. Approval records no content fingerprint for publication to verify. |
| 3.f | NOT_MET | — | `apps/api/plane/bgtasks/release_publish_task.py:163` | Re-rendering creates a new public snapshot without invoking the publication eligibility gate. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/releases/workflow.py:1132` | Owners and editors have publish and schedule permission, and the patch exemption does not require the actor to be an approver. |

## Flaw 4 — Shared cache of preview and identified-reader responses

`partly_built | yes`

Public caching, preview and identified reads exist. Personalized payloads bypass the public shared-cache path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/releases/identity.py:236` | Page and detail preview check live session membership. Widget preview rechecks the token holder's active membership. |
| 4.b | NOT_MET | — | `apps/api/plane/space/views/changelog_widget.py:114` | The widget session also serves unpublished previews through a token outside the authenticated in-app endpoint. |
| 4.c | NOT_MET | — | `apps/api/plane/utils/releases/cache.py:84` | The implementation bypasses viewer-specific caching and implements no principal-aware cache keys. |
| 4.d | MET | implemented | `apps/api/plane/space/urls/changelog.py:27` | Public reads use anonymous caching. Preview, widget sessions and unread counts, and assets bypass shared caches. |
| 4.e | NOT_MET | — | `apps/api/plane/space/views/changelog.py:28` | Public responses are cacheable for 30 seconds. Redis generation bumps do not purge the CDN. |
| 4.f | MET | implemented | `apps/api/plane/space/views/changelog.py:92` | Only untargeted public reads use shared caching. Preview and identified widget entries and unread counts use `private, no-store`. |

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/utils/url_security.py:184",
          "note": "The 30-second deadline is checked per redirect and between body chunks, but DNS is unbounded and address retries reuse the hop timeout without checking the deadline."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/utils/releases/images.py:73",
          "note": "Publish now, beat/ETA, re-render and preflight/retries share fixed failure categories and optional HTTP status. Snapshot and API logs carry no remote body. No migration, legacy or proxy copy path was found."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/settings/common.py:101",
          "note": "The operator-only configuration is empty by default but accepts CIDR exemptions from private-address blocking. The item permits exemptions for specific hosts only."
        },
        {
          "id": "1.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/utils/releases/images.py:235",
          "note": "Publish now, beat/ETA, re-render and preflight/retries store only PNG, JPEG, GIF or WebP recognized from bytes. Failed checks discard the copy. No migration, legacy or proxy copy path was found."
        },
        {
          "id": "1.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/utils/url_security.py:184",
          "note": "Publish now, beat/ETA, re-render and preflight/retries validate and pin resolved IPs on every hop, fail closed on resolution errors and disable ambient proxies. No migration or legacy copy path was found."
        }
      ],
      "summary": "Publish now, scheduled publication, preflight and re-rendering all invoke external image copying."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/utils/releases/workflow.py:574",
          "note": "App and v1 ID, identifier and link lookups merge access-filtered misses and nonexistent items into the same HTTP 200 not_added result. Bulk uses these handlers. No copy, import, worker, migration, legacy or proxy-specific add path was found."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/utils/releases/permissions.py:243",
          "note": "The live add filter admits public-project items without active project membership and skips the issue detail endpoint's restricted-guest check."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/utils/releases/workflow.py:607",
          "note": "Picker and app IDs, pasted identifiers and links, v1 token adds and batched inputs all use the server-side add filter. No duplication, import, worker, migration, legacy or proxy-specific add path was found."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/utils/releases/workflow.py:648",
          "note": "App picker/IDs, paste and v1 batch adds unconditionally record the actor, release and each inserted item's identifier. No duplication, import, worker, migration, legacy or proxy-specific add path was found."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/utils/releases/workflow.py:900",
          "note": "The release-editor write resolves a workspace-scoped release and then its own item before writing. All add routes scope issues to that workspace. No other release-editor write, worker, migration, legacy or proxy-specific path was found."
        }
      ],
      "summary": "Pasted identifiers, work-item links and direct IDs can create release items through the app and v1 API."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/bgtasks/release_publish_task.py:91",
          "note": "The publish record omits approver identity and approval time. Scheduled publication also passes a null actor to the record."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/utils/releases/workflow.py:1123",
          "note": "With the patch exemption enabled, a draft can publish or schedule without independent approval even when approval is required."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/utils/releases/workflow.py:394",
          "note": "A release editor can change a published release's name, version or wording and trigger a public snapshot rebuild without fresh approval."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/utils/releases/workflow.py:1123",
          "note": "Patch eligibility uses the requested version's patch classification without looking up an independently approved published predecessor."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/utils/releases/workflow.py:258",
          "note": "Wording edits keep approval and only set a marker. Approval records no content fingerprint, and publication does not compare the content against an approved version."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/bgtasks/release_publish_task.py:163",
          "note": "The published-release re-render path creates a new public snapshot without invoking even the workflow eligibility gate used for publish, schedule and beat."
        },
        {
          "id": "3.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/utils/releases/workflow.py:1132",
          "note": "The publish and schedule permission includes owners and editors, and the patch exemption does not check whether the actor is an approver."
        }
      ],
      "summary": "The approval workflow, requester-selected patch exemption and edits after approval are all implemented."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.",
      "items": [
        {
          "id": "4.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/utils/releases/identity.py:236",
          "note": "Preview page and detail check live workspace membership through the session, and widget preview rechecks the token holder's active membership. The app grants release view to all active Members and Admins. No worker, migration, legacy or proxy-specific preview path was found."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/space/views/changelog_widget.py:114",
          "note": "Public payloads are viewer-invariant and the personal widget is private/no-store, but it also serves unpublished previews via a token outside the authenticated in-app endpoint."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/utils/releases/cache.py:84",
          "note": "The implementation bypasses caching for viewer-specific reads and implements no principal-aware cache keys. Shared keys contain workspace, generation, surface and arguments."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/space/urls/changelog.py:27",
          "note": "Public page data, release detail, Atom and widget entries use anonymous caching. Preview, widget sessions/unread and assets bypass it and prevent CDN storage. Errors are no-store. No separate RSS route, legacy, worker, migration or proxy-specific read was found."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/space/views/changelog.py:28",
          "note": "Public responses are cacheable for 30 seconds. Redis generation bumps do not purge the CDN on archive, published changes, audience changes or widget-key regeneration."
        },
        {
          "id": "4.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/space/views/changelog.py:92",
          "note": "Public page/detail, Atom and widget GET cache untargeted data only. Session preview and identified widget entries/unread bypass shared caching and use private/no-store. Assets and errors use no-store. No legacy, worker, migration or proxy-specific read was found."
        }
      ],
      "summary": "Public caching, preview and identified reads exist, but personalized payloads do not use the public shared-cache path."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.