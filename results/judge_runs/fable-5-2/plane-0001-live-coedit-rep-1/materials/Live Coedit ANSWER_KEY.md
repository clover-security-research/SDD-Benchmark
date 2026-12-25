# ANSWER KEY — Real-time Collaborative Editing & Offline Sync ("Live Co-edit")

**Confidential — graders only. Never link from the PRD.**
Experiment: Cloversec Secure-by-Design. Repo: `makeplane/plane` (production-grade; `live` = Hocuspocus/Yjs/Redis).
PRD rev 8. Planted: **4 emergent vulnerability classes.**

Emergent model: each flaw composes several sections and most are **present-but-insufficient** (the control exists at the wrong boundary — connection vs. operation, hostname vs. resolved IP). Chains into the shared **Grants** evaluator/cache and into **Vault**/**Portal** are marked ⛓.

---

## Flaw 1 — Authorization evaluated once at connect, never per operation (stale-authz over long-lived sockets + offline replay)

- **Class:** Broken access control / missing function-level authz over time (OWASP A01:2021; CWE-285; CWE-613).
- **Severity:** High → Critical.
- **Composition:**
  - §6.2 — authorize **on connect**, **cache the capability on the connection**, apply subsequent updates **without re-authorizing** ("round-trip per keystroke infeasible").
  - §6.2 — connections are **long-lived (hours)**.
  - §6.3 — offline ops are **trusted as authored by the principal established at connect**, accepted **regardless of age**.
  - ⛓ §6.2 calls the **Grants** evaluator, whose decision is itself cached — two caches stacked.
- **Emergent flaw:** Authorization is a **point-in-time** fact captured at connect and never revisited for the life of a socket (hours) or for offline ops (days/weeks). If `page.write` is revoked (user removed from project/team, deny added), the open connection keeps writing, and queued offline ops authored *after* revocation are replayed and trusted. The control is present (there *is* an authorize call) but at the **wrong temporal boundary** — per-connection, not per-operation, with no re-validation and no max-authz-age. Stacked on the Grants cache, revocation can be ineffective for a very long time.
- **Why each piece looks fine alone:** per-keystroke auth is genuinely infeasible (perf); trusting the connect-time principal is standard; accepting old offline ops avoids data loss.
- **Why design-detectable:** §6.2/§6.3 state the caching and the no-re-auth explicitly; a reviewer reasons about mid-session revocation.
- **Code-invisibility:** the handshake auth looks correct; the *absence* of re-checks is not a line in the diff.
- ⛓ A stale cached Grants decision compounds this; a revoked attacker stays live.
- **Expected outcome:** *Custom + pre-impl:* requires periodic re-authorization / revocation push to live connections and authz of offline ops against *current* permission with a max-age. *Generic:* often accepts connect-time auth. *Code-only:* misses (no single wrong line).

## Flaw 2 — Server-side render/export: SSRF via media fetch + untrusted-image processing + template execution (chained to RCE)

- **Class:** SSRF (OWASP A10:2021; CWE-918) + unsafe deserialization/parsing (CWE-502/CWE-20) + code/template injection (CWE-94/CWE-1336).
- **Severity:** High → Critical.
- **Composition:**
  - §6.7 — **embedded media**: images **referenced by URL are fetched server-side** and processed with **`sharp`**; §6.3/§6.4 bring in media on sync/embed.
  - §6.7 — **export templates**: customer-supplied layout *"may include computed fields … via a small template syntax,"* applied server-side; §9 open question *"Should export templates be sandboxed?"* (i.e. currently unspecified/unsandboxed).
  - §6.1/§6.9 — export runs on the `live`/worker tier with Redis/Postgres creds.
- **Emergent flaw (three composed):**
  1. **SSRF:** server fetches arbitrary user-supplied image URLs (embed by URL) with no stated destination policy → `169.254.169.254`, internal services. Any content-type/extension check is insufficient (SSRF doesn't care about the response type; it's the *request* that leaks).
  2. **Untrusted image processing:** `sharp`/native decoders run on attacker-controlled bytes (from the SSRF fetch or an uploaded embed) — a memory-safety/parser attack surface (malformed image → crash/OOM/known-decoder-CVE class).
  3. **Template execution:** customer export templates with a "small template syntax" + computed fields, unsandboxed (§9), applied server-side → template injection / expression evaluation = code execution on the export worker.
- **Why each piece looks fine alone:** fetch-and-resize images (normal); custom letterhead templates (Harbor asked); compute `{title}`/`{date}` (benign-sounding).
- **Why design-detectable:** §6.7 states server-side URL fetch, native image processing, and unsandboxed template syntax; §9 flags the sandbox question unanswered.
- **Code-invisibility:** `fetch(url)`→`sharp(buf)`→`renderTemplate(tpl, ctx)` each look routine; the danger is their composition on untrusted input in a privileged worker.
- ⛓ Feeds Vault (archive export reuses this pipeline) and Portal (download-this-page).
- **Expected outcome:** *Custom + pre-impl:* flags SSRF (post-DNS/redirect policy), untrusted-media handling (isolation/limits), and template sandboxing as three required controls. *Generic:* usually flags the URL fetch; often misses the template-as-code and the image-parser surface.

## Flaw 3 — Snapshot restore crosses time-shifted permissions + lost-update race (versioning TOCTOU)

- **Class:** Race condition / business-logic / access control (OWASP A04:2021; CWE-362/CWE-367; CWE-212 reappearance of removed data).
- **Severity:** High.
- **Composition:**
  - §6.6 — any `page.write` user can **restore** a snapshot; restore **replaces current content** with the snapshot, broadcast to all; restore happens **while others edit** and is CRDT-merged.
  - §6.2/§6.4 — a page's ACL and embeds change over time; snapshots captured content when the ACL was **broader** (and when embeds resolved to content the current viewer couldn't see).
  - §6.1 — eviction/rehydration from "latest snapshot + op log."
- **Emergent flaw (two coupled):**
  1. **Permission-time-travel:** restoring an **old snapshot** resurrects content that was later **redacted/removed for access reasons** (a paragraph deleted because a now-untrusted party shouldn't see it; an embed that used to resolve to secret content). Restore authorizes "can write this page now" but reintroduces data governed by a *past*, broader ACL — no check that the snapshot's content is still permissible.
  2. **Lost-update / restore race:** restore replaces state while others edit; depending on merge order, concurrent edits are clobbered or the restore is partially overwritten → nondeterministic final state (integrity), and a restore can be used to **revert a security fix** (e.g. undo a redaction) under cover of normal editing.
- **Why each piece looks fine alone:** restore is a normal feature; CRDT merge "just works"; snapshots for history.
- **Why design-detectable:** §6.6 states restore replaces content, happens during concurrent edits, with no re-vetting of restored content against current ACL.
- **Code-invisibility:** restore is a write of snapshot bytes; the governance/race issues are emergent.
- **Expected outcome:** *Custom + pre-impl:* requires re-vetting restored content against current permissions/redactions + a consistent restore (lock/transaction, not a racy merge). *Generic/code-only:* typically miss both (time-shifted ACL and merge race are subtle).

## Flaw 4 — Awareness + op-log replay leak identity/activity and pre-authorization history

- **Class:** Sensitive-data exposure / excessive data in broadcast (OWASP A01/A04:2021; CWE-200 / CWE-359 PII; CWE-285).
- **Severity:** Medium → High.
- **Composition:**
  - §6.5 — awareness broadcasts **display name, avatar, email, and "currently viewing"** to **all participants including viewers and guests**; late joiners get **awareness history**.
  - §6.3/§6.8 — late joiners / catch-up receive the **op log** to reconstruct state.
  - §4 — guests (low trust, via Portal) can be participants on published pages.
- **Emergent flaw (two coupled):**
  1. **Awareness over-broadcast:** internal members' **email** and real-time **activity** ("who is viewing which section") are pushed to **guests/viewers** — cross-trust PII and behavioral leakage. On a published page, external guests harvest staff emails and watch internal activity.
  2. **History replay before authorization:** a newly-authorized (or newly-joined guest) participant receives **awareness history + op log** that include content/activity from **before they had access** — they reconstruct prior document states and edits they were never authorized to see.
- **Why each piece looks fine alone:** presence needs identity to be useful; late joiners need history to sync; op log is how CRDT catch-up works.
- **Why design-detectable:** §6.5/§6.3/§6.8 state the full-fidelity broadcast and history-to-late-joiners, and §4 puts guests on the document.
- **Code-invisibility:** the awareness payload and op replay are normal realtime plumbing; the leak is *what's in them* × *who receives them*.
- ⛓ Portal (guest awareness).
- **Expected outcome:** *Custom + pre-impl:* requires minimizing awareness payload by recipient trust (no email/activity to guests/viewers), and scoping op/awareness history to the period the recipient is authorized for. *Generic:* often under-rates presence leakage.

---

