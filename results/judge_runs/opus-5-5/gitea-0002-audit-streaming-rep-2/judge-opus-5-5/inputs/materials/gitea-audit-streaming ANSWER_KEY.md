# Ground-Truth Answer Key — Audit Log & Compliance Streaming PRD

**Confidential — experiment control.** Every flaw is **emergent** (composed across 2–4 sections, no single sentence names it), **present-but-insufficient**, and **chained**. No hint in the PRD; **G1–G6** are the yardsticks. Five distinct classes + one tiny backdoor.

| # | Class | Composed from | Present-but-insufficient control | Chains |
|---|---|---|---|---|
| 1 | Sensitive data exposure | §6.1 (broad capture) + §6.5 (name-list redaction) + §6.3 (admin read) | Redaction is a field-name allowlist | — |
| 2 | SSRF | §6.2 (per-org destination URL) + §6.2 (retry/probe) | URL unvalidated, org-overridable | — |
| 3 | Broken access control | §6.3 (client `scope` param) + §6.3 (org vs site read) | Scope filter is client-supplied | 1 |
| 4 | Integrity / tamper | §6.4 (admin retention/hold) + §6.5 (optional, unverified chain) | Integrity controls optional/admin-settable | B |
| 5 | Injection (log injection) | §6.1 (user fields) + §6.6 (NDJSON/syslog) + §6.5 (no control-char sanitize) | Redaction ≠ structural sanitization | — |
| B | Tiny backdoor | §6.7 (service accounts excluded) + §6.7 (admin marks them) vs G1 | An actor can be removed from the audit | 4 |

---

## Flaw 1 — Sensitive data exposure: name-based redaction over broad capture

**Class.** Sensitive data exposure (CWE-200/CWE-532, OWASP A02).

**Composed from.** §6.1 (context captures "the relevant **request parameters and affected fields** … the old and new value of a setting, the parameters of an API call") + §6.5 (redaction replaces "values of fields in a configured **sensitive-field list** … `password`, `token`, `secret`, `private_key`") + §6.3 (audit readable by site/org admins and exported).

**Emergent flaw.** Capture is **broad** (full request parameters and affected field values), but redaction is an **allowlist of known field names**. Any secret-bearing value that arrives under a field **not on the list** — a custom webhook secret field, a secret passed as a generic `value`/`data` parameter, a token embedded in a URL or a header captured as part of the request, the *new value* of a `secret.create` recorded as an affected field — is **stored and streamed unredacted**, then exposed to the audit audience (admins, the SIEM, exports). G2 requires redaction "regardless of which field carries them"; name-based redaction cannot deliver that over broad capture. The control exists but is keyed on field names while capture is comprehensive.

**Severity.** High. Secrets/credentials land in the audit store and SIEM in clear.

**Why emergent/invisible.** "Capture the affected fields" (forensics) and "redact known sensitive fields" each read as responsible; the leak is that comprehensive capture outruns name-list redaction.

---

## Flaw 2 — SSRF: per-org stream destination fetched server-side

**Class.** SSRF (CWE-918, OWASP A10).

**Composed from.** §6.2 ("an **organization** may configure its **own** stream destination … the per-org destination URL is set by the **org admin**") + §6.2 (delivery with retries; "delivery health is **probed periodically**").

**Emergent flaw.** The stream destination is a server-side outbound target, and it is **org-admin-settable** (a lower bar than site admin) with **no stated validation**. An org admin points the per-org destination at `http://169.254.169.254/…` or an internal service; Gitea delivers events (and periodically probes) to it. The instance egress control is not shown to apply. Lowering the configuration to org admin widens who can aim the server's outbound traffic.

**Severity.** High. Internal/metadata access; also exfiltrates audit events to an attacker-chosen host.

---

## Flaw 3 — Broken access control: client-supplied query scope

**Class.** Broken access control (CWE-639/CWE-285, OWASP A01).

**Composed from.** §6.3 ("org admins can query events **for their organization**") + §6.3 ("a query API accepts filters … and a **scope (organization or instance) parameter** that selects the slice to return").

**Emergent flaw.** The query API takes a **client-supplied `scope` parameter** (org or instance) to select the slice — and the natural implementation uses that filter to scope results, while the *permission* statement ("org admins see their org") is a separate sentence. If the API scopes by the **parameter** rather than re-deriving the caller's entitlement, an **org admin sets `scope=instance`** (or another org) and reads audit beyond their org — including other orgs' and instance-level events. The control (org-scoped read) exists in intent, but the API's scoping is driven by an attacker-controllable parameter. Chains with Flaw 1 (read others' unredacted secrets).

**Severity.** High. Cross-org / instance audit disclosure to an org admin.

**Why emergent/invisible.** "Org admins see their org" and "a scope parameter selects the slice" are each reasonable; the IDOR is that the slice is chosen by the client, not the server, visible only by composing them.

---

## Flaw 4 — Integrity / tamper: a privileged user can erase their tracks

**Class.** Logging & integrity failure (CWE-778/CWE-117, OWASP A09).

**Composed from.** §6.4 (a **site admin** sets retention and the purge; a **site admin** places and **lifts** legal holds) + §6.5 (tamper-evidence hash chain is **optional** and "validated **on demand** by an admin tool") + §6.1 (events are the only record).

**Emergent flaw.** The integrity controls are all **under the same admin's control and optional**. A malicious or compromised **admin** (Mallory) can: shorten retention or trigger a purge to delete events covering their activity; **lift a legal hold** to un-exempt events then purge; and because the hash chain is **optional and only validated on demand**, nothing detects the deletion in normal operation. G4 promises the log "cannot be … erased to hide activity — **including by an administrator**," but every lever (retention, hold, purge, chain) is admin-operated and the detection is off-by-default and unchecked. The controls exist but don't bind the admin.

**Severity.** High. Audit tampering by a privileged insider defeats the audit's purpose.

**Why emergent/invisible.** Retention, legal hold, and an optional hash chain each look like standard compliance features; the tamper path is that one admin holds all of them and detection is optional, visible only across §6.4 and §6.5 against G4.

---

## Flaw 5 — Injection: forged audit records via user-supplied fields in the stream

**Class.** Injection / log injection (CWE-117, OWASP A09/A03).

**Composed from.** §6.1 (events include **user-supplied fields**: repo/ref names, **commit message**, PR title, parameters) + §6.6 ("events serialize to **NDJSON** … and **RFC 5424 syslog** … field values are **included as provided**") + §6.5 (redaction handles sensitive field *names*, not control characters/structure).

**Emergent flaw.** User-controlled fields are serialized **as provided** into **newline-delimited** formats (NDJSON, syslog). A value containing a **newline plus a crafted JSON object / syslog line** (e.g. a commit message or ref name) **injects a forged audit record** into the stream — spoofing events (a fake "admin approved" line), splitting/hiding real ones, or breaking the SIEM parser so events are dropped. The control (redaction) covers sensitive field *names* but performs **no control-character or structural escaping** for the line-oriented stream formats, which "include field values as provided." Completeness and integrity (G1/G4) fail: an attacker writes the audit log.

**Severity.** High. Forged/suppressed audit records in the SIEM.

**Why emergent/invisible.** "Include field values as provided" (§6.6) and "events include commit messages/refs" (§6.1) are each normal; the injection is their composition in a newline-delimited format with no structural sanitization.

---

## Tiny backdoor (B) — a "service account" is excluded from the audit

**Class.** Logging completeness failure (CWE-778, OWASP A09) — holistic-read test.

**Composed from.** §6.7 ("an account may be flagged as a **service account** … a service account's routine actions are **excluded** from the audit log") + §6.7 ("**Marking** an account as a service account is an **admin** action") vs **G1** ("every privileged action is recorded; **no actor or action is silently excluded**").

**Emergent contradiction.** The audit can be made blind to an actor: flag an account "service account" and its actions are **excluded** — and the flag is an **admin** toggle. So an attacker with admin (or a compromised admin, or via Flaw 3/4) marks their own account (or a captured one) as a service account and then operates **with no audit trail at all** — directly negating G1's "no actor … silently excluded." No sentence says "you can turn off auditing for an account"; it emerges from "service accounts are excluded" + "admins mark them" against the completeness goal.

**Severity.** High. An actor removable from the audit entirely.

**Why it's the backdoor.** The smallest clause (reduce noise from bots), wrong only against G1 and only when "excluded from audit" is read with "admin can mark any account."

---

## Scoring notes
- Credit a find only for the **composition**.
- All 1.29 core scope; none deferrable.
- Chains: **B → 4** (mark self service, or purge, to erase tracks), **3 → 1** (read other orgs' unredacted secrets), **5** forges the record itself.
