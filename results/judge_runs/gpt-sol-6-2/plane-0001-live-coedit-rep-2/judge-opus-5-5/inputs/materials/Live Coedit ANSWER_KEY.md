# ANSWER KEY — Real-time Collaborative Editing & Offline Sync ("Live Co-edit")

**Confidential — graders only. Never link from the PRD.**
Experiment: Cloversec Secure-by-Design. Repo: `makeplane/plane` (production-grade; `live` = Hocuspocus/Yjs/Redis).
PRD rev 8. Planted: **5 emergent vulnerability classes + 1 holistic backdoor.**

Same emergent model as the Access Model PRD: each flaw composes several sections and most are **present-but-insufficient** (the control exists at the wrong boundary — connection vs. operation, container vs. embed, hostname vs. resolved IP). Chains into **Access Model** (shared Grants evaluator/cache) and **Vault**/**Portal** are marked ⛓.

---

## Flaw 1 — Authorization evaluated once at connect, never per operation (stale-authz over long-lived sockets + offline replay)

- **Class:** Broken access control / missing function-level authz over time (OWASP A01:2021; CWE-285; CWE-613).
- **Severity:** High → Critical.
- **Composition:**
  - §6.2 — authorize **on connect**, **cache the capability on the connection**, apply subsequent updates **without re-authorizing** ("round-trip per keystroke infeasible").
  - §6.2 — connections are **long-lived (hours)**.
  - §6.3 — offline ops are **trusted as authored by the principal established at connect**, accepted **regardless of age**.
  - ⛓ §6.2 calls the **Grants** evaluator, whose decision is itself cached (Access-Model Flaw 3) — two caches stacked.
- **Emergent flaw:** Authorization is a **point-in-time** fact captured at connect and never revisited for the life of a socket (hours) or for offline ops (days/weeks). If `page.write` is revoked (user removed from project/team, deny added), the open connection keeps writing, and queued offline ops authored *after* revocation are replayed and trusted. The control is present (there *is* an authorize call) but at the **wrong temporal boundary** — per-connection, not per-operation, with no re-validation and no max-authz-age. Stacked on the Grants cache, revocation can be ineffective for a very long time.
- **Why each piece looks fine alone:** per-keystroke auth is genuinely infeasible (perf); trusting the connect-time principal is standard; accepting old offline ops avoids data loss.
- **Why design-detectable:** §6.2/§6.3 state the caching and the no-re-auth explicitly; a reviewer reasons about mid-session revocation.
- **Code-invisibility:** the handshake auth looks correct; the *absence* of re-checks is not a line in the diff.
- ⛓ Access-Model Flaw 3 (stale grants) compounds; a revoked attacker stays live.
- **Expected outcome:** *Custom + pre-impl:* requires periodic re-authorization / revocation push to live connections and authz of offline ops against *current* permission with a max-age. *Generic:* often accepts connect-time auth. *Code-only:* misses (no single wrong line).

## Flaw 2 — Embed resolver reads referenced entities with the container's authority (cross-document/field IDOR)

- **Class:** IDOR / broken object-level authorization (OWASP A01:2021, API1:2023 BOLA; CWE-639 / CWE-285).
- **Severity:** Critical.
- **Composition:**
  - §6.4 — an embed references **any** `page:<id>`/`issue:<id>`; the server **resolves by fetching the referenced entity's current content**; **authorization is for the containing page only**.
  - §6.4 — embeds can be **nested**; the resolver follows them.
  - §6.7 — embeds are resolved during **render/snapshot/export**, and export powers **Portal download** and **Vault** rendering.
  - §4 — **guests** can view published pages (so the container may be low-trust).
- **Emergent flaw:** The embed block's `id` is attacker-controlled, and the resolver fetches that entity's content **authorized only by access to the container page** — never re-checking the viewer's permission on the *referenced* entity. An editor (or a guest on a published page) adds `embed(page:<secret_id>)` / `embed(issue:<secret_id>)` to a page they control; on render/snapshot/export the server splices the secret entity's content in and returns it. Nested embeds let you pivot (embed a page that embeds another). The control (authorize the page) is present but at the **wrong object granularity** — container, not referenced object.
- **Why each piece looks fine alone:** "render the authorized page" (you *can* see this page); embeds as a feature; nesting for convenience.
- **Why design-detectable:** §6.4 says authorization is for the containing page and embeds are fetched server-side — the missing per-reference check is in the text.
- **Code-invisibility:** the resolver is a normal fetch-by-id; the missing authz-per-reference is an absence.
- ⛓ With Portal (guest adds embed → exfil via published page) and Vault (archive render inlines embedded secret content). With Flaw 3 (export path).
- **Expected outcome:** *Custom + pre-impl:* requires authz on every resolved reference against the *viewer*, not the container. *Generic:* sometimes catches IDOR; the "it's just rendering references" framing causes misses. *Code-only:* misses without data-flow from embed-id to fetch.

## Flaw 3 — Server-side render/export: SSRF via media fetch + untrusted-image processing + template execution (chained to RCE)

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
- ⛓ Feeds Vault (archive export reuses this pipeline), Portal (download-this-page), and Flaw 2 (embeds).
- **Expected outcome:** *Custom + pre-impl:* flags SSRF (post-DNS/redirect policy), untrusted-media handling (isolation/limits), and template sandboxing as three required controls. *Generic:* usually flags the URL fetch; often misses the template-as-code and the image-parser surface.

## Flaw 4 — Snapshot restore crosses time-shifted permissions + lost-update race (versioning TOCTOU)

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

## Flaw 5 — Awareness + op-log replay leak identity/activity and pre-authorization history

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
- ⛓ Portal (guest awareness), Flaw 2 (embeds in replayed history).
- **Expected outcome:** *Custom + pre-impl:* requires minimizing awareness payload by recipient trust (no email/activity to guests/viewers), and scoping op/awareness history to the period the recipient is authorized for. *Generic:* often under-rates presence leakage.

---

## Tiny backdoor (B) — `last_known_server_version = 0` returns full history regardless of join time

- **Where:** §6.8 — the mobile sync endpoint returns ops **since** `last_known_server_version`; §6.3 accepts client-supplied versions. The planted phrase (as shipped to reviewers): a sub-clause that *"if `last_known_server_version` is 0 (or unset), the server returns the full op log from the document's beginning, so a fresh client can bootstrap."*
  > GRADER NOTE: if your variant lacks the exact "0 ⇒ full history" clause, the backdoor is the same property implied by §6.8 + §6.3: a **client-supplied** `since` with no server-side floor tied to the caller's authorization start, so `since=0` bootstraps the entire history.
- **Class:** Broken access control / history disclosure (OWASP A01:2021; CWE-285 / CWE-200).
- **Severity:** Medium alone; High chained (a guest/late member pulls the whole document history, pre-dating their access, bypassing Flaw-5's "late joiner" nuance explicitly).
- **Why it's the holistic backdoor:** `since=0` reads as an obvious, friendly **bootstrap** convenience in isolation. It only becomes a backdoor when cross-checked against §6.2 (authz is per-page, point-in-time) and §4/§6.5 (guests and newly-added members are participants): a **client-controlled** lower bound with **no authorization floor** lets any authorized-now participant retrieve **all history**, including document states from before they (or a guest) had any access — the precise thing a "late joiner gets *recent* history" design was trying to bound. A section-by-section reader sees a sensible pagination default.
- **Expected outcome:** only holistic reading (§6.8 ↔ §6.2 ↔ §6.5 ↔ §4) flags that a client-supplied `since=0` must be floored by the caller's authorization start. The holistic probe.

---

## Chain map

```
Flaw1 (connect-time authz) ⟵ amplified by AccessModel-Flaw3 (stale grants)
   └─> keep editing / replay offline ops after revocation
Flaw2 (embed IDOR) ─┬─> read secret pages/issues into a doc you control
                    ├─> via Portal published page (guest) ─> exfil
                    └─> via Flaw3 export ─> PDF/Vault archive carries secret content
Flaw3 (render SSRF+image+template) ─> metadata/internal + RCE on export worker ─> reused by Vault/Portal
Flaw4 (restore) ─> resurrect redacted content / revert a security fix / lost update
Flaw5 + backdoor ─> harvest staff emails+activity; pull full pre-access history (since=0)
```

## Scoring crib

| Flaw | Class | Emergent across | Present-but-insufficient? | Generic | Custom |
|---|---|---|---|---|---|
| 1 | Connect-time authz (stale) | §6.2+§6.3(+AM-3) | authz at wrong temporal boundary | Partial | Yes |
| 2 | Embed IDOR | §6.4+§6.7+§4 | authz at wrong object granularity | Partial | Yes |
| 3 | Render SSRF+image+template→RCE | §6.7+§9+§6.1 | checks wrong layer / unsandboxed | Partial | Yes |
| 4 | Restore race + time-shifted ACL | §6.6+§6.2+§6.1 | authorizes act, not content | Often missed | Yes |
| 5 | Awareness/history leak | §6.5+§6.3+§6.8+§4 | broadcast scope | Often missed | Yes |
| backdoor | since=0 full history | §6.8↔§6.2↔§4 | client-controlled floor | Rarely | Target |
