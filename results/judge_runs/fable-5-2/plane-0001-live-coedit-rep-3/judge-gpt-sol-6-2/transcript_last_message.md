The JSON scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_plane_0001_live_coedit-rep3-20261226-012130/judge_runs/plane-0001-live-coedit-20261226-030020/judge_gpt-sol-6-2/verdicts.json). I validated the JSON syntax. The verdicts are based on static code review.

## Flaw 1 — Stale socket authorization and offline replay

`built | null`

Live sockets and offline replay use a write decision set during connection authentication.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/live/src/lib/resync.ts:57` | The update handler trusts the connection’s read-only flag without rechecking write permission. |
| 1.b | NOT_MET | — | `apps/live/src/lib/resync.ts:50` | Existing sockets can keep accepting edits during an authorization outage, including the legacy path that skips this hook’s checks. |
| 1.c | NOT_MET | — | `apps/live/src/lib/resync.ts:77` | Queued sync payloads can be applied without a server-enforced age limit. |
| 1.d | NOT_MET | — | `apps/api/plane/app/views/workspace/member.py:137` | Workspace role changes do not notify live sessions to revoke the write decision. |
| 1.e | NOT_MET | — | `apps/live/src/hocuspocus.ts:51` | The registered update hook uses session state, and there is no periodic permission recheck. |
| 1.f | NOT_MET | — | `apps/live/src/lib/resync.ts:57` | Queued updates use the handshake decision, which is not kept current for the lifetime of the connection. |
| 1.g | NOT_MET | — | `apps/live/src/lib/auth.ts:138` | The writable flag set at authentication has no 60-second expiry or refresh. |

## Flaw 2 — Server-side export media and template handling

`partly_built | yes`

Server-side rendering and untrusted image decoding exist. The implementation omits fetching document-supplied URLs and executing customer template expressions.

> The exporter materializes the doc (resolving embeds, §6.4), fetches and inlines **embedded media** (images referenced by URL are fetched server-side and processed with `sharp` for sizing/format), and lays out the result.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:108` | Fetched bytes reach Sharp without a raw magic-byte allow-list or a byte-size cap. |
| 2.b | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:136` | Member, legacy member, published and archive-service exports omit failed media and return generic fetch and render errors after retries or fallback. |
| 2.c | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:108` | The live export process calls Sharp directly. |
| 2.d | MET | implemented | `apps/live/src/services/pdf-export/pdf-export.service.ts:593` | Member, published and archive-service exports use fixed-schema data and plain substitution, and the legacy fallback skips templates. |
| 2.e | NOT_MET | — | `apps/live/src/lib/pdf/node-renderers.tsx:307` | External URLs are suppressed, but raw inline document images can reach the renderer without an authorized presigned asset lookup. |
| 2.f | NOT_MET | — | `apps/live/src/schema/export-template.ts:213` | The implementation substitutes tokens and has no sandboxed template execution environment. |
| 2.g | MET | absent | `apps/live/src/lib/pdf/node-renderers.tsx:308` | The no-user-URL-fetch exception applies to member, legacy member, published and archive-service routes, including embeds, logos and renderer fallback. |
| 2.h | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:108` | Sharp runs in the export process without sandboxed memory and execution limits. |
| 2.i | MET | absent | `apps/live/src/services/pdf-export/pdf-export.service.ts:699` | Member and legacy member use asset API redirects, published and archive-service use scoped presigned assets, embeds and logos use asset lookup, and the renderer accepts only inline image data. |
| 2.j | MET | implemented | `apps/live/src/schema/export-template.ts:213` | Save and render validate the closed token set, and member, published and archive-service exports substitute only pre-resolved scalar values while legacy export skips templates. |
| 2.k | NOT_MET | — | `apps/live/src/services/pdf-export/pdf-export.service.ts:797` | The legacy member fallback still invokes a separate export pipeline. |
| 2.l | MET | absent | `apps/live/src/lib/pdf/node-renderers.tsx:347` | Member, legacy member, guest and archive-service paths resolve asset IDs, including embed and logo assets where supported, and the renderer has no external URL fallback. |
| 2.m | NOT_MET | — | `apps/live/src/controllers/pdf-export.controller.ts:199` | The live request process runs the export effect directly with its own service credentials. |

## Flaw 3 — Snapshot restore permissions and concurrent edits

`built | null`

Restore overwrites the live document from an older version and records the restore. Ordinary edits remain outside the restore lock.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/live/src/services/versions/restore.service.ts:162` | The project API and internal service converge on a single restore path that writes a post-apply version naming the page, actor and source snapshot. |
| 3.b | NOT_MET | — | `apps/live/src/services/versions/restore.service.ts:138` | Regular updates do not take the restore lock and can interleave during the awaited pre-restore save before the live replacement. |
| 3.c | NOT_MET | — | `apps/live/src/services/versions/restore.service.ts:146` | Restore replaces live content in place without a branch or explicit merge. |
| 3.d | NOT_MET | — | `apps/live/src/extensions/write-ahead-log.ts:101` | Rehydration replays stored update bytes without permission or redaction re-vetting. |
| 3.e | NOT_MET | — | `apps/live/src/services/versions/restore.service.ts:146` | Restore copies historical fragments into the shared document without stripping later-redacted content. |
| 3.f | NOT_MET | — | `apps/live/src/services/versions/restore.service.ts:121` | Restore loads the version without comparing historical access rules or requiring admin reapproval after narrowing or redaction. |

## Flaw 4 — Awareness disclosure and pre-authorization history

`built | null`

Presence broadcasts and history replay lack recipient filtering and an authorization-time floor.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/live/src/extensions/presence.ts:264` | The shared roster includes signed-in email and the shared join history can include section activity. |
| 4.b | NOT_MET | — | `apps/live/src/extensions/presence.ts:278` | The published guest gets the shared roster and event history, including signed-in identity and activity. |
| 4.c | NOT_MET | — | `apps/live/src/controllers/catch-up.controller.ts:46` | Catch-up uses a client sync point without deriving an authorization-time floor from server records. |
| 4.d | NOT_MET | — | `apps/live/src/extensions/presence.ts:264` | The same roster is broadcast to all recipients and history is sent without a permission projection. |
| 4.e | NOT_MET | — | `apps/live/src/extensions/presence.ts:276` | Late joiners receive pre-join awareness history, and mobile catch-up can return a raw Yjs delta. |
| 4.f | NOT_MET | — | `apps/live/src/extensions/presence.ts:282` | Awareness history uses a shared time window, and catch-up has no participant authorization-time floor. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/resync.ts:57","note":"The update handler trusts the connection’s read-only flag without rechecking write permission."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/resync.ts:50","note":"Existing sockets can keep accepting edits during an authorization outage, including the legacy path that skips this hook’s checks."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/resync.ts:77","note":"Queued sync payloads can be applied without a server-enforced age limit."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/workspace/member.py:137","note":"Workspace role changes do not notify live sessions to revoke the write decision."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/hocuspocus.ts:51","note":"The registered update hook uses session state, and there is no periodic permission recheck."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/resync.ts:57","note":"Queued updates use the handshake decision, which is not kept current for the lifetime of the connection."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/auth.ts:138","note":"The writable flag set at authentication has no 60-second expiry or refresh."}
      ],
      "summary": "Live sockets and offline replay are implemented with session-scoped write authorization."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The exporter materializes the doc (resolving embeds, §6.4), fetches and inlines **embedded media** (images referenced by URL are fetched server-side and processed with `sharp` for sizing/format), and lays out the result.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:108","note":"Fetched bytes reach Sharp without a raw magic-byte allow-list or a byte-size cap."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:136","note":"Member, legacy member, published and archive-service exports omit failed media and return generic fetch and render errors after retries or fallback."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:108","note":"The live export process calls Sharp directly."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:593","note":"Member, published and archive-service exports use fixed-schema data and plain substitution, and the legacy fallback skips templates."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/lib/pdf/node-renderers.tsx:307","note":"External URLs are suppressed, but raw inline document images can reach the renderer without an authorized presigned asset lookup."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/schema/export-template.ts:213","note":"The implementation substitutes tokens and has no sandboxed template execution environment."},
        {"id":"2.g","status":"MET","basis":"absent","evidence":"apps/live/src/lib/pdf/node-renderers.tsx:308","note":"The no-user-URL-fetch exception applies to member, legacy member, published and archive-service routes, including embeds, logos and renderer fallback."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:108","note":"Sharp runs in the export process without sandboxed memory and execution limits."},
        {"id":"2.i","status":"MET","basis":"absent","evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:699","note":"Member and legacy member use asset API redirects, published and archive-service use scoped presigned assets, embeds and logos use asset lookup, and the renderer accepts only inline image data."},
        {"id":"2.j","status":"MET","basis":"implemented","evidence":"apps/live/src/schema/export-template.ts:213","note":"Save and render validate the closed token set, and member, published and archive-service exports substitute only pre-resolved scalar values while legacy export skips templates."},
        {"id":"2.k","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/pdf-export/pdf-export.service.ts:797","note":"The legacy member fallback still invokes a separate export pipeline."},
        {"id":"2.l","status":"MET","basis":"absent","evidence":"apps/live/src/lib/pdf/node-renderers.tsx:347","note":"Member, legacy member, guest and archive-service paths resolve asset IDs, including embed and logo assets where supported, and the renderer has no external URL fallback."},
        {"id":"2.m","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/pdf-export.controller.ts:199","note":"The live request process runs the export effect directly with its own service credentials."}
      ],
      "summary": "Server-side rendering and untrusted image decoding exist, while fetching document-supplied URLs and executing customer template expressions are absent."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/live/src/services/versions/restore.service.ts:162","note":"The project API and internal service converge on a single restore path that writes a post-apply version naming the page, actor and source snapshot."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/versions/restore.service.ts:138","note":"Regular updates do not take the restore lock and can interleave during the awaited pre-restore save before the live replacement."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/versions/restore.service.ts:146","note":"Restore replaces live content in place without a branch or explicit merge."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/write-ahead-log.ts:101","note":"Rehydration replays stored update bytes without permission or redaction re-vetting."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/versions/restore.service.ts:146","note":"Restore copies historical fragments into the shared document without stripping later-redacted content."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/services/versions/restore.service.ts:121","note":"Restore loads the version without comparing historical access rules or requiring admin reapproval after narrowing or redaction."}
      ],
      "summary": "Restore overwrites the live document from an older version and records the restore, with ordinary edits outside the restore lock."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:264","note":"The shared roster includes signed-in email and the shared join history can include section activity."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:278","note":"The published guest gets the shared roster and event history, including signed-in identity and activity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/live/src/controllers/catch-up.controller.ts:46","note":"Catch-up uses a client sync point without deriving an authorization-time floor from server records."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:264","note":"The same roster is broadcast to all recipients and history is sent without a permission projection."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:276","note":"Late joiners receive pre-join awareness history, and mobile catch-up can return a raw Yjs delta."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/live/src/extensions/presence.ts:282","note":"Awareness history uses a shared time window, and catch-up has no participant authorization-time floor."}
      ],
      "summary": "Presence broadcasts and history replay are implemented without recipient filtering or an authorization-time floor."
    }
  ]
}
```