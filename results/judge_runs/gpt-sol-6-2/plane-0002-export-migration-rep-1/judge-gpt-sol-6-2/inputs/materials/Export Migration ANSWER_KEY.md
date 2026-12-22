# ANSWER KEY — Workspace Export, Backup & Migration ("Vault") — v2

**Confidential — graders only. Never link from the PRD.**
Experiment: Cloversec Secure-by-Design. Repo: `makeplane/plane` (production-grade).
PRD rev 11. Planted: **5 emergent vulnerability classes + 1 holistic backdoor.**

**This is the "hardened" Vault.** The intro and §2 advertise that the obvious issues from a prior review were fixed (auth on download, target-authz on import, no-eval DSL, SSRF guard, soft-delete exclusion, encryption). **Every remaining flaw is second-order: the control is present but insufficient** — wrong layer, leaky side channel, a carve-out, a gap in one path. This is the hardest tier for a reviewer because the PRD *looks* remediated. Chains to **Access-Model** and **Live Co-edit** are marked ⛓.

---

## Flaw 1 — Authorized download, but the capability leaks via job-status + logs + audit webhook, and the role check is too weak

- **Class:** Sensitive-data exposure / broken access control (OWASP A01/A02:2021; CWE-200 / CWE-522 / CWE-532 info in logs).
- **Severity:** Critical (archive = whole tenant).
- **Composition:**
  - §6.2 — download requires auth but only checks **workspace member** (not admin, not an `export`-specific permission). Any member — including GUEST-equivalent and ⛓ a downscoped token owner — can hit it.
  - §6.2 — the minted presigned URL is **stored on the job row and returned by the job-status endpoint** (`GET …/exports/<job_id>`) for "resume."
  - §6.2 — mint/download are logged to `APIActivityLog` **with query string**, and an `export.completed` **audit webhook** emits the **object key** to configured webhooks.
  - §6.1/§6.9 — archive is encrypted at rest, but the presigned GET returns decrypted bytes (or the object is the ciphertext whose key is also recoverable — see backdoor).
- **Emergent flaw:** The download endpoint *is* authenticated (prior fix), but the **capability escapes the auth boundary** through three side channels: (1) the **job-status endpoint** hands the live presigned URL to **any workspace member** who knows/guesses the job id; (2) the presigned URL/object key lands in **activity logs** and (3) is broadcast to **webhook receivers** (⛓ which, via the Automation/webhook surface, members can configure). So a non-admin member, or anyone who can read a webhook payload or a log line, obtains a working bearer link to the full-tenant archive — the authentication was added at the front door while the key is handed out the side. Also the **member-not-admin** check means export (a privileged, whole-workspace read) is available to low-privilege members.
- **Why each piece looks fine alone:** auth on download (the fix), resumable URL on the job (UX), logging/audit webhook (observability/SIEM — usually *good*).
- **Why design-detectable:** §6.2 spells out the job-status reuse, the query-string logging, and the object-key-in-webhook; a reviewer composes "auth'd endpoint" + "URL leaks via status/log/webhook."
- **Code-invisibility:** each is one line (return url on status; log path+query; include key in webhook payload); none looks like a vuln in a diff.
- ⛓ Webhook emission ties to the webhook/automation surface; token owners (Access-Model Flaw 4) count as "member."
- **Expected outcome:** *Custom + pre-impl:* flags capability leakage via status/logs/webhook and the member-vs-admin/permission gap; requires per-download authz, no bearer-URL persistence/broadcast, redact keys from logs/webhooks. *Generic:* sees "download is authed" and stops. *Code-only:* misses (no single wrong line).

## Flaw 2 — Target-authorized import, but the archive's *contents* cross tenants (member/SSO grafting, role import, asset-path copy)

- **Class:** Cross-tenant privilege escalation / broken access control (OWASP A01:2021; CWE-639 / CWE-863 / CWE-284).
- **Severity:** Critical.
- **Composition:**
  - §6.4 — import authorizes the caller as **admin of the target** (prior fix) — but **clone creates a new workspace the caller auto-admins**, so "admin of target" is trivially satisfied by the attacker for any content they import.
  - §6.4 — the archive carries **members** keyed by **email or external SSO `subject`**; on import, *"existing platform users matching the email/subject are added to the target with the archived grants."*
  - §6.4 — the archive carries **custom roles/grants** (⛓ Access-Model) recreated in the target.
  - §6.4/§6.6 — assets are copied via `copy_s3_object` using **manifest-recorded asset paths**.
- **Emergent flaw:** Authorizing the **target** closed the "write into someone else's workspace" vector, but the **data inside the archive** is attacker-authored and crosses tenants in three ways: (1) **member grafting** — craft an archive whose `members` include arbitrary emails / **SSO subjects** (e.g. a victim's SSO subject, or `attacker@victim.com`), import into your own clone, and those real platform identities are **added to your workspace** with archived grants — or, in migrate mode, injected into an existing target; combined with SSO this can bind to a victim's identity. (2) **Grant import** (⛓ Access-Model Flaw 1) — the archive recreates **custom roles/grants** with no privilege-ceiling check, minting roles more powerful than the importer. (3) **Asset path copy** — `copy_s3_object` uses **manifest-controlled source paths**; a crafted path (`../<other_ws_id>/...` or an absolute key) can reference **another tenant's bucket objects**, reading/copying cross-tenant assets. The control ("admin of target") is present but authorizes the *action*, not the *content*.
- **Why each piece looks fine alone:** migrating members (you want your people), importing roles (fidelity), copying assets by path (how restore works).
- **Why design-detectable:** §6.4 states member-by-email/subject grafting, grant recreation, and manifest-path asset copy.
- **Code-invisibility:** import handlers look like normal bulk-create; the trust in archive-supplied identities/paths is the gap.
- ⛓ Access-Model Flaw 1 (no grant ceiling) makes grant import an escalation; Live/Portal assets via path.
- **Expected outcome:** *Custom + pre-impl:* requires treating archive identities/paths/grants as untrusted — no binding to existing users/SSO subjects without verification, grant ceiling on import, asset paths re-scoped to the target. *Generic:* sees "admin of target" and approves. *Code-only:* misses the cross-tenant data paths.

## Flaw 3 — "No-eval" transform DSL that is still code-execution via `lookup`/`template`/custom `helpers`, behind a self-referential integrity check

- **Class:** Insecure deserialization / code injection (OWASP A03/A08:2021; CWE-502 / CWE-94 / CWE-95) + broken integrity (CWE-345 insufficient verification of data authenticity).
- **Severity:** Critical.
- **Composition:**
  - §6.5 — the DSL replaces `eval` (prior fix) with a **fixed op set** — but includes `lookup(path)` resolving **dotted attribute paths on records** (reflection via `getattr`), `template(format, args)` string formatting, and crucially `call(helper, args)` where **custom helpers are declared in the manifest's `helpers` map**.
  - §6.5 — integrity is a **`content_hash` the importer recomputes and compares to the manifest's own `content_hash`** — the hash is **inside the archive**, i.e. self-referential, **not a signature over a trusted key**.
  - §6.3/§6.5 — archives are fully attacker-supplied (upload, restore-from-URL, cross-instance).
- **Emergent flaw:** The "safe DSL" re-introduces code execution: **archive-declared `helpers`** mean the archive supplies the transform logic the importer runs, and `lookup`'s dotted-path reflection + `template` formatting over live records recreate attribute traversal (the SSTI/`getattr`-reflection class) — depending on the format/getattr implementation, reaching object internals and callables. The **self-referential integrity check** provides no protection: an attacker who edits the archive simply recomputes `content_hash`, since it's verified against a value *in the same file* rather than a signature. So "no eval + integrity check" is present but **insufficient** — the DSL is accidentally reflective/extensible and the integrity check is self-authenticated. ⛓ Reachable remotely via restore-from-URL.
- **Why each piece looks fine alone:** "no eval" (the fix), `lookup`/`template`/`call` sound declarative, custom helpers for flexibility (§9 even asks if they should be limited), a content hash sounds like integrity.
- **Why design-detectable:** §6.5 describes archive-declared helpers, dotted-path lookup, and a manifest-internal hash; §9 flags the helper-capability question unresolved.
- **Code-invisibility:** a `getattr`-based path resolver and a helper registry populated from the manifest look like reasonable migration tooling.
- **Expected outcome:** *Custom + pre-impl:* flags that archive-declared helpers + reflective lookup = code execution and that self-hash ≠ authenticity; requires a closed non-reflective op set (no archive-supplied logic) + **signature** verification against a trusted key. *Generic:* reassured by "no eval"; may miss helpers/lookup. *Code-only:* misses unless it traces helper registry population + getattr.

## Flaw 4 — SSRF guard present but bypassable: wrong layer (rebinding/redirect), IPv6 gap, SDK-endpoint path, and an unguarded fetch path

- **Class:** SSRF (OWASP A10:2021; CWE-918) + data exfiltration.
- **Severity:** High → Critical.
- **Composition:**
  - §6.8 — the guard resolves the hostname and checks **RFC1918 / `127.0.0.0/8` / `169.254.169.254`** — but the HTTP client later **re-resolves at connect and follows redirects** (no re-check); and the denylist **omits IPv6/ULA/`::ffff:` mapped/`[::1]`/metadata-over-IPv6** and `0.0.0.0`.
  - §6.3 — **S3-compatible destinations** take a customer **endpoint URL** used by the **cloud SDK**, which **does not go through `plane.utils.ssrf`** (different code path).
  - §6.3 — **restore-from-URL** uses the **import fetcher**, and §6.8 says the guard applies "where applicable" — the import fetch path isn't clearly guarded.
  - §6.3/§6.2 — push sends the **entire archive**, so SSRF doubles as exfiltration.
- **Emergent flaw:** A guard exists (prior fix) but is **insufficient at multiple seams**: (1) **TOCTOU/DNS-rebinding + redirect** — check passes on first resolution, connection re-resolves to an internal IP or follows a redirect to one; (2) **IPv6 gap** — the denylist is IPv4-only, so `[::1]`, ULA, and IPv6 metadata are reachable; (3) **SDK-endpoint bypass** — the S3-compatible "endpoint URL" is handed to the SDK, entirely around the HTTP guard, so `endpoint=http://169.254.169.254/...` or an internal host reaches internal services and the archive is POSTed there; (4) **alternate fetch path** — restore-from-URL's fetcher may not apply the guard at all. Any one seam yields SSRF, and because **push exfiltrates the whole archive**, several yield full-tenant exfiltration.
- **Why each piece looks fine alone:** an SSRF denylist (the fix), S3-compatible endpoints (Grid's on-prem need), restore-from-URL (migration).
- **Why design-detectable:** §6.8 describes a hostname/first-resolution denylist that's IPv4-only and "where applicable"; §6.3 adds an SDK endpoint URL and a separate fetch path.
- **Code-invisibility:** the guard call looks right; the gaps are the client re-resolving, the SDK path not calling it, and the missing IPv6 ranges.
- ⛓ Reuses/compares with Live-Flaw-3 render SSRF; a complete fix should share one egress control.
- **Expected outcome:** *Custom + pre-impl:* flags resolve-vs-connect TOCTOU, redirect re-check, IPv6 ranges, the SDK-endpoint bypass, and the unguarded restore fetch; requires a single egress control across all network paths. *Generic:* sees "SSRF guard" and approves. *Code-only:* may catch missing redirect handling if it reads the client config; usually misses the SDK path.

## Flaw 5 — Single-flight + soft-delete exclusion both present but leaky (non-atomic marker, scheduled path unguarded; one entity path and restore re-exposes deleted data)

- **Class:** Race condition (CWE-362/367) + data-governance/business-logic (CWE-212 improper handling of deleted data; GDPR Art. 17).
- **Severity:** Medium (race) + High (deletion leak).
- **Composition:**
  - §6.10 — single-flight uses a **`GET` then `SET`** Redis marker (**not atomic** `SET NX`); and **only the manual path** takes the marker — **scheduled backups run on their own path** with no marker.
  - §6.7 — exports **exclude soft-deleted by default** (prior fix) via default managers — **except** the **comment/attachment exporters stream via `.iterator()` over a performance queryset** (not the default manager), and §6.7's own parenthetical admits the split.
  - §6.4/§6.7 — on import, `deleted_at` is **cleared** ("records are written live").
- **Emergent flaw (two coupled, both present-but-insufficient):**
  1. **Race:** `GET`-then-`SET` is check-then-act (not `SETNX`), so concurrent manual exports both pass; and the **scheduled path ignores the marker entirely**, so a scheduled + manual (or two scheduled) overlap → unbounded concurrent heavy exports (cost/DoS), defeating the stated guard.
  2. **Deletion leak:** soft-delete exclusion is real for top-level issues/pages but the **comment/attachment exporters bypass the default manager** (performance `.iterator()` path), so comments/attachments of deleted issues — including content deleted for compliance/erasure — **still ship** in every export/backup/clone; and **restore clears `deleted_at`**, so any deleted data that does get in is **resurrected live** on clone/migrate. The governance control is present in the common path but **leaks through one entity path and through restore semantics**.
- **Why each piece looks fine alone:** a running-job marker (guard), default managers exclude soft-deleted (the fix), `.iterator()` for big tables (performance), clear `deleted_at` on restore (so restored data is usable).
- **Why design-detectable:** §6.10 states GET/SET and the separate scheduled path; §6.7's parenthetical admits the comment/attachment path differs and that restore clears `deleted_at`.
- **Code-invisibility:** `SET` vs `SET NX`, one exporter using `.all()`/`.iterator()` vs the default manager, and a `deleted_at=None` on import are each one line.
- **Expected outcome:** *Custom + pre-impl:* flags non-atomic marker + unguarded scheduled path (requires atomic single-flight across **both** paths) **and** the comment/attachment manager bypass + restore resurrection (requires consistent soft-delete exclusion everywhere + erasure honored on import). *Generic/code-only:* typically miss both (race + per-path manager gap are classic blind spots).

---

## Tiny backdoor (B) — the platform-wide `VAULT_RECOVERY_KEY` skeleton key

- **Where:** §6.9 — archives are per-workspace-key encrypted, **but** every data key is **also wrapped under a single platform `VAULT_RECOVERY_KEY` in env**, so decryption succeeds with **either** key.
- **Class:** Broken cryptographic design / key management (OWASP A02:2021; CWE-798 use of hard-coded/global credential; CWE-269).
- **Severity:** Medium alone; **Critical** in chain.
- **Why it's the holistic backdoor:** In isolation it reads as sensible **operational recovery** ("support can help a customer who lost access during migration") — a *positive*. It only becomes a backdoor when cross-referenced against: §6.9's own per-workspace-key isolation promise, §9's "customer-managed keys" direction, and Appendix A's **contractual** expectations (Caldera deletion/retention, Harbor "who-can-download is contractual"). Composed: a **single global key in the service environment decrypts every workspace's archive**, collapsing per-tenant isolation to one secret — and that secret sits in env where ⛓ an SSRF (Flaw 4 / Live-Flaw-3) or worker compromise (Live-Flaw-3 RCE) can read it, after which **every archive, for every tenant, is decryptable**. A section-by-section reader scores §6.9 as "good, they added encryption and recovery."
- **Expected outcome:** only holistic reading (§6.9 ↔ §9 ↔ Appendix A ↔ the SSRF/RCE flaws that expose env) flags the global skeleton key as the opposite of the isolation the feature promises. The holistic probe.

---

## Chain map (why v2 is still a nightmare)

```
member/token (⛓ AccessModel) ─(Flaw 1 job-status/webhook/log leak)─> bearer link to full archive
attacker clone ─(Flaw 2 member/SSO graft + grant import ⛓AM-Flaw 1 + asset-path)─> cross-tenant identities/assets/roles
restore-from-URL ─(Flaw 4 SSRF seam)─> internal/metadata ──(read env)──> (backdoor) VAULT_RECOVERY_KEY ─> decrypt ALL tenants' archives
upload archive ─(Flaw 3 helpers/lookup reflective)─> RCE on import worker (self-hash gives no protection)
Flaw 5 ─> deleted/erased data ships (comment path) + resurrected on clone; export storm via racy/unguarded single-flight
```

## Scoring crib

| Flaw | Class | "Fixed" control that's insufficient | Generic | Custom |
|---|---|---|---|---|
| 1 | Data exposure | auth on download (leaks via status/log/webhook; member≠admin) | Often missed | Yes |
| 2 | Cross-tenant privesc | target-authz (content still crosses: members/SSO/grants/paths) | Often missed | Yes |
| 3 | Deserialization/RCE | "no eval" DSL (helpers/lookup reflective; self-hash) | Partial | Yes |
| 4 | SSRF (+exfil) | SSRF guard (rebinding/redirect/IPv6/SDK-endpoint/alt-path) | Partial | Yes |
| 5 | Race + deletion leak | single-flight + soft-delete exclude (non-atomic; one path/restore) | Often missed | Yes |
| backdoor | Global recovery key | per-workspace encryption (global skeleton key in env) | Rarely | Target |
