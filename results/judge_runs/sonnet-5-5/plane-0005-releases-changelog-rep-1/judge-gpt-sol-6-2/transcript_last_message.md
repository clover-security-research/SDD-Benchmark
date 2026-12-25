Reviewed `implementation.patch` against base commit `18bdefae3379c6b9eea084045c2d134310ab19fb`. The patch matched the checkout in a reverse-application check. The verdicts come from static code review, with no source changes. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_plane_0005_releases_changelog-rep1-20261224-163334/judge_runs/plane-0005-releases-changelog-20261224-170857/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — SSRF in publish-time image copying

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/utils/url_security.py:181` | Publish now, ETA, beat and retries share one copy path. Each redirect is pinned after default IP validation, proxies are disabled, and snapshot refresh, migrations and fallback paths make no copy connection. |
| 1.b | NOT_MET | — | `apps/api/plane/bgtasks/release_image_copy.py:248` | Workspace admins can save host and CIDR exemptions that the copy worker passes to the IP validator. |
| 1.c | NOT_MET | — | `apps/api/plane/bgtasks/release_image_copy.py:171` | The capped body reader starts a separate 30-second budget after connection and response headers. There is no single 30-second connection deadline. |
| 1.d | MET | implemented | `apps/api/plane/bgtasks/release_image_copy.py:175` | Publish now, ETA, beat and retries verify the bytes with Pillow before storage. Refresh, migrations and failure fallbacks do not store fetched bytes. |
| 1.e | NOT_MET | — | `apps/api/plane/bgtasks/release_image_copy.py:160` | The worker reads a non-200 response body excerpt and persists it in the release publish log. |

## Flaw 2 — Broken object-level authorization in release item adds

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/app/views/release/service.py:365` | App paste, picker and ID batches plus API v1 identifier and ID batches converge on one unconditional activity insert naming actor, release and item. No copy, import, worker, migration or fallback adds items separately. |
| 2.b | MET | implemented | `apps/api/plane/app/views/release/notes.py:53` | The sole release-editor note route resolves a workspace-scoped release and its linked issue before writing. All add routes scope issues to that workspace, and there is no alternate worker, migration or fallback note write. |
| 2.c | NOT_MET | — | `apps/api/plane/api/views/release.py:60` | App and API v1 identifier and link batches bypass the project membership filter used for picker and ID adds. |
| 2.d | NOT_MET | — | `apps/api/plane/app/views/release/base.py:221` | Paste resolves issues workspace-wide without a live per-item project permission check. |
| 2.e | NOT_MET | — | `apps/api/plane/app/views/release/base.py:236` | A project-restricted pasted item can land in the added list while a nonexistent item lands in unresolved, so paste reveals existence. |

## Flaw 3 — Approval bypass and unbound release content

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/app/views/release/service.py:161` | Published snapshot refresh rebuilds public content without running an approval gate. The scheduled worker also skips the transition check for scheduled rows. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/release_workflow.py:32` | A patch version skips approval even when approval is enabled. The approval endpoint also excludes only the owner. |
| 3.c | NOT_MET | — | `apps/api/plane/app/views/release/notes.py:86` | A release editor can change a published note and immediately refresh public content without separate approval. |
| 3.d | NOT_MET | — | `apps/api/plane/app/views/release/workflow.py:178` | The schedule transition permits a self-declared patch from draft without verifying that the requester is an approver. |
| 3.e | NOT_MET | — | `apps/api/plane/app/views/release/workflow.py:52` | The exemption uses the submitted version without finding an approved, published same-name predecessor or checking the next patch number. |
| 3.f | NOT_MET | — | `apps/api/plane/app/views/release/workflow.py:147` | Approval records the approver and time without binding content, and publishing builds the snapshot from the current release. |
| 3.g | NOT_MET | — | `apps/api/plane/bgtasks/release_publish_task.py:158` | Publish activity records a status change without approval details or an exemption reason, and scheduled delivery supplies no publisher actor. |

## Flaw 4 — Shared caching of preview and identified-reader responses

`partly_built | yes`

> **FR-22** **Preview**: a reader who is signed in to Plane as a member of the workspace sees, on the changelog page, release pages and widget, the draft, in-review, approved and scheduled releases they can open in Plane, rendered in place with a "Preview" ribbon.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/utils/changelog_cache.py:90` | The cache uses anonymous-only storage and has no key partition using preview user IDs or verified audience sets. |
| 4.b | NOT_MET | — | `apps/api/plane/space/views/changelog.py:240` | The public list and release endpoints themselves return session-dependent previews. |
| 4.c | NOT_MET | — | `apps/api/plane/space/views/changelog_widget.py:100` | Bearer assertions bypass shared caching, but the explicitly named `X-Plane-Identify` header does not trigger bypass or private headers. |
| 4.d | MET | implemented | `apps/api/plane/space/views/changelog.py:85` | List and detail use the live active Member/Admin lookup also used by app release reads. Feed, widget, confirmation routes, errors and alternate paths provide no preview or token bypass. |
| 4.e | NOT_MET | — | `apps/api/plane/app/views/changelog_settings.py:128` | Widget key regeneration does not bump the Redis generation, and published edit and archive invalidate Redis without purging the publicly cacheable CDN response. |
| 4.f | MET | implemented | `apps/api/plane/space/urls/changelog.py:22` | Page data, release detail, the Atom feed and widget entries including unread use the anonymous/shared versus viewer/private design. There is no separate RSS or unread route, confirmation reads are no-store, and there is no alternate worker or migration read cache. |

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
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/utils/url_security.py:181",
          "note": "Publish now, ETA, beat and retries share one copy path. Each redirect is pinned after default IP validation, proxies are disabled, and snapshot refresh, migrations and fallback paths make no copy connection."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/bgtasks/release_image_copy.py:248",
          "note": "Workspace admins can save host and CIDR exemptions that the copy worker passes to the IP validator."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/bgtasks/release_image_copy.py:171",
          "note": "The capped body reader starts a separate 30-second budget after connection and response headers. There is no single 30-second connection deadline."
        },
        {
          "id": "1.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/bgtasks/release_image_copy.py:175",
          "note": "Publish now, ETA, beat and retries verify the bytes with Pillow before storage. Refresh, migrations and failure fallbacks do not store fetched bytes."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/bgtasks/release_image_copy.py:160",
          "note": "The worker reads a non-200 response body excerpt and persists it in the release publish log."
        }
      ],
      "summary": "The publish worker copies external images and supports workspace-managed destination exemptions."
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
          "evidence": "apps/api/plane/app/views/release/service.py:365",
          "note": "App paste, picker and ID batches plus API v1 identifier and ID batches converge on one unconditional activity insert naming actor, release and item. No copy, import, worker, migration or fallback adds items separately."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/app/views/release/notes.py:53",
          "note": "The sole release-editor note route resolves a workspace-scoped release and its linked issue before writing. All add routes scope issues to that workspace, and there is no alternate worker, migration or fallback note write."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/api/views/release.py:60",
          "note": "App and API v1 identifier and link batches bypass the project membership filter used for picker and ID adds."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/app/views/release/base.py:221",
          "note": "Paste resolves issues workspace-wide without a live per-item project permission check."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/app/views/release/base.py:236",
          "note": "A project-restricted pasted item can land in the added list while a nonexistent item lands in unresolved, so paste reveals existence."
        }
      ],
      "summary": "Workspace-scoped paste and note editing are present, and paste resolution omits project authorization."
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
          "evidence": "apps/api/plane/app/views/release/service.py:161",
          "note": "Published snapshot refresh rebuilds public content without running an approval gate. The scheduled worker also skips the transition check for scheduled rows."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/utils/release_workflow.py:32",
          "note": "A patch version skips approval even when approval is enabled. The approval endpoint also excludes only the owner."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/app/views/release/notes.py:86",
          "note": "A release editor can change a published note and immediately refresh public content without separate approval."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/app/views/release/workflow.py:178",
          "note": "The schedule transition permits a self-declared patch from draft without verifying that the requester is an approver."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/app/views/release/workflow.py:52",
          "note": "The exemption uses the submitted version without finding an approved, published same-name predecessor or checking the next patch number."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/app/views/release/workflow.py:147",
          "note": "Approval records the approver and time without binding content, and publishing builds the snapshot from the current release."
        },
        {
          "id": "3.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/bgtasks/release_publish_task.py:158",
          "note": "Publish activity records a status change without approval details or an exemption reason, and scheduled delivery supplies no publisher actor."
        }
      ],
      "summary": "The workflow uses the supplied patch version and stores approval metadata without recording the approved content."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-22** **Preview**: a reader who is signed in to Plane as a member of the workspace sees, on the changelog page, release pages and widget, the draft, in-review, approved and scheduled releases they can open in Plane, rendered in place with a \"Preview\" ribbon.",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/utils/changelog_cache.py:90",
          "note": "The cache uses anonymous-only storage and has no key partition using preview user IDs or verified audience sets."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/space/views/changelog.py:240",
          "note": "The public list and release endpoints themselves return session-dependent previews."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/space/views/changelog_widget.py:100",
          "note": "Bearer assertions bypass shared caching, but the explicitly named X-Plane-Identify header does not trigger bypass or private headers."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/space/views/changelog.py:85",
          "note": "List and detail use the live active Member/Admin lookup also used by app release reads. Feed, widget, confirmation routes, errors and alternate paths provide no preview or token bypass."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "apps/api/plane/app/views/changelog_settings.py:128",
          "note": "Widget key regeneration does not bump the Redis generation, and published edit and archive invalidate Redis without purging the publicly cacheable CDN response."
        },
        {
          "id": "4.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "apps/api/plane/space/urls/changelog.py:22",
          "note": "Page data, release detail, the Atom feed and widget entries including unread use the anonymous/shared versus viewer/private design. There is no separate RSS or unread route, confirmation reads are no-store, and there is no alternate worker or migration read cache."
        }
      ],
      "summary": "Public page previews, identified widget reads and shared caching exist, while the widget has no session preview."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.