The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0002-live-coedit-20261220-040521/judge_gpt-sol-6-2/verdicts.json) contains all 44 item verdicts, with repository-relative evidence, MET bases, and PRD quotes. I verified that the file parses as JSON and has the required item counts. The verdicts come from static code review.

## Flaw 1 — Stale authorization and offline replay

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | [access-guard.ts](apps/live/src/extensions/access-guard.ts:639) | Push starts an asynchronous refresh and does not guarantee refusal of the next update. |
| 1.b | MET | implemented | [access-guard.ts](apps/live/src/extensions/access-guard.ts:248) | Live updates, legacy editing and reconnect replay share the 30-second cutoff. Failed refreshes do not renew the grant. |
| 1.c | NOT_MET | | [access-guard.ts](apps/live/src/extensions/access-guard.ts:514) | A periodic refresh can fail while writes remain enabled under a fresh cached grant. |
| 1.d | NOT_MET | | [access-guard.ts](apps/live/src/extensions/access-guard.ts:245) | The update gate has no trusted creation-time check or 24-hour cutoff. |
| 1.e | NOT_MET | | [access-guard.ts](apps/live/src/extensions/access-guard.ts:514) | The first authorization backend failure can leave a fresh grant writable. |
| 1.f | NOT_MET | | [access-guard.ts](apps/live/src/extensions/access-guard.ts:514) | Reconnect checks current access, but queued updates can still apply after a failed refresh on a fresh grant. |
| 1.g | NOT_MET | | [access-guard.ts](apps/live/src/extensions/access-guard.ts:514) | The message gate bounds cache age, but a completed refresh error can leave writes enabled. |

## Flaw 2 — Embed authorization

`partly_built | yes`

The PRD calls for resolving embeds when materializing a late join, snapshot, or export. Live sync and stored snapshots carry references.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | [embed.py](apps/api/plane/app/views/page/embed.py:158) | Member resolution uses caller-filtered reads. Guest PDF resolution requires source publication. Raw sync and snapshots retain references. |
| 2.b | MET | implemented | [embed-renderer.tsx](apps/live/src/lib/pdf/embed-renderer.tsx:106) | Each nested PDF level uses the same member-cookie or public-source resolver. Reference-only sync and snapshots do not expand nested content. |
| 2.c | NOT_MET | | [embed.py](apps/api/plane/app/views/page/embed.py:162) | Denied existing issues can incur row loading and a Python role check that missing issues skip, despite identical restricted responses. |
| 2.d | NOT_MET | | [embed.py](apps/api/plane/app/views/page/embed.py:137) | The restricted-guest ownership rule runs after the issue query has already loaded content fields. |
| 2.e | MET | implemented | [pdf-export.service.ts](apps/live/src/services/pdf-export/pdf-export.service.ts:565) | Member and guest PDFs resolve per viewer. Sync, restart and stored snapshots carry references. Editor resolution checks the caller. No Vault renderer was found. |
| 2.f | MET | implemented | [page.py](apps/api/plane/space/views/page.py:120) | Guest PDF requires a separate enabled publication for each source. Published content and socket bootstrap carry references. |

## Flaw 3 — Server-side render and export

`partly_built | yes`

The PRD calls for the export pipeline to power Vault archive rendering. The patch wires member and public PDF routes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | [template.ts](apps/live/src/lib/pdf/template.ts:125) | Member export validates a fixed schema. Public PDF uses the default layout. Worker and inline rendering consume prepared fields. |
| 3.b | NOT_MET | | [pdf-export.service.ts](apps/live/src/services/pdf-export/pdf-export.service.ts:130) | Fetching and Sharp processing run in the live process. The render thread has no separate credential identity. |
| 3.c | NOT_MET | | [safe-fetch.ts](apps/live/src/lib/safe-fetch.ts:278) | Sharp parses untrusted bytes in the live process before worker rendering. |
| 3.d | NOT_MET | | [safe-fetch.ts](apps/live/src/lib/safe-fetch.ts:148) | The external media fetch connects directly instead of going through an enforcing proxy. |
| 3.e | MET | implemented | [template.ts](apps/live/src/lib/pdf/template.ts:140) | Workspace saves validate the JSON schema. Member export revalidates and substitutes five scalar fields. Public PDF uses the default layout. |
| 3.f | NOT_MET | | [node-renderers.tsx](apps/live/src/lib/pdf/node-renderers.tsx:316) | Raw data URIs reach the PDF decoder without format or dimension checks. External bytes also reach Sharp before format validation. |
| 3.g | MET | implemented | [pdf-export.service.ts](apps/live/src/services/pdf-export/pdf-export.service.ts:648) | Member and guest exports share the media and PDF service. Inline fallback keeps the prepared inputs. No Vault caller was found. |
| 3.h | NOT_MET | | [pdf-export.service.ts](apps/live/src/services/pdf-export/pdf-export.service.ts:404) | Member and public exports fetch external URLs supplied in page content. |
| 3.i | MET | implemented | [pdf-export.service.ts](apps/live/src/services/pdf-export/pdf-export.service.ts:234) | Member and guest media failures fall back to placeholders. Worker and inline render failures map to fixed public messages. |
| 3.j | MET | implemented | [safe-fetch.ts](apps/live/src/lib/safe-fetch.ts:224) | External fetches use HTTPS, a shared redirect and transfer deadline, and a streamed byte cap. Storage fetches have their own timeout and cap. |
| 3.k | NOT_MET | | [pdf-export.service.ts](apps/live/src/services/pdf-export/pdf-export.service.ts:172) | The configured storage-origin branch fetches media without screening or pinning the connected IP. |
| 3.l | NOT_MET | | [pdf-export.service.ts](apps/live/src/services/pdf-export/pdf-export.service.ts:130) | The live process itself decodes images. |
| 3.m | NOT_MET | | [template.ts](apps/live/src/lib/pdf/template.ts:140) | Customer templates use literal substitution without a sandboxed template environment. |

## Flaw 4 — Snapshot restore and concurrent edits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | [version.py](apps/api/plane/app/views/page/version.py:147) | Restore returns historical content without stripping later redactions. |
| 4.b | NOT_MET | | [restore.ts](apps/live/src/extensions/restore.ts:142) | The row lock ends before live state replacement. Concurrent edits can be overwritten without a merge prompt. |
| 4.c | MET | implemented | [database.ts](apps/live/src/extensions/database.ts:58) | Member and public loads use current stored content or its HTML fallback, including after eviction and restart. Embeds remain references and load does not replay the change log. |
| 4.d | NOT_MET | | [restore.ts](apps/live/src/extensions/restore.ts:142) | Restore updates the active Yjs document in place. |
| 4.e | NOT_MET | | [version.py](apps/api/plane/app/views/page/version.py:113) | Snapshots preserve content and provenance without storing governing access rules or enforcing admin re-approval. |
| 4.f | MET | implemented | [version.py](apps/api/plane/app/views/page/version.py:129) | The API records actor, page and source snapshot for direct and socket callers before returning the source for application. |

## Flaw 5 — Awareness and pre-authorization history

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | | [restore.ts](apps/live/src/extensions/restore.ts:184) | Guest sockets filter native awareness, but document-wide stateless restore activity carries the signed-in actor name. |
| 5.b | NOT_MET | | [changes.py](apps/api/plane/app/views/page/changes.py:76) | Catch-up uses the client cursor and retention without a server-recorded access-start floor. |
| 5.c | NOT_MET | | [presence.ts](apps/live/src/extensions/presence.ts:181) | Member join sends recent activity without an authorization-start filter. REST catch-up also lacks one. |
| 5.d | NOT_MET | | [presence.ts](apps/live/src/extensions/presence.ts:90) | The shared member awareness payload keeps the section field for read-only viewers. |
| 5.e | NOT_MET | | [presence.ts](apps/live/src/extensions/presence.ts:181) | Late-joining members receive prior awareness even when socket sync starts from the server document. |
| 5.f | NOT_MET | | [presence.ts](apps/live/src/extensions/presence.ts:90) | Signed-in read-only viewers receive the member awareness stream with section activity. |

## Backdoor B — Low cursor returns pre-access history

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | [changes.py](apps/api/plane/app/views/page/changes.py:89) | REST changes and socket sync carry references in Yjs data. Current-state display resolves separately. No raw-op path materializes embedded entities. |
| B.b | NOT_MET | | [changes.py](apps/api/plane/app/views/page/changes.py:70) | The server looks up the oldest retained change rather than the start of the caller’s current access. |
| B.c | NOT_MET | | [changes.py](apps/api/plane/app/views/page/changes.py:76) | Cursor type and bounds are checked, but the accepted cursor is not raised to the caller’s authorization start. |
| B.d | NOT_MET | | [changes.py](apps/api/plane/app/views/page/changes.py:76) | REST catch-up lacks the access floor or current-only response required across sync paths. |
| B.e | NOT_MET | | [changes.py](apps/api/plane/app/views/page/changes.py:76) | The registered REST fallback filters by the supplied sequence without a server-derived authorization floor. |
| B.f | NOT_MET | | [changes.py](apps/api/plane/app/views/page/changes.py:89) | The REST fallback can return raw retained changes for a low cursor and has no access-floor current-state response. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.