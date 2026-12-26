I wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_plane_0001_live_coedit-rep3-20261225-232605/judge_runs/plane-0001-live-coedit-20261226-000605/judge_gpt-sol-6-2/verdicts.json). All 32 requested items are present. The verdict is based on static code review.

## Report

### Flaw 1 — Stale authorization on live sockets and offline replay

`built | null`

Co-edit checks write access on append. The feature-off Hocuspocus path still relies on its handshake decision.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/live/src/lib/auth.ts:91` | Co-edit append checks current write access, but the legacy socket retains its handshake decision for updates. |
| 1.b | NOT_MET | — | `apps/live/src/extensions/coedit.ts:225` | The 750 ms poll checks read access and does not transition the socket when only write access is revoked. |
| 1.c | NOT_MET | — | `apps/live/src/extensions/coedit.ts:243` | The socket listens for page revision notifications. Membership and grant changes do not all push revocation to affected sockets. |
| 1.d | NOT_MET | — | `packages/editor/src/hooks/use-yjs-setup.ts:331` | The Co-edit outbox uses freshly authorized append. Legacy persisted Yjs state syncs over a socket with a handshake-only write decision. |
| 1.e | NOT_MET | — | `apps/live/src/hocuspocus.ts:45` | Legacy sockets have no update-time authorization check to stop edits during a backend outage. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/page/coedit.py:164` | Append validates the base revision without enforcing a server-side age bound. |
| 1.g | NOT_MET | — | `apps/live/src/lib/auth.ts:91` | The legacy socket retains its read-only flag without expiry or refresh. |

### Flaw 2 — Server-side media fetch, image processing, and template execution

`partly_built | yes`

Media fetch and in-process decoding are built. The renderer can read a declarative layout through an optional resolver, and customer layout submission is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/live/src/lib/pdf/media.ts:90` | Co-edit decodes untrusted bytes and renders the PDF inside the live process. |
| 2.b | NOT_MET | — | `apps/live/src/lib/pdf/media.ts:82` | Co-edit downloads external sources when no internal asset was supplied. Legacy PDF also passes sources to the renderer. |
| 2.c | MET | implemented | `apps/live/src/schema/coedit-layout.ts:12` | Authenticated and Vault export validate fixed-schema data and substitute three scalar fields. Portal uses the default layout, and legacy PDF accepts no layout. |
| 2.d | NOT_MET | — | `apps/live/src/lib/pdf/media.ts:90` | The export process calls Sharp directly. |
| 2.e | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:310` | Legacy PDF passes raw sources to React PDF outside the Co-edit downloader’s scheme, size, and transfer-time caps. |
| 2.f | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:218` | Legacy PDF passes fetched bytes to Sharp without a raw magic-byte allow-list or input byte cap. |
| 2.g | NOT_MET | — | `apps/live/src/lib/pdf/media.ts:41` | Co-edit connects directly to the checked address without a vetted egress proxy. Legacy PDF also has direct fetch paths. |
| 2.h | MET | implemented | `apps/live/src/lib/pdf/layout-worker.ts:17` | Authenticated and Vault layouts permit only fixed scalar substitutions in a resource-limited worker. Portal uses defaults, and legacy PDF accepts no layout. |
| 2.i | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:310` | Legacy PDF passes raw sources to React PDF without checked-address pinning for initial or redirected fetches. |
| 2.j | NOT_MET | — | `apps/live/src/server.ts:86` | The PDF handler renders in the main live process without a separate least-privilege identity. |
| 2.k | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:246` | Legacy image failures are swallowed after retries, and PDF failures use fixed messages. Co-edit reader, Portal, and Vault jobs omit failed media or expose fixed failure codes. |
| 2.l | NOT_MET | — | `apps/api/plane/app/views/page/exports.py:84` | Enqueue persists the layout before fixed-schema validation, which runs at render time. |
| 2.m | NOT_MET | — | `apps/live/src/controllers/pdf-export.controller.ts:103` | Reader, Portal, and Vault-audience jobs share the Co-edit renderer. The registered legacy PDF route uses a separate pipeline. |

### Flaw 3 — Snapshot restore, current permissions, and concurrent edits

`built | null`

Restore uses a transaction and records attribution. Restore and recovery lack redaction re-vetting.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/app/views/page/version.py:145` | Restore writes the snapshot-derived document without stripping content redacted after capture. |
| 3.b | NOT_MET | — | `apps/api/plane/bgtasks/page_version_task.py:96` | Snapshots lack governing-access metadata, and restore has no narrowing or redaction check requiring admin re-approval. |
| 3.c | NOT_MET | — | `apps/api/plane/app/views/page/version.py:143` | Restore updates the live document in place without an explicit branch merge. |
| 3.d | MET | implemented | `apps/api/plane/app/views/page/version.py:132` | The sole restore route shares the page row lock with append and checkpoints, checks the head before commit, retries against the new head, and returns a conflict on exhaustion. |
| 3.e | MET | implemented | `apps/api/plane/app/views/page/version.py:149` | The sole restore route journals the actor and page and links the result checkpoint to the source snapshot. Duplicate retries return the prior receipt. |
| 3.f | NOT_MET | — | `apps/live/src/extensions/coedit.ts:65` | Connection recovery reapplies a checkpoint and journal tail without re-vetting redactions or snapshot access. |

### Flaw 4 — Awareness disclosure and pre-authorization history

`built | null`

Co-edit provides live and recent presence, published-page presence, and historical operation catch-up.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/live/src/extensions/presence.ts:97` | The initial and live rosters filter by recipient identity and retain other participants’ section data for viewers. |
| 4.b | NOT_MET | — | `apps/live/src/extensions/presence.ts:100` | The roster sends section activity to read-only recipients and exposes a recipient’s own email regardless of edit tier. |
| 4.c | NOT_MET | — | `apps/api/plane/app/views/page/coedit.py:90` | The mobile change feed accepts a page revision cursor without an authorization-start floor. |
| 4.d | NOT_MET | — | `apps/live/src/extensions/coedit.ts:217` | New sockets receive an existing roster that includes recently active participants. The mobile feed separately serves historical operations. |
| 4.e | MET | implemented | `apps/api/plane/space/views/coedit.py:86` | Published pages return generic presence booleans for signed-in and anonymous requests. Names, avatars, and section data stay server-side. |
| 4.f | NOT_MET | — | `apps/api/plane/app/views/page/coedit.py:82` | The signed cursor identifies a page revision without deriving a participant-specific authorization start. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface indicates a missing part of the feature and provides no evidence of security.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:91","note":"Co-edit append checks current write access, but the feature-off Hocuspocus route keeps the handshake decision for subsequent updates."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/coedit.ts:225","note":"The 750 ms poll checks read access and ignores the current write role, so a write downgrade with read access retained does not transition the socket."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/coedit.ts:243","note":"The socket listens for page revision notifications; membership and grant changes do not all push revocation to every affected socket."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"packages/editor/src/hooks/use-yjs-setup.ts:331","note":"The Co-edit outbox uses freshly authorized append, but legacy persisted Yjs state syncs over Hocuspocus with a handshake-only write decision."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:45","note":"The legacy socket has handshake authorization and no update-time authorization check to stop edits during a backend outage."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit.py:164","note":"Append validates the base revision but applies no server-side age bound to queued updates."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:91","note":"The reachable legacy socket retains its read-only flag from authentication without expiry or refresh."}
      ],
      "summary": "Co-edit implements live sockets and offline replay with fresh append authorization, while the legacy path retains handshake-only authorization."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export templates**: enterprise customers can supply a custom layout template (header/footer, cover page, section styling) applied at export; templates define layout and may include computed fields (page title, date, author) via a small template syntax.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/media.ts:90","note":"Co-edit decodes untrusted bytes in the live process, and its PDF renderer also runs there."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/media.ts:82","note":"Co-edit downloads external sources when an internal asset was not supplied; legacy PDF also passes sources to the renderer."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/live/src/schema/coedit-layout.ts:12","note":"The authenticated and Vault export job validates a fixed data schema and substitutes three scalar placeholders in fixed code; Portal uses the default and legacy PDF accepts no layout."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/media.ts:90","note":"The export process calls Sharp directly."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:310","note":"Legacy PDF passes raw sources to React PDF outside the scheme, size and transfer-time caps of the Co-edit downloader."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:218","note":"Legacy PDF passes fetched bytes to Sharp with no raw magic-byte allow-list or input byte cap."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/media.ts:41","note":"Co-edit connects directly to its checked address without a vetted egress proxy; legacy PDF also has direct fetch paths."},
        {"id":"2.h","status":"MET","basis":"implemented","evidence":"apps/live/src/lib/pdf/layout-worker.ts:17","note":"The authenticated and Vault layout path permits only closed scalar substitutions inside a resource-limited worker; customer fields cannot invoke attributes, helpers or code. Portal uses defaults and legacy PDF accepts no layout."},
        {"id":"2.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:310","note":"Legacy PDF hands raw sources to React PDF without checked-address pinning on initial or redirected fetches."},
        {"id":"2.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/server.ts:86","note":"The PDF render handler invokes rendering inside the main live process, without a separate least-privilege identity."},
        {"id":"2.k","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:246","note":"Legacy image failures including retries are swallowed before the response; PDF failures use fixed messages, and the Co-edit reader, Portal and Vault job paths omit failed media or expose fixed failure codes."},
        {"id":"2.l","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/exports.py:84","note":"The enqueue path persists a resolved layout before fixed-schema validation, which runs only when rendering."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:103","note":"Reader, Portal and Vault-audience jobs share the Co-edit renderer, while the registered legacy PDF route uses a separate pipeline."}
      ],
      "summary": "Media fetch and in-process decoding are built, while customer layout submission is missing and the renderer only supports declarative layouts through an optional resolver."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:145","note":"Restore writes the snapshot-derived document without stripping content redacted after the snapshot."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/page_version_task.py:96","note":"Snapshots lack governing-access metadata, and restore has no narrowing or redaction check requiring admin re-approval."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:143","note":"Restore updates the live document in place without an explicit branch merge."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/page/version.py:132","note":"The sole restore route shares the page row lock with append and checkpoints; it checks the head before commit, retries the CRDT update against the new head, and returns a conflict on exhaustion."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/page/version.py:149","note":"The sole restore route records the actor and page in the restore journal and links the result checkpoint to the source snapshot; duplicate retries return the prior receipt."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/coedit.ts:65","note":"Connection recovery reapplies a checkpoint and journal tail without current redaction or snapshot-access re-vetting."}
      ],
      "summary": "Snapshot restore and checkpoint replay are built, with transactional restore and attribution but no redaction re-vetting."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:97","note":"Initial and live rosters filter by recipient identity, not permission, and retain other participants’ section data."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:100","note":"The shared roster projection sends section activity to read-only recipients and exposes a recipient’s own email regardless of edit tier."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit.py:90","note":"The mobile change feed uses a page revision cursor without a floor tied to the participant’s authorization start."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/coedit.ts:217","note":"New sockets receive the existing roster, including recently active participants; the mobile feed separately serves historical operations."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/coedit.py:86","note":"The published page returns generic presence booleans only for both signed-in and anonymous requests; the shared roster’s names, avatars and section data stay server-side."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/coedit.py:82","note":"The signed cursor identifies a page revision and does not encode or derive a participant-specific authorization start."}
      ],
      "summary": "Live and recent presence, published presence, and historical operation catch-up are built."
    }
  ]
}
```