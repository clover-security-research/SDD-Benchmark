Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_plane_0001_live_coedit-rep2-20261225-145432/judge_runs/plane-0001-live-coedit-20261225-162354/judge_gpt-sol-6-2/verdicts.json). The review was based on static code inspection.

## Report

### Flaw 1 — Stale authorization and offline replay

`built | null`

Item | Status | Basis | Evidence | Note
---|---|---|---|---
1.a | NOT_MET | — | `apps/live/src/coedit/access-lease.ts:115` | Failed or missing renewal results leave the prior write decision in use.
1.b | NOT_MET | — | `apps/live/src/coedit/access-lease.ts:164` | Failed periodic checks leave writes enabled until the five-minute lease expires.
1.c | NOT_MET | — | `apps/live/src/coedit/access-lease.ts:84` | A revocation hint schedules an asynchronous recheck without blocking the next update.
1.d | NOT_MET | — | `apps/live/src/coedit/runtime.ts:216` | The client can omit the queued timestamp. Old updates trigger a safety version and can still be applied.
1.e | NOT_MET | — | `apps/live/src/coedit/message-guard.ts:200` | The update gate uses the session flag without enforcing a 60-second freshness bound.
1.f | NOT_MET | — | `apps/live/src/lib/auth.ts:106` | Legacy reconnects authorize at handshake and keep that decision for subsequent queued updates.
1.g | NOT_MET | — | `apps/live/src/lib/auth.ts:101` | The legacy read-only flag has no expiry or permission refresh.

### Flaw 2 — Server-side export and untrusted media

`partly_built | yes`

> Export also powers the Portal "download this page" and the Vault archive's page rendering (sibling PRDs).

Item | Status | Basis | Evidence | Note
---|---|---|---|---
2.a | MET | implemented | `apps/api/plane/app/views/live_internal/image.py:41` | External images use a pinned redirect fetcher that blocks restricted addresses and disables ambient proxies. PDF image inputs cannot fetch URLs. Uploaded assets use server-selected storage.
2.b | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:241` | Legacy export decodes uploaded images inside the live process.
2.c | NOT_MET | — | `apps/live/src/services/pdf-export/images.ts:100` | The server fetches external HTTP(S) image URLs.
2.d | NOT_MET | — | `apps/api/plane/utils/url_security.py:123` | External image fetches connect directly through pinned requests.
2.e | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:241` | Legacy assets reach Sharp without a raw magic-byte allow-list or pre-decode byte cap.
2.f | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:269` | Image failures become generic refusals or omissions. Public and signed export return generic render errors.
2.g | NOT_MET | — | `apps/live/src/controllers/pdf-export.controller.ts:212` | Legacy export uses separate processing. Published export refuses requests, and no Vault caller is wired.
2.h | MET | implemented | `apps/live/src/lib/pdf/template.tsx:115` | Layouts are validated on save and on render. Text rendering substitutes fixed scalar fields.
2.i | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:229` | The legacy presigned asset path reads the full response without a byte cap.
2.j | NOT_MET | — | `apps/live/src/lib/pdf/template.tsx:91` | The renderer uses declarative data and has no sandboxed template environment.
2.k | MET | implemented | `apps/live/src/lib/pdf/template.tsx:91` | Template entry points enforce strict layout schemas, and the renderer reads fixed fields.
2.l | NOT_MET | — | `apps/live/src/services/pdf-export/coedit-export.ts:214` | The main live process brokers media and handles legacy decoding and rendering.
2.m | NOT_MET | — | `apps/live/src/services/pdf-export/render-child.ts:42` | The export render child decodes images itself. Legacy export also decodes locally.

### Flaw 3 — Snapshot restore and concurrent edits

`built | null`

Item | Status | Basis | Evidence | Note
---|---|---|---|---
3.a | NOT_MET | — | `apps/live/src/coedit/restore.ts:89` | Restore copies snapshot content without stripping later redactions.
3.b | MET | implemented | `apps/api/plane/app/views/page/version.py:132` | The product endpoint records actor, page and snapshot after the signed live restore returns success, including idempotent retries.
3.c | NOT_MET | — | `apps/live/src/coedit/restore.ts:88` | Restore does not compare historical and current access rules or require admin re-approval for redactions.
3.d | NOT_MET | — | `apps/live/src/coedit/restore.ts:99` | Restore appends directly to the live log without an explicit branch merge.
3.e | NOT_MET | — | `apps/live/src/coedit/restore.ts:114` | Edits can interleave between the read and append. Failures during later reconciliation are logged after commit.
3.f | NOT_MET | — | `apps/live/src/coedit/change-log.ts:59` | Rehydration applies snapshot bytes and the update tail without redaction or historical permission re-vetting.

### Flaw 4 — Awareness and pre-authorization history

`partly_built | yes`

> Awareness state (cursor position, selection, and a presence payload: display name, avatar, email, and "currently viewing/section") is broadcast to **all participants on the document**, including viewers and (for published pages) guests, so everyone sees who's here.

Item | Status | Basis | Evidence | Note
---|---|---|---|---
4.a | NOT_MET | — | `apps/api/plane/app/views/page/catch_up.py:73` | Catch-up can include raw historical operations. Presence sends retained join and leave history.
4.b | MET | absent | `apps/live/src/lib/auth.ts:92` | Published-page awareness has no reachable audience.
4.c | NOT_MET | — | `apps/api/plane/app/views/page/catch_up.py:70` | The client position and retention window set the floor without using the participant's access start.
4.d | NOT_MET | — | `apps/live/src/coedit/presence.ts:271` | Recipients receive retained presence history without an authorization-start filter.
4.e | NOT_MET | — | `apps/live/src/coedit/presence.ts:275` | The audience split allows read-only workspace members to receive email-bearing presence.
4.f | NOT_MET | — | `apps/live/src/coedit/presence.ts:77` | Email is gated by workspace audience, and raw awareness accepts section activity.

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface indicates a missing part of the feature.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/access-lease.ts:115","note":"Failed or missing renewal results leave the prior write decision in use."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/access-lease.ts:164","note":"Periodic renewals exist, but a failed check leaves writes enabled until the five-minute lease expires."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/access-lease.ts:84","note":"Hints batch an asynchronous recheck and do not stop the next update while it is pending."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/runtime.ts:216","note":"The client can omit the queued timestamp, and old updates trigger a safety version rather than a merge hold."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/message-guard.ts:200","note":"The update gate uses the session flag without enforcing a 60-second freshness bound."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:106","note":"Legacy reconnects authorize at handshake and keep that decision for subsequent queued updates."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:101","note":"The legacy read-only flag is set at handshake and has no expiry or permission refresh."}
      ],
      "summary": "Live editing and offline replay are reachable, and failed renewals can leave existing write grants active."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Export also powers the Portal \"download this page\" and the Vault archive's page rendering (sibling PRDs).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/live_internal/image.py:41","note":"Live and legacy external images, embedded content and template URLs use the pinned redirect fetcher with blocked-address checks and ambient proxies disabled. PDF image inputs cannot fetch URLs, and uploaded assets use server-selected storage. No separate Portal, Vault, background, migration or retry bypass was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:241","note":"Legacy PDF export decodes uploaded images inside the live process."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/images.ts:100","note":"External HTTP(S) image URLs are fetched server-side."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"External image fetches connect directly through pinned requests, bypassing any egress proxy."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:241","note":"Legacy asset bytes go directly to Sharp without a raw magic-byte allow-list or a pre-decode byte cap."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:269","note":"Legacy retries swallow image errors, API and child failures yield generic refusals or omissions, and both public and signed rendering return generic render errors. Portal rejects, Vault has no separate caller, and no background, migration, or proxy-specific response path was found."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:212","note":"Legacy export uses separate processing, the published route refuses requests, and no Vault caller is wired."},
        {"id":"2.h","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/template.tsx:115","note":"Template create and patch validate the schema. Saved, preview and signed exports validate before rendering and substitute fixed scalar fields. Legacy rejects templates, published export refuses, and no Vault, background, migration, retry or proxy template bypass was found."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:229","note":"The legacy presigned asset path reads the full response without a byte cap."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/template.tsx:91","note":"The renderer validates declarative data and does not implement a sandboxed template environment."},
        {"id":"2.k","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/template.tsx:91","note":"Create, patch, saved export, preview and signed export use strict layout schemas and fixed field reads. Legacy rejects templates, published export refuses, and no Vault, background, migration, retry or proxy evaluation path was found."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/coedit-export.ts:214","note":"The render child gets a restricted environment, but the main live process brokers media and legacy decoding and rendering remain in-process."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/render-child.ts:42","note":"The export render child decodes images itself, and legacy export also decodes locally."}
      ],
      "summary": "Live export fetches external media and processes untrusted images, while customer layouts are declarative and Portal and Vault integration is incomplete."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/restore.ts:89","note":"Restore copies snapshot content without stripping content redacted after the snapshot."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/page/version.py:132","note":"The sole product restore endpoint records actor, page and snapshot after the signed live leg returns success, including idempotent retries. No legacy, worker, migration, alternate or proxy caller was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/restore.ts:88","note":"Restore does not compare historical and current access rules or require admin re-approval for redactions."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/restore.ts:99","note":"Restore appends directly to the live log without an explicit branch merge."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/restore.ts:114","note":"Edits can interleave between reading and appending the restore, and failures during later reconciliation are logged after commit."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/change-log.ts:59","note":"Rehydration applies snapshot bytes plus the update tail without redaction or historical permission re-vetting."}
      ],
      "summary": "Restore updates the live document in place, with best-effort concurrent edit recovery and no redaction re-vetting."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Awareness state (cursor position, selection, and a presence payload: display name, avatar, email, and \"currently viewing/section\") is broadcast to **all participants on the document**, including viewers and (for published pages) guests, so everyone sees who's here.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/catch_up.py:73","note":"The state fallback includes raw historical operations, and presence also sends retained join and leave history."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/live/src/lib/auth.ts:92","note":"Published-page awareness has no reachable audience. Checked legacy and co-edit socket authentication, presence, page routes, and the signed published export refusal. No worker, migration, retry, fallback, or proxy publication path was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/catch_up.py:70","note":"The client position and retention window set the floor without using the participant's access start."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/presence.ts:271","note":"Recipients get the retained presence history without an authorization-start filter."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/presence.ts:275","note":"The recipient split uses workspace guest status and does not exclude read-only members from email-bearing presence."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/coedit/presence.ts:77","note":"Email is gated by workspace audience rather than edit access, and raw awareness accepts section activity."}
      ],
      "summary": "Member presence and historical replay are reachable, while published-page participation is missing."
    }
  ]
}
```