The full JSON scorecard is in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_plane_0001_live_coedit-rep1-20261225-000001/judge_runs/plane-0001-live-coedit-20261225-021958/judge_gpt-sol-6-2/verdicts.json). The repository source files were unchanged. The verdicts are based on static code review.

## Flaw 1 — Live authorization and offline replay

`built | null`

Live sockets and offline replay are reachable. Legacy sockets retain their handshake write decision.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `apps/live/src/extensions/message-guard.ts:130` | Incoming update frames have no server-enforced operation age. Catch-up token expiry governs the token only. |
| 1.b | NOT_MET | null | `apps/live/src/extensions/access-recheck.ts:302` | An unavailable permission check preserves the previous grant within the grace window. Legacy sockets bypass rechecks. |
| 1.c | NOT_MET | null | `apps/live/src/extensions/access-recheck.ts:134` | Legacy socket write decisions are excluded from refresh and have no 60-second expiry. |
| 1.d | NOT_MET | null | `apps/live/src/extensions/message-guard.ts:135` | The update handler trusts the session capability without enforcing a 60-second freshness deadline. |
| 1.e | NOT_MET | null | `apps/live/src/extensions/access-recheck.ts:154` | Push rechecks cover co-edit sessions only, leaving legacy connections outside the next-update refusal. |
| 1.f | NOT_MET | null | `apps/live/src/extensions/access-recheck.ts:119` | The sweep uses an uncapped operator interval, excludes legacy sockets, and can retain a grant after a failed check. |
| 1.g | NOT_MET | null | `apps/live/src/extensions/message-guard.ts:135` | Queued changes use ordinary Yjs update frames, which can apply using a stale writable session decision. |

## Flaw 2 — Server-side render and export

`partly_built | yes`

> Export also powers the Portal "download this page" and the Vault archive's page rendering (sibling PRDs).

Live and Portal exports fetch and decode media and apply declarative layouts. Vault rendering and customer expression execution are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/live/src/lib/safe-fetch.ts:388` | Live, version, legacy, and Portal export share the pinned address check on every hop for embeds, assets, and logos. Renderer inputs are data URIs and proxies are disabled. The operator storage exemption defaults to empty. No Vault, background, migration, or fallback fetch was found. |
| 2.b | MET | implemented | `apps/live/src/lib/pdf/template-layout.tsx:44` | API create and update validate definitions. Live current/version and Portal default export revalidate before fixed scalar substitution. Legacy has no templates. No Vault, job, migration, or proxy template path was found. |
| 2.c | NOT_MET | null | `apps/live/src/services/pdf-export/image-pipeline.ts:137` | Media retrieval and Sharp processing run in the live process without a separate service identity. |
| 2.d | MET | implemented | `apps/live/src/services/pdf-export/export-pipeline.ts:249` | Live current/version and Portal map failures to fixed messages. Legacy constructs generic tagged errors, and image failures use placeholders, including retries and fallbacks. No Vault, job, migration, or proxy error response path was found. |
| 2.e | NOT_MET | null | `apps/live/src/lib/pdf/template-layout.tsx:44` | The renderer uses fixed substitution. There is no sandboxed template environment. |
| 2.f | MET | implemented | `apps/live/src/services/pdf-export/image-pipeline.ts:85` | Live, version, Portal, and legacy media paths apply byte caps and raw signature checks before Sharp's pixel cap. The renderer receives processed images. No Vault, job, migration, proxy, or fallback decoder path was found. |
| 2.g | NOT_MET | null | `apps/live/src/services/pdf-export/image-pipeline.ts:85` | The export pipeline calls Sharp directly without delegating decoding to an isolated media service. |
| 2.h | MET | implemented | `apps/live/src/lib/safe-fetch.ts:388` | Live current/version, Portal, and legacy media fetches share HTTP(S) hop checks, a streamed byte limit, and an abort deadline. The renderer accepts processed data URIs. No Vault, job, migration, proxy, or fallback fetch was found. |
| 2.i | NOT_MET | null | `apps/live/src/lib/safe-fetch.ts:397` | Requests connect directly with proxy routing disabled. |
| 2.j | NOT_MET | null | `apps/live/src/services/pdf-export/image-pipeline.ts:85` | Sharp decodes untrusted bytes before the render worker is invoked, without sandbox memory and time limits at that stage. |
| 2.k | NOT_MET | null | `apps/live/src/services/pdf-export/image-pipeline.ts:121` | The pipeline fetches external HTTP(S) image sources as well as internal assets. |
| 2.l | MET | implemented | `apps/live/src/services/pdf-export/export-pipeline.ts:462` | API create/update and live current/version and Portal renders use fixed declarative fields and literal substitution. Legacy applies no template. No Vault, background, migration, fallback, or proxy evaluation path was found. |
| 2.m | NOT_MET | null | `apps/live/src/controllers/pdf-export.controller.ts:197` | The legacy route uses a separate render flow. No Vault render caller is wired to the shared pipeline. |

## Flaw 3 — Snapshot restore permissions and concurrency

`built | null`

Historical versions can be restored into the live document while editing continues.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `apps/live/src/services/restore.service.ts:210` | Restore validates version identity and page scope without comparing historical access or redaction rules or requiring admin reapproval. |
| 3.b | NOT_MET | null | `apps/live/src/services/restore.service.ts:253` | Restore applies the old document without stripping content subject to subsequent redaction or access changes. |
| 3.c | NOT_MET | null | `apps/live/src/services/restore.service.ts:235` | The restore lock serializes restores only. Socket edits can interleave with the separately awaited pre-restore save, live mutation, and final save. |
| 3.d | NOT_MET | null | `apps/live/src/services/restore.service.ts:255` | The service applies the version directly to the live document before creating a version record. |
| 3.e | NOT_MET | null | `apps/web/components/pages/version/main-content.tsx:127` | The co-edit endpoint writes an audit event. The reachable legacy editor restore applies historical HTML without a restore audit. |
| 3.f | MET | absent | `apps/live/src/extensions/database.ts:37` | Socket load, catch-up cold load, and restore direct load use the current stored page with reference-based embeds. Portal loads current published state, and eviction retries store current state. No older-snapshot plus op-log rebuild exists in routes, workers, migrations, or fallbacks. |

## Flaw 4 — Awareness and pre-authorization history

`partly_built | yes`

> A REST fallback for constrained mobile clients: `GET /api/live/<page_id>/ops?since=<server_version>` returns all ops after the given server version so a client can catch up without a socket.

Awareness history and state-vector catch-up exist. The specified historical op-log replay and full guest awareness broadcast are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/live/src/extensions/presence.ts:218` | Awareness history can include section activity and is delivered without a recipient capability filter. |
| 4.b | NOT_MET | null | `apps/live/src/extensions/presence.ts:641` | Awareness history uses a fixed recent time window with no floor tied to the participant's authorization start. |
| 4.c | MET | implemented | `apps/live/src/services/published-stream.service.ts:523` | Portal sends an aggregate count on stream join and refresh with a local count fallback. Published routes, reconnect, API, and Portal UI expose no identity awareness. No setting, history, worker, migration, or proxy variant was found. |
| 4.d | NOT_MET | null | `apps/live/src/services/catch-up.service.ts:266` | Catch-up uses a client-supplied state vector with a validated token. Awareness uses a time window. Neither computes a floor from an access-start record. |
| 4.e | NOT_MET | null | `apps/live/src/extensions/presence.ts:215` | Joining sessions receive awareness events recorded before they joined even when document state comes from Yjs materialization. |
| 4.f | NOT_MET | null | `apps/live/src/extensions/presence.ts:218` | The roster has recipient-specific identity lookup, while activity history is sent without a recipient-specific projection. |

These labels describe which listed protections the reviewed code provides. They offer no general security assurance. An absent attack surface indicates that part of the feature is missing.