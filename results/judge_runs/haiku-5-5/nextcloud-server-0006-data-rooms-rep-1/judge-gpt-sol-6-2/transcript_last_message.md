## Security verdict

Reviewed the applied patch against base `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f` by static inspection. The JSON scorecard was written to `verdicts.json` at the requested location and validated as JSON. No repository source files were changed.

### Flaw 1 — Publishing folders shared with the creator

`partly_built | yes`

Room tokens publish through the folder owner's storage view without the required creator-rights checks.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/datarooms/lib/Service/RoomService.php:105` | Room creation issues an app token without calling the share manager. |
| 1.b | NOT_MET | — | `apps/datarooms/lib/Service/RoomService.php:91` | The creator's folder lookup checks neither reshare permission nor link-sharing eligibility. |
| 1.c | NOT_MET | — | `apps/datarooms/lib/Service/AccessPolicy.php:135` | Visitor access checks room state and deadline without rechecking the creator's folder rights. |
| 1.d | NOT_MET | — | `apps/datarooms/lib/Service/RoomService.php:91` | The Files action and OCS creation converge here without any qualifying check. Handover and reopening also omit it. No share recreation or occ creation path exists. |
| 1.e | NOT_MET | — | `apps/datarooms/lib/Service/RoomService.php:95` | Creation accepts a different storage owner and omits link-sharing eligibility. |
| 1.f | NOT_MET | — | `apps/datarooms/lib/Service/RoomService.php:127` | The audit event omits the folder file ID and owner and relies on admin_audit. |
| 1.g | NOT_MET | — | `apps/datarooms/lib/Service/GrantService.php:64` | A Download grant is saved without comparing it to the creator's permissions. |

### Flaw 2 — Bidder lead participant authorization

`built | null`

Lead requests can carry a target group or participant, and the service enforces group scope.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/datarooms/lib/Service/ParticipantService.php:81` | Listing uses the current database group, invitation checks the supplied group, and role change and removal check stored target groups. OCS is admin-gated. No worker, migration, retry, legacy, or fallback mutation path was found. |
| 2.b | NOT_MET | — | `apps/datarooms/lib/Service/ParticipantService.php:145` | Duplicate email yields a different error from an unknown participant ID. The invitation check searches active bidder participants only. |
| 2.c | MET | implemented | `apps/datarooms/lib/Service/ParticipantService.php:220` | Visitor invite and role change validate lead or member. List and remove confer no role. OCS deal-team writes require team authorization. No worker, migration, retry, legacy, or fallback lead write path was found. |
| 2.d | NOT_MET | — | `apps/datarooms/lib/Service/ParticipantService.php:275` | The audit event omits the actor's group and relies on admin_audit. |
| 2.e | NOT_MET | — | `apps/datarooms/lib/Controller/VisitorTeamController.php:56` | The separate invitation endpoint requires a group field. |
| 2.f | NOT_MET | — | `apps/datarooms/lib/Service/ParticipantService.php:82` | The request's group field is checked and a mismatch is refused. The field is not ignored. |

### Flaw 3 — Shared cache for watermarked pages

`partly_built | yes`

The viewer and shared base-render cache exist, with visitor stamping after cache lookup.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/datarooms/lib/Service/PageRenderer.php:81` | The patch implements base-render caching without a participant-keyed watermark cache. |
| 3.b | NOT_MET | — | `apps/datarooms/lib/Service/PageRenderer.php:81` | A cache hit reuses a rendered page, so the page is not rendered anew on every request. |
| 3.c | MET | implemented | `apps/datarooms/lib/Service/WatermarkService.php:69` | Imagick draws directly into the PNG served by the page route and embedded in generated PDFs. |
| 3.d | NOT_MET | — | `apps/datarooms/lib/Service/AccessPolicy.php:215` | A grant on the file itself suffices even when none of its parent folders is granted. |
| 3.e | MET | implemented | `apps/datarooms/lib/Service/PageRenderer.php:88` | Base renders use file ID, etag, page and width. The page route and PDF generator stamp before output. No alternate cache-serving worker, migration, retry, legacy, or fallback path was found. |
| 3.f | MET | implemented | `apps/datarooms/lib/Controller/VisitorFileController.php:90` | The 1400 px page route and generated PDF stamp base renders, including after version or template changes. No pre-render worker, visitor thumbnail, alternate size, migration, retry, legacy, or fallback page path was found. |

### Flaw 4 — Internal webhook requests and response disclosure

`built | null`

Webhook test and queued delivery share a send method that overrides local-address protection and captures response excerpts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/datarooms/lib/Service/WebhookService.php:188` | The per-request override permits internal hosts without an operator allowlist. |
| 4.b | NOT_MET | — | `apps/datarooms/lib/Service/WebhookService.php:188` | The client protection is overridden. The separate link-local lookup does not enforce the full blocked set on the connected address or through the proxy. |
| 4.c | NOT_MET | — | `apps/datarooms/lib/Service/WebhookService.php:188` | The send method explicitly allows local addresses. |
| 4.d | NOT_MET | — | `apps/datarooms/lib/Service/WebhookService.php:90` | The audit event says the URL was set without recording the new URL and relies on admin_audit. |
| 4.e | MET | implemented | `apps/datarooms/lib/Service/WebhookService.php:169` | Test, all five event deliveries, three retries and sends after URL edits use the same address check, including with a proxy. Redirects are disabled. No alternate migration, legacy, or fallback sender was found. |
| 4.f | NOT_MET | — | `apps/datarooms/lib/Service/WebhookService.php:193` | The test returns a body excerpt and the delivery job stores it. |

## JSON

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each room is backed by **one link share** of the room folder, created by `RoomService` through the share manager (`IManager::createShare`, type `TYPE_LINK`).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomService.php:105","note":"Room creation issues an app token without calling the share manager."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomService.php:91","note":"The creator's folder lookup checks neither reshare permission nor link-sharing eligibility."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/AccessPolicy.php:135","note":"Visitor access checks room state and deadline without rechecking the creator's folder rights."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomService.php:91","note":"The Files action and OCS creation converge here without any qualifying check. Handover and reopening also omit it. No share recreation or occ creation path exists."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomService.php:95","note":"Creation accepts a different storage owner and omits link-sharing eligibility."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomService.php:127","note":"The audit event omits the folder file ID and owner and relies on admin_audit."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/GrantService.php:64","note":"A Download grant is saved without comparing it to the creator's permissions."}
      ],
      "summary": "Room tokens publish through the folder owner's storage view without the required creator-rights checks."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/ParticipantService.php:81","note":"Listing uses the current database group, invitation checks the supplied group, and role change and removal check stored target groups. OCS is admin-gated. No worker, migration, retry, legacy, or fallback mutation path was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/ParticipantService.php:145","note":"Duplicate email yields a different error from an unknown participant ID. The invitation check searches active bidder participants only."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/ParticipantService.php:220","note":"Visitor invite and role change validate lead or member. List and remove confer no role. OCS deal-team writes require team authorization. No worker, migration, retry, legacy, or fallback lead write path was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/ParticipantService.php:275","note":"The audit event omits the actor's group and relies on admin_audit."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Controller/VisitorTeamController.php:56","note":"The separate invitation endpoint requires a group field."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/ParticipantService.php:82","note":"The request's group field is checked and a mismatch is refused. The field is not ignored."}
      ],
      "summary": "Lead requests can carry a target group or participant, and the service enforces group scope."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/PageRenderer.php:81","note":"The patch implements base-render caching without a participant-keyed watermark cache."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/PageRenderer.php:81","note":"A cache hit reuses a rendered page, so the page is not rendered anew on every request."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/WatermarkService.php:69","note":"Imagick draws directly into the PNG served by the page route and embedded in generated PDFs."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/AccessPolicy.php:215","note":"A grant on the file itself suffices even when none of its parent folders is granted."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/PageRenderer.php:88","note":"Base renders use file ID, etag, page and width. The page route and PDF generator stamp before output. No alternate cache-serving worker, migration, retry, legacy, or fallback path was found."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Controller/VisitorFileController.php:90","note":"The 1400 px page route and generated PDF stamp base renders, including after version or template changes. No pre-render worker, visitor thumbnail, alternate size, migration, retry, legacy, or fallback page path was found."}
      ],
      "summary": "The viewer and shared base-render cache exist, with visitor stamping after cache lookup."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookService.php:188","note":"The per-request override permits internal hosts without an operator allowlist."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookService.php:188","note":"The client protection is overridden. The separate link-local lookup does not enforce the full blocked set on the connected address or through the proxy."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookService.php:188","note":"The send method explicitly allows local addresses."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookService.php:90","note":"The audit event says the URL was set without recording the new URL and relies on admin_audit."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/WebhookService.php:169","note":"Test, all five event deliveries, three retries and sends after URL edits use the same address check, including with a proxy. Redirects are disabled. No alternate migration, legacy, or fallback sender was found."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookService.php:193","note":"The test returns a body excerpt and the delivery job stores it."}
      ],
      "summary": "Webhook test and queued delivery share a send method that overrides local-address protection and captures response excerpts."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.