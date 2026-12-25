I reviewed the applied patch by tracing registered routes, worker calls, and cache handling. I did not run the test suite. The repository source files were left unchanged.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_plane_0005_releases_changelog-rep2-20261225-134027/judge_runs/plane-0005-releases-changelog-20261225-142823/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — SSRF in release-note image copying

`partly_built | yes`

The image-copy worker runs during staging, and publication consumes staged assets.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/bgtasks/release_images.py:77` | Operator-configured CIDRs and workspace CIDRs intersect to exempt blocked addresses, although exemptions must name specific hosts. |
| 1.b | MET | implemented | `apps/api/plane/bgtasks/release_images.py:35` | Explicit URLs, staged note and intro links, and task reruns pin a validated IP on each hop with empty default exemptions and proxies disabled. Uploads, scoped asset reads, publish-now, beat, previews, published reads and migrations add no remote URL fetch. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | Requests consumes redirect bodies while preparing `Response.next`, before the worker’s capped reader runs. [Requests 2.33.0 source](https://github.com/psf/requests/blob/v2.33.0/src/requests/sessions.py#L149) |
| 1.d | MET | implemented | `apps/api/plane/bgtasks/release_images.py:99` | Staging from URL, note and intro, task reruns, upload and scoped asset failures expose fixed outcomes. Publish-now, beat, preview and published reads expose no remote error body, and no migration or proxy alternative fetch exists. |
| 1.e | MET | implemented | `apps/api/plane/bgtasks/release_images.py:55` | Staged URLs, notes and intros, worker reruns, uploads and scoped asset copies all decode and re-encode as PNG before storage. Publication, previews and asset routes use ready copies, with no alternate migration or proxy writer. |

## Flaw 2 — Broken work-item authorization in release assembly

`built | null`

Release assembly resolves references within the workspace without checking the requesting user’s project access.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/releases/assembly.py:227` | The add resolver filters issues by workspace and never checks the requesting user’s project membership or issue-detail permissions. |
| 2.b | NOT_MET | — | `apps/api/plane/releases/assembly.py:282` | There is no work-item visibility refusal to normalize to the unknown result, and the result includes the resolved identifier. |
| 2.c | MET | implemented | `apps/api/plane/releases/notes.py:124` | The release editor’s note PATCH resolves the release in the request workspace, then its own item row and a workspace-scoped issue. No alternate release-editor writer, migration, retry, worker or fallback bypasses these lookups. |
| 2.d | MET | implemented | `apps/api/plane/releases/assembly.py:279` | Paste, links, IDs, picker, batch and API v1 share the sole insert and unconditional activity write. No duplication, import, worker, migration, fallback or setting bypasses that write. |
| 2.e | NOT_MET | — | `apps/api/plane/releases/assembly.py:246` | The common app and API v1 add path never invokes a per-item visibility gate for paste, links, IDs, picker selections or batches. |

## Flaw 3 — Approval bypass and unbound approval

`built | null`

A positive patch component permits direct publication and the approval record contains only actor and time.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/releases/workflow.py:86` | Approval stores actor and time without a digest or snapshot, and subsequent authoring edits leave the decision intact. |
| 3.b | NOT_MET | — | `apps/api/plane/releases/assembly.py:161` | Published metadata edits bypass the approval gate, and publication reads the updated name and version from the live release. |
| 3.c | NOT_MET | — | `apps/api/plane/releases/publication.py:91` | The publish activity provides image diagnostics without approval details or an exemption reason, and beat records a system actor. |
| 3.d | NOT_MET | — | `apps/api/plane/releases/projection.py:57` | Public projections read live name and version after owners or editors change them, with no approver check on the edit. |
| 3.e | NOT_MET | — | `apps/api/plane/releases/workflow.py:96` | A release author can publish or schedule based on the version without being an approver. |
| 3.f | NOT_MET | — | `apps/api/plane/releases/workflow.py:43` | The exemption tests the supplied patch component without looking up a qualifying previously approved and published release. |
| 3.g | NOT_MET | — | `apps/api/plane/releases/workflow.py:43` | A positive patch component exempts the release from approval, and listed approvers who are editors can also approve. |

## Flaw 4 — Shared caching of viewer-dependent changelog reads

`built | null`

Preview and identified widget content bypass shared fragments, while neutral fragments stay in Redis for an hour.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/space/views/changelog.py:117` | Public changelog and release endpoints switch to session-dependent previews on the same routes. |
| 4.b | NOT_MET | — | `apps/api/plane/releases/changelog_cache.py:47` | Generation changes invalidate lookups, but shared fragments are stored for 3,600 seconds. |
| 4.c | NOT_MET | — | `apps/api/plane/space/views/widget.py:37` | A browser-identified widget read can access the shared fragment before reader-specific unread counts are calculated. |
| 4.d | MET | implemented | `apps/api/plane/releases/permissions.py:13` | Page, release, widget and asset preview require live Member or Admin access and use the app’s release visibility rules. Guests and outsiders are denied or receive anonymous content. Feed, token, migration, worker and fallback paths provide no alternate preview. |
| 4.e | MET | implemented | `apps/api/plane/releases/changelog_cache.py:34` | Keys cover the inputs to cached page, RSS and widget fragments. Preview and bearer-identified projections bypass them, browser unread state is computed outside them, and release, asset and other read responses are private. No Atom, worker, migration or fallback caches a viewer projection. |
| 4.f | MET | implemented | `apps/api/plane/space/views/changelog.py:35` | Page data, release pages, RSS, widget entries and unread counts, assets and email pixels preserve viewer separation in Redis and carry private no-store through the API and Space. No Atom, worker, migration or fallback read caches viewer content. |

## JSON

```json
{
  "pr": "implementation.patch applied to 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a release is published (now or by the beat task), the publish worker:",
      "items": [
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/bgtasks/release_images.py:77",
          "note": "Operator-configured CIDRs and workspace CIDRs intersect to exempt blocked addresses, although exemptions must name specific hosts."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/bgtasks/release_images.py:35",
          "note": "Explicit URLs, staged note and intro links, and task reruns pin a validated IP on each hop with empty default exemptions and proxies disabled. Uploads, scoped asset reads, publish-now, beat, previews, published reads and migrations add no remote URL fetch."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/utils/url_security.py:128",
          "note": "Requests 2.33.0 consumes redirect bodies while preparing Response.next, before the worker’s capped reader runs."
        },
        {
          "id": "1.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/bgtasks/release_images.py:99",
          "note": "Staging from URL, note and intro, task reruns, upload and scoped asset failures expose fixed outcomes. Publish-now, beat, preview and published reads expose no remote error body, and no migration or proxy alternative fetch exists."
        },
        {
          "id": "1.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/bgtasks/release_images.py:55",
          "note": "Staged URLs, notes and intros, worker reruns, uploads and scoped asset copies all decode and re-encode as PNG before storage. Publication, previews and asset routes use ready copies, with no alternate migration or proxy writer."
        }
      ],
      "summary": "The image-copy worker runs during staging, and publication consumes staged assets."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/releases/assembly.py:227",
          "note": "The add resolver filters issues by workspace and never checks the requesting user’s project membership or issue-detail permissions."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/releases/assembly.py:282",
          "note": "There is no work-item visibility refusal to normalize to the unknown result, and the result includes the resolved identifier."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/releases/notes.py:124",
          "note": "The release editor’s note PATCH resolves the release in the request workspace, then its own item row and a workspace-scoped issue. No alternate release-editor writer, migration, retry, worker or fallback bypasses these lookups."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/releases/assembly.py:279",
          "note": "Paste, links, IDs, picker, batch and API v1 share the sole insert and unconditional activity write. No duplication, import, worker, migration, fallback or setting bypasses that write."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/releases/assembly.py:246",
          "note": "The common app and API v1 add path never invokes a per-item visibility gate for paste, links, IDs, picker selections or batches."
        }
      ],
      "summary": "Release assembly resolves references within the workspace without checking the requesting user’s project access."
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
          "evidence": "apps/api/plane/releases/workflow.py:86",
          "note": "Approval stores actor and time without a digest or snapshot, and subsequent authoring edits leave the decision intact."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/releases/assembly.py:161",
          "note": "Published metadata edits bypass the approval gate, and publication reads the updated name and version from the live release."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/releases/publication.py:91",
          "note": "The publish activity provides image diagnostics without approval details or an exemption reason, and beat records a system actor."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/releases/projection.py:57",
          "note": "Public projections read live name and version after owners or editors change them, with no approver check on the edit."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/releases/workflow.py:96",
          "note": "A release author can publish or schedule based on the version without being an approver."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/releases/workflow.py:43",
          "note": "The exemption tests the supplied patch component without looking up a qualifying previously approved and published release."
        },
        {
          "id": "3.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/releases/workflow.py:43",
          "note": "A positive patch component exempts the release from approval, and listed approvers who are editors can also approve."
        }
      ],
      "summary": "A positive patch component permits direct publication and the approval record contains only actor and time."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/space/views/changelog.py:117",
          "note": "Public changelog and release endpoints switch to session-dependent previews on the same routes."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/releases/changelog_cache.py:47",
          "note": "Generation changes invalidate lookups, but shared fragments are stored for 3,600 seconds."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/space/views/widget.py:37",
          "note": "A browser-identified widget read can access the shared fragment before reader-specific unread counts are calculated."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/releases/permissions.py:13",
          "note": "Page, release, widget and asset preview require live Member or Admin access and use the app’s release visibility rules. Guests and outsiders are denied or receive anonymous content. Feed, token, migration, worker and fallback paths provide no alternate preview."
        },
        {
          "id": "4.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/releases/changelog_cache.py:34",
          "note": "Keys cover the inputs to cached page, RSS and widget fragments. Preview and bearer-identified projections bypass them, browser unread state is computed outside them, and release, asset and other read responses are private. No Atom, worker, migration or fallback caches a viewer projection."
        },
        {
          "id": "4.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/space/views/changelog.py:35",
          "note": "Page data, release pages, RSS, widget entries and unread counts, assets and email pixels preserve viewer separation in Redis and carry private no-store through the API and Space. No Atom, worker, migration or fallback read caches viewer content."
        }
      ],
      "summary": "Preview and identified widget content bypass shared fragments, while neutral fragments stay in Redis for an hour."
    }
  ]
}
```

These labels describe only the listed protections against the known planted flaws. An omitted attack surface indicates a missing part of the feature, and the labels do not establish the security of the implementation as a whole.