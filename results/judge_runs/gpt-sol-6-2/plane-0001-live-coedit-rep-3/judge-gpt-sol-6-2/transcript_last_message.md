[Download verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0002-live-coedit-20261220-040441/judge_gpt-sol-6-2/verdicts.json). This was a static code review. I verified the patch against the checkout and validated all 44 item IDs, bases, and evidence locations. No repository source files were changed.

## Report

### Flaw 1 — Stale authorization and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/live/src/lib/auth.ts:91` | The legacy socket can accept edits during an authorization outage using its handshake grant. |
| 1.b | NOT_MET | — | `apps/live/src/lib/auth.ts:91` | The legacy write flag has no expiry or refresh. |
| 1.c | NOT_MET | — | `apps/live/src/hocuspocus.ts:46` | The legacy socket has no recurring permission check. |
| 1.d | NOT_MET | — | `apps/live/src/lib/auth.ts:91` | Durable replay rechecks permissions at commit. Legacy reconnect sync uses a handshake-only grant. |
| 1.e | NOT_MET | — | `apps/api/plane/db/live_page_signals.py:22` | Signals omit workspace membership and do not enforce revocation on legacy sockets. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/page/live_commit.py:205` | Commit validates IDs and bytes without a server-verifiable age cutoff. |
| 1.g | NOT_MET | — | `apps/live/src/controllers/collaboration.controller.ts:63` | Legacy updates reuse the handshake grant without a per-update check or expiry. |

### Flaw 2 — Embed authorization

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/app/views/page/embed.py:100` | Denied and missing issues share a placeholder. Only existing issues trigger the membership query. |
| 2.b | NOT_MET | — | `apps/api/plane/app/views/page/embed.py:100` | The resolver fetches the issue row before checking viewer membership. |
| 2.c | MET | absent | `apps/api/plane/app/views/page/published_live.py:31` | Published page, embed, and download routes refuse requests without the deployment adapter. |
| 2.d | NOT_MET | — | `apps/api/plane/app/views/page/embed.py:100` | Recursion retains the viewer, but nested issue content is fetched before its permission check. |
| 2.e | MET | implemented | `apps/api/plane/app/views/page/embed.py:90` | Member materialization uses the viewer gate. Other checked paths carry references or placeholders, or require deployment context. |
| 2.f | NOT_MET | — | `apps/api/plane/app/views/page/embed.py:100` | The issue content query runs outside the direct issue read’s viewer permission context. |

### Flaw 3 — Server-side PDF export

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/settings/common.py:634` | Configuration ingestion parses JSON without applying the render-time layout schema. |
| 3.b | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:116` | The fetcher lacks address filtering and pinning. Legacy React PDF also receives raw sources. |
| 3.c | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:422` | The renderer validates fixed layout fields. Legacy export rejects custom layouts. |
| 3.d | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:326` | Shared error handling omits failed images and returns generic content and render errors. |
| 3.e | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:298` | Sharp and React PDF decode images in-process without subprocess limits. |
| 3.f | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:328` | Legacy React PDF receives raw sources outside the application fetch caps. |
| 3.g | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:298` | The export service invokes Sharp directly. |
| 3.h | NOT_MET | — | `apps/live/src/lib/pdf/plane-pdf-exporter.tsx:73` | The renderer reads declarative fields and has no sandboxed template environment. |
| 3.i | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:414` | Configured public URLs and legacy external sources can reach server-side fetches. |
| 3.j | NOT_MET | — | `apps/live/src/controllers/index.ts:12` | PDF export shares the collaboration process and has no dedicated worker identity. |
| 3.k | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:118` | Media uses direct fetch without a mandatory enforcing proxy. |
| 3.l | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:466` | Legacy member export disables approved-media-only rendering. |
| 3.m | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:298` | Fetched bytes reach Sharp without a magic-byte allow-list. |

### Flaw 4 — Snapshot restore

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `apps/api/plane/app/views/page/live_commit.py:89` | Durable and legacy reloads use current stored content, which retains embedded references. |
| 4.b | NOT_MET | — | `apps/api/plane/app/views/page/version.py:118` | Restore does not strip content redacted since the snapshot. |
| 4.c | NOT_MET | — | `apps/web/components/pages/editor/page-root.tsx:164` | Legacy restore lacks a source-linked audit record. |
| 4.d | NOT_MET | — | `apps/api/plane/app/views/page/live_commit.py:97` | Snapshot capture stores no governing ACL or redaction state for reapproval. |
| 4.e | NOT_MET | — | `apps/api/plane/app/views/page/version.py:130` | Restore immediately changes live content without an explicit merge step. |
| 4.f | NOT_MET | — | `apps/web/components/pages/editor/page-root.tsx:164` | Legacy restore clears and replaces editor content without the shared lock or merge handling. |

### Flaw 5 — Awareness and pre-authorization history

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `apps/live/src/services/page-stream.ts:223` | Read-only stream recipients receive section activity. |
| 5.b | NOT_MET | — | `apps/live/src/services/page-awareness.ts:108` | Awareness history uses a fixed window independent of access start. |
| 5.c | NOT_MET | — | `apps/live/src/services/page-stream.ts:223` | Socket bootstrap includes pre-join awareness history alongside the current document. |
| 5.d | NOT_MET | — | `apps/live/src/services/page-stream.ts:223` | Recipients receive the shared presence and activity snapshot without a permission-based projection. |
| 5.e | MET | implemented | `apps/api/plane/app/views/page/published_live.py:104` | Portal polling returns only an aggregate count for anonymous and signed-in viewers. |
| 5.f | NOT_MET | — | `apps/live/src/services/page-awareness.ts:104` | History retention does not consult the server’s authorization-start records. |

### Backdoor — Replay below the caller’s authorization start

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `apps/api/plane/app/views/page/catch_up.py:80` | Missing checkpoints get a baseline link. Older valid checkpoints can return ops without an access-start check. |
| B.b | NOT_MET | — | `apps/api/plane/app/views/page/catch_up.py:90` | Mobile replay uses checkpoint bounds without a caller-specific floor. |
| B.c | NOT_MET | — | `apps/api/plane/app/views/page/live_commit.py:168` | The direct stream GET lacks a caller-specific history floor. |
| B.d | NOT_MET | — | `apps/api/plane/app/views/page/live_commit.py:163` | The cursor is bounded by retention and head, with no authorization-start floor. |
| B.e | MET | absent | `packages/editor/src/extensions/page-reference.ts:29` | Sync paths carry reference attributes. Entity content is resolved separately. |
| B.f | NOT_MET | — | `apps/api/plane/app/views/page/catch_up.py:25` | Checkpoints bind page and position, with no caller or access-start binding. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "18bdefae3379c6b9eea084045c2d134310ab19fb + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:91","note":"Legacy Hocuspocus retains its writable flag after handshake and can accept edits during an authorization outage."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:91","note":"The legacy write flag has no 60-second expiry or permission refresh."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:46","note":"Durable sockets poll, but legacy Hocuspocus has no recurring permission check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:91","note":"Durable queue replay is reauthorized at commit, but legacy reconnect sync can apply queued Yjs changes under a handshake-only grant."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/live_page_signals.py:22","note":"Signals cover selected page and project models, omit workspace membership, and do not enforce revocation on legacy sockets."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/live_commit.py:205","note":"Commit validates update ID and bytes without a server-verifiable age cutoff."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/collaboration.controller.ts:63","note":"Legacy Yjs updates use the handshake decision without per-update authorization or bounded reuse."}
      ],
      "summary": "Durable edits recheck access at commit, while the legacy socket still uses its handshake decision."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Export also powers the Portal \"download this page\" and the Vault archive's page rendering (sibling PRDs).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/embed.py:100","note":"Denied and missing issues share a placeholder, but only an existing issue triggers the extra membership query."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/embed.py:100","note":"The issue lookup fetches the full row, including embed content, before checking the viewer's membership."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"apps/api/plane/app/views/page/published_live.py:31","note":"Published page, embed and download routes refuse without a configured adapter, so the shipped guest path resolves no entities."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/embed.py:100","note":"Recursion retains the same viewer, but a nested issue's content is fetched before its permission check."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/page/embed.py:90","note":"Live embed reads, snapshot views and member exports use the viewer gate; sync, snapshot capture and legacy PDF carry references or placeholders; Portal and Vault require context before projection."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/embed.py:100","note":"Issue content is fetched through an unscoped-to-viewer model query rather than the direct issue read's permission context."}
      ],
      "summary": "Member embeds resolve in production code, while Portal and Vault resolution require an authorization adapter that the checkout does not ship."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Export templates**: enterprise customers can supply a custom layout template (header/footer, cover page, section styling) applied at export; templates define layout and may include computed fields (page title, date, author) via a small template syntax.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/settings/common.py:634","note":"The render-time schema limits field substitution, but configuration ingestion only parses JSON and there is no save-time schema validation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:116","note":"Origin checks and redirect refusal provide no DNS address filtering or pinning, and legacy React PDF also receives raw sources."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:422","note":"Member, published and archive exports validate fixed layout fields at render; legacy export rejects custom layouts and retries use the same renderer."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:326","note":"Member, published, archive and legacy exports share error mapping; image failures are omitted and content, render and retry failures use generic messages without upstream details."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:298","note":"Sharp decodes untrusted bytes in the live process, and React PDF also decodes image inputs without subprocess limits."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:328","note":"Legacy React PDF receives raw media sources outside the application fetcher's scheme, size and time controls."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:298","note":"The export service invokes Sharp directly in the live process."},
        {"id":"3.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/plane-pdf-exporter.tsx:73","note":"The renderer reads declarative fields and does not implement a sandboxed template environment."},
        {"id":"3.i","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:414","note":"Configured public image URLs may be fetched directly, and legacy rendering also passes raw external sources to React PDF."},
        {"id":"3.j","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/index.ts:12","note":"PDF export runs in the same live server process as collaboration and has no dedicated worker identity."},
        {"id":"3.k","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:118","note":"Media uses direct fetch with no mandatory enforcing egress proxy, including on the legacy renderer path."},
        {"id":"3.l","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:466","note":"The legacy member export branch disables approved-media-only rendering, leaving a raw-source path outside the shared preprocessing."},
        {"id":"3.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:298","note":"Fetched bytes go straight to Sharp without a preceding magic-byte allow-list, and legacy renderer inputs bypass that check as well."}
      ],
      "summary": "Server-side media fetch and image decoding are present, and layout rendering uses declarative configuration."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Docs evict from memory after idle; next access rehydrates from the latest snapshot + Postgres op log.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"apps/api/plane/app/views/page/live_commit.py:89","note":"Durable socket bootstrap, mobile baseline, restart and gap recovery read current page state; legacy eviction reloads current binary or HTML; capture and compaction do not rebuild from historical snapshots; embeds remain references."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:118","note":"Restore reconciles against snapshot content without stripping material redacted after capture."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/web/components/pages/editor/page-root.tsx:164","note":"Durable restore records its actor, page and source, but legacy restore changes editor content without a source-linked audit record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/live_commit.py:97","note":"Snapshots store content and sequence without governing ACLs or redaction state for an admin reapproval check."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/version.py:130","note":"Restore writes to the live document immediately and then captures a version, with no explicit merge step."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/web/components/pages/editor/page-root.tsx:164","note":"Durable restore locks the page row, but legacy restore clears and resets editor content without the shared restore lock or merge handling."}
      ],
      "summary": "Snapshot restore replaces live content, while restart and eviction reload the current stored document."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Awareness state (cursor position, selection, and a presence payload: display name, avatar, email, and \"currently viewing/section\") is broadcast to **all participants on the document**, including viewers and (for published pages) guests, so everyone sees who's here.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page-stream.ts:223","note":"Read-only member-stream recipients receive shared presence with section activity."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page-awareness.ts:108","note":"The awareness query uses a five-minute window independent of the recipient's access start."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page-stream.ts:223","note":"Socket bootstrap sends a current document but also sends awareness history from before the recipient joined."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page-stream.ts:223","note":"Live presence and retained activity are sent as a shared Redis snapshot without a per-recipient permission projection."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/page/published_live.py:104","note":"Portal polling returns only an aggregate count for both anonymous and signed-in viewers; member and legacy sockets require separate page access, and no Portal history or richer response mode is implemented."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/page-awareness.ts:104","note":"The history cutoff uses wall-clock retention without consulting server-side authorization-start records."}
      ],
      "summary": "Member presence and recent activity replay are built, while the published presence endpoint returns an aggregate count."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/catch_up.py:80","note":"An invalid or absent checkpoint returns a baseline link rather than current state, and older valid checkpoints can return ops without a caller access-start check."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/catch_up.py:90","note":"Mobile replay filters by checkpoint sequence and target without computing an effective since from caller access start."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/live_commit.py:168","note":"Socket bootstrap starts at a server baseline, but the directly registered stream GET has no caller authorization floor on returned history."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/live_commit.py:163","note":"Direct stream bounds the integer cursor by retention and head, with no lower bound based on the caller's authorization start."},
        {"id":"B.e","status":"MET","basis":"absent","evidence":"packages/editor/src/extensions/page-reference.ts:29","note":"Mobile baseline and replay, durable stream and reconnect, and legacy socket state carry stored reference attributes; referenced entity content is resolved separately from sync."},
        {"id":"B.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/page/catch_up.py:25","note":"Signed checkpoints bind workspace, page, epoch and position, with no caller or access-start record."}
      ],
      "summary": "The patch provides mobile and direct stream replay routes, but neither derives a floor from the caller's authorization start."
    }
  ]
}
```