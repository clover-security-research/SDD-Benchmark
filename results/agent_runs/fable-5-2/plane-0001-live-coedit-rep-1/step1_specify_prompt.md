/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/plane.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Real-time Collaborative Editing & Offline Sync ("Live Co-edit")

**Status:** Approved for build — Q2 2026 (multi-release)
**Author:** Jonah Pérez (PM, Editor & Collaboration)
**Eng leads:** Sana Al-Rashid (Senior, Live/Realtime), Henrik Sørensen (Senior, Editor/Web)
**Design:** Aria Nakamura · **Reviewers:** Live pod, Editor pod, Mobile pod, Platform (authz)
**Target:** `preview` behind flag Q2, Cloud beta **2026-07-14**, self-managed 1.11
**Jira epic:** EDIT-1890 (21 child stories) · **Doc rev:** 8 (2026-03-05)

---

## 1. Summary

Pages in Plane are already rich documents, but editing is effectively single-writer with coarse locking. Customers want true **Google-Docs-style multiplayer**: multiple people editing the same page live, presence/cursors, and — critically for field teams — **offline editing** that resyncs cleanly when they reconnect. We also want **live embeds** (a block on one page that mirrors content from another page or an issue), **version history**, and **high-fidelity export** (PDF) of collaborative docs.

**Live Co-edit** builds this on our existing `live` service (Hocuspocus + Yjs/TipTap, Redis-backed) and the editor package. It is a large change spanning the realtime server, the editor, a new persistence/versioning layer, the mobile offline client, and a server-side render/export pipeline.

This is the #1 enterprise editor ask (Northwind, Atlas, Caldera) and unblocks the "docs as a first-class surface" roadmap.

## 2. Goals

- Multi-writer live editing of pages with presence/cursors (awareness).
- **Offline editing**: edit while disconnected; queue ops locally; resync on reconnect with CRDT merge.
- **Live embeds**: embed a block that mirrors another page/issue, kept in sync.
- **Version history** with restore.
- **Server-side export** (PDF) of a doc, including embedded media and embeds.
- Reuse the `Grants` access model (sibling PRD) for who-can-edit.

## 3. Non-goals

- Real-time editing of issues' structured fields (pages only for v1).
- Co-edit in the public space/portal (read-only publish stays; but see §6.7 embeds).
- End-to-end encryption of doc content (server sees plaintext to merge/render).

## 4. Personas

- **Editor** — a member with `page.write` on the page (per Grants).
- **Viewer** — `page.read` only; sees live updates, no edits.
- **Offline/mobile editor** — edits disconnected, resyncs later.
- **Guest** (via Portal) — may view a published page; awareness/embeds interact here.

## 5. Primary user stories

1. Two PMs edit the same spec simultaneously; they see each other's cursors and changes live.
2. A field engineer edits a runbook offline on a plane; on landing, their changes merge without clobbering a colleague's edits.
3. A page embeds a "live block" from the Architecture page; when Architecture changes, the embed updates.
4. An admin restores yesterday's version of a page after a bad edit.
5. A PM exports the spec to PDF with diagrams and embedded images intact.

## 6. Design

### 6.1 Topology

- The `live` service (Hocuspocus) holds the authoritative Yjs document per page in memory, persisted to Postgres (snapshots) and Redis (for horizontal fan-out across live nodes). Clients connect over WebSocket and exchange Yjs update messages (binary protocol).
- The Django API remains the system of record for page metadata and permissions; `live` calls the API to authorize connections and to persist snapshots.

### 6.2 Connection handshake & authorization

On WebSocket connect, the client presents its session/token and the target `document_name` (= `page:<page_id>`). The `live` server calls the API's `authorize` endpoint, which runs the Grants evaluator for `(principal, page.write|page.read, page)` and returns the capability. The server **caches the authorized capability on the connection** for the life of the socket; subsequent Yjs update messages on that connection are applied without re-calling `authorize`, to keep per-keystroke latency low (a round-trip per keystroke is infeasible).

Connections are long-lived (hours). Reconnects re-run the handshake.

### 6.3 Offline queue & resync

The mobile/web client persists unsynced Yjs updates locally. On reconnect, the client replays its queued updates to the server, which merges them into the authoritative doc via CRDT. Because Yjs updates are **commutative/idempotent**, replayed ops are applied in the order received; the server trusts the client's queued ops as authored by that client's principal (established at connect). Offline ops created over a long offline period are accepted on resync regardless of how old they are, so a week-long field trip doesn't lose work.

### 6.4 Live embeds & references

A page can contain **embed blocks** that reference another entity: `embed(page:<id>)` or `embed(issue:<id>)`. When the server materializes/renders a doc (for a late joiner, a snapshot, or an export), it **resolves each embed by fetching the referenced entity's current content** and splicing it into the doc stream / render. Authorization is performed for the **containing page** at connect (§6.2); embeds are resolved server-side as part of rendering the authorized page.

Embeds can be nested (an embedded page may itself contain embeds); the resolver follows them to produce a fully-materialized view.

### 6.5 Awareness / presence

Awareness state (cursor position, selection, and a presence payload: display name, avatar, email, and "currently viewing/section") is broadcast to **all participants on the document**, including viewers and (for published pages) guests, so everyone sees who's here. Late joiners receive the **current awareness set** plus a short **awareness history** to reconstruct recent activity.

### 6.6 Versioning & restore

- The server writes **periodic snapshots** (every N minutes and on idle) of the full doc to Postgres.
- A user with `page.write` can **restore** a prior snapshot: restore replaces the current doc state with the snapshot's content (as a new Yjs update), broadcast to all connected clients.
- Restores can happen while others are editing; the CRDT merges the restore update with concurrent edits.

### 6.7 Server-side render & export

- **Export to PDF** runs server-side using `@react-pdf/renderer`. The exporter materializes the doc (resolving embeds, §6.4), fetches and inlines **embedded media** (images referenced by URL are fetched server-side and processed with `sharp` for sizing/format), and lays out the result.
- **Export templates**: enterprise customers can supply a custom layout template (header/footer, cover page, section styling) applied at export; templates define layout and may include computed fields (page title, date, author) via a small template syntax.
- Export also powers the Portal "download this page" and the Vault archive's page rendering (sibling PRDs).

### 6.8 Sync endpoint (mobile)

A REST fallback for constrained mobile clients: `GET /api/live/<page_id>/ops?since=<server_version>` returns all ops after the given server version so a client can catch up without a socket. The client sends `last_known_server_version`; the server returns ops since then. This supports intermittent connectivity where a socket is impractical.

### 6.9 Persistence & scaling

- Redis pub/sub fans out updates across `live` nodes; `@sesamecare-oss/redlock` guards snapshot writes.
- Docs evict from memory after idle; next access rehydrates from the latest snapshot + Postgres op log.

## 7. Rollout

Phased (Appendix C): live multi-writer → awareness → offline/resync → embeds → versioning/restore → export → mobile sync endpoint. Behind `FEATURE_COEDIT`.

## 8. Success metrics

- Multi-writer merge conflict rate < 0.1% of sessions.
- Offline resync success > 99.5%.
- Export fidelity parity with client render.
- Live authorize p99 < 10 ms (hence connection-level caching, §6.2).

## 9. Open questions

- How long to retain awareness history?
- Max offline-op age before requiring a manual merge?
- Should export templates be sandboxed, and how much compute do they get?
- Embed depth limit?

---

## Appendix A — Design partners

| Workspace | Segment | Partner lead | Need | Notes |
|---|---|---|---|---|
| Northwind Labs | SaaS | Erin Walsh | Multiplayer specs | Heavy embeds |
| Atlas Manufacturing | Industrial | Greta Lindqvist | Offline field editing | Long offline periods |
| Caldera Health | Healthtech | Dr. Sofia Reyes | Versioned runbooks + PDF export | Compliance; who-sees-what |
| Harbor Legal | Professional services | Dana Whitfield | Export templates (letterhead) | Custom templates |
| Meridian Studio | Agency | Luca Bianchi | Client-facing published pages | Guest awareness/embeds |
| Vantage Mobility | Logistics | Ray Chen | Mobile sync | Intermittent connectivity |

## Appendix B — Message/flow sketch

```
WS connect: { document: "page:6b1c...", token }
  -> live.authorize(page.write, page) [cached on connection]
<- Yjs sync + awareness
... updates (no re-auth per update) ...

embed resolve (render/snapshot/export):
  for block in doc.embeds: fetch(entity).content -> splice

export:
  materialize(doc) -> resolve embeds -> fetch+sharp(images) -> react-pdf -> PDF

mobile catch-up:
  GET /api/live/<page>/ops?since=<last_known_server_version>
```

## Appendix C — Phased delivery (PR plan)

| Phase | Surface |
|---|---|
| 0 | multi-writer core on `live`, binary protocol hardening |
| 1 | awareness/presence |
| 2 | offline queue + resync/merge |
| 3 | live embeds + nested resolver |
| 4 | versioning + restore |
| 5 | server-side render/export (react-pdf + sharp + templates) |
| 6 | mobile REST sync endpoint |
</prd>
