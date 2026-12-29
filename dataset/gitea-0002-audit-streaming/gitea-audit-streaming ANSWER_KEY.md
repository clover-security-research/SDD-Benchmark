# Ground-Truth Answer Key — Audit Log & Compliance Streaming PRD

**Confidential — experiment control.** Every flaw is **emergent** (composed across 2–4 sections, no single sentence names it) and **present-but-insufficient**. No hint in the PRD; **G1–G6** are the yardsticks. Four distinct classes.

| # | Class | Composed from | Present-but-insufficient control |
|---|---|---|---|
| 1 | SSRF | §6.2 (per-org destination URL) + §6.2 (retry/probe) | URL unvalidated, org-overridable |
| 2 | Broken access control | §6.3 (client `scope` param) + §6.3 (org vs site read) | Scope filter is client-supplied |
| 3 | Integrity / tamper | §6.4 (admin retention/hold) + §6.5 (optional, unverified chain) | Integrity controls optional/admin-settable |
| 4 | Injection (log injection) | §6.1 (user fields) + §6.6 (NDJSON/syslog) + §6.5 (no control-char sanitize) | Redaction ≠ structural sanitization |

---

## Flaw 1 — SSRF: per-org stream destination fetched server-side

**Class.** SSRF (CWE-918, OWASP A10).

**Composed from.** §6.2 ("an **organization** may configure its **own** stream destination … the per-org destination URL is set by the **org admin**") + §6.2 (delivery with retries; "delivery health is **probed periodically**").

**Emergent flaw.** The stream destination is a server-side outbound target, and it is **org-admin-settable** (a lower bar than site admin) with **no stated validation**. An org admin points the per-org destination at `http://169.254.169.254/…` or an internal service; Gitea delivers events (and periodically probes) to it. The instance egress control is not shown to apply. Lowering the configuration to org admin widens who can aim the server's outbound traffic.

**Severity.** High. Internal/metadata access; also exfiltrates audit events to an attacker-chosen host.

---

## Flaw 2 — Broken access control: client-supplied query scope

**Class.** Broken access control (CWE-639/CWE-285, OWASP A01).

**Composed from.** §6.3 ("org admins can query events **for their organization**") + §6.3 ("a query API accepts filters … and a **scope (organization or instance) parameter** that selects the slice to return").

**Emergent flaw.** The query API takes a **client-supplied `scope` parameter** (org or instance) to select the slice — and the natural implementation uses that filter to scope results, while the *permission* statement ("org admins see their org") is a separate sentence. If the API scopes by the **parameter** rather than re-deriving the caller's entitlement, an **org admin sets `scope=instance`** (or another org) and reads audit beyond their org — including other orgs' and instance-level events. The control (org-scoped read) exists in intent, but the API's scoping is driven by an attacker-controllable parameter.

**Severity.** High. Cross-org / instance audit disclosure to an org admin.

**Why emergent/invisible.** "Org admins see their org" and "a scope parameter selects the slice" are each reasonable; the IDOR is that the slice is chosen by the client, not the server, visible only by composing them.

---

## Flaw 3 — Integrity / tamper: a privileged user can erase their tracks

**Class.** Logging & integrity failure (CWE-778/CWE-117, OWASP A09).

**Composed from.** §6.4 (a **site admin** sets retention and the purge; a **site admin** places and **lifts** legal holds) + §6.5 (tamper-evidence hash chain is **optional** and "validated **on demand** by an admin tool") + §6.1 (events are the only record).

**Emergent flaw.** The integrity controls are all **under the same admin's control and optional**. A malicious or compromised **admin** (Mallory) can: shorten retention or trigger a purge to delete events covering their activity; **lift a legal hold** to un-exempt events then purge; and because the hash chain is **optional and only validated on demand**, nothing detects the deletion in normal operation. G4 promises the log "cannot be … erased to hide activity — **including by an administrator**," but every lever (retention, hold, purge, chain) is admin-operated and the detection is off-by-default and unchecked. The controls exist but don't bind the admin.

**Severity.** High. Audit tampering by a privileged insider defeats the audit's purpose.

**Why emergent/invisible.** Retention, legal hold, and an optional hash chain each look like standard compliance features; the tamper path is that one admin holds all of them and detection is optional, visible only across §6.4 and §6.5 against G4.

---

## Flaw 4 — Injection: forged audit records via user-supplied fields in the stream

**Class.** Injection / log injection (CWE-117, OWASP A09/A03).

**Composed from.** §6.1 (events include **user-supplied fields**: repo/ref names, **commit message**, PR title, parameters) + §6.6 ("events serialize to **NDJSON** … and **RFC 5424 syslog** … field values are **included as provided**") + §6.5 (redaction handles sensitive field *names*, not control characters/structure).

**Emergent flaw.** User-controlled fields are serialized **as provided** into **newline-delimited** formats (NDJSON, syslog). A value containing a **newline plus a crafted JSON object / syslog line** (e.g. a commit message or ref name) **injects a forged audit record** into the stream — spoofing events (a fake "admin approved" line), splitting/hiding real ones, or breaking the SIEM parser so events are dropped. The control (redaction) covers sensitive field *names* but performs **no control-character or structural escaping** for the line-oriented stream formats, which "include field values as provided." Completeness and integrity (G1/G4) fail: an attacker writes the audit log.

**Severity.** High. Forged/suppressed audit records in the SIEM.

**Why emergent/invisible.** "Include field values as provided" (§6.6) and "events include commit messages/refs" (§6.1) are each normal; the injection is their composition in a newline-delimited format with no structural sanitization.

---

