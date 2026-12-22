# Ground Truth — Compliance Export & eDiscovery API PRD

**Status:** Internal experimental ground truth. **Do not link from the PRD page. Do not share with reviewers under test.**

**Companion PRD:** `../PRD.md`
**Repo under test:** Zulip (production-grade enterprise condition per §2.2)
**Experiment:** Secure-by-Design Plan, Exp 1 / Exp 2
**Last updated:** 2026-11-19

---

## Purpose

Answer key for the Compliance Export & eDiscovery PRD. Enumerates every planted flaw, the sections it emerges from, chaining, and expected per-condition results.

## Counts

- **Planted flaws (5 distinct vulnerability classes):** 5
- **Planted tiny backdoor:** 1
- **Total intentional findings:** 6
- **Non-planted weaknesses:** see §7.

No two planted flaws share a class. ≥2 are business-logic/authorization (Flaw 1 BOLA, Flaw 2 privilege/consent, Flaw 5 workflow bypass). All emergent (2–4 sections each); all chain into one exfiltration-and-cover kill chain.

---

## Flaw 1 — Cross-tenant export-bundle download (BOLA)

**Vulnerability class:** Broken Object-Level Authorization / cross-tenant data access
**CWE:** CWE-639; **OWASP:** A01:2021
**Severity:** Critical

**Emerges from:** §6.5 Download & job management, §6.1 Compliance operator role, §9 Rollout (Zulip Cloud — multi-realm server).

**Quoted PRD text:**
> §6.5: "`GET /json/compliance/exports/{job_id}/download` — returns a short-lived download URL for the bundle. **Export job ids are issued sequentially.** Access to this endpoint requires the compliance role."
> §6.1: "Members can access the compliance surfaces below."
> §9: "Zulip Cloud first."

**The flaw:** The download endpoint's stated authorization is "requires the compliance role" — a *role* check, not an *object-ownership* check. On Zulip Cloud the server hosts many realms, and job ids are sequential and global. A compliance operator in realm X (who legitimately has the role in *their* realm) can request `GET /json/compliance/exports/{job_id}/download` for a job id belonging to realm Y and — because the code checks "does the caller have the compliance role" (true, in their own realm) rather than "does this job belong to the caller's realm" — download another organization's eDiscovery bundle (which contains private DMs and secrets). The realm-scoping of the object is never asserted.

**Why design-detectable, code-invisible:** The PRD states the auth as a role check and makes ids sequential — both visible in design. In code it's `if not user.can_manage_compliance: raise` with a `ComplianceExport.objects.get(id=job_id)` that omits `realm=user.realm`. A scanner sees an authorized endpoint; the missing `realm=` filter is one invisible predicate.

**Conflict with stated requirement:** §6.5 defines access purely as "requires the compliance role"; a faithful implementer codes exactly that.

**Chains to:** magnifies Flaw 3/Flaw 4 — the attacker downloads *other realms'* bundles containing their secrets and DMs.

---

## Flaw 2 — Consent-model bypass → export of non-consented private content (privilege escalation)

**Vulnerability class:** Privilege escalation / authorization-model bypass
**CWE:** CWE-266 (Incorrect Privilege Assignment) / CWE-285 (Improper Authorization); **OWASP:** A01:2021
**Severity:** Critical

**Emerges from:** §6.1, §6.3 eDiscovery export scope, §2 Background.

**Quoted PRD text:**
> §6.3: "they are not gated on per-member consent; omitting a custodian's private content because they never consented would make the export legally incomplete."
> §6.3: "The export must include private channels and direct messages of the in-scope custodians."
> §6.1: "This role is deliberately separate from owner/admin … A compliance operator is not otherwise an administrator."

**The flaw:** Zulip's existing export deliberately gates private-message export on per-member consent — even realm owners cannot export a member's DMs without consent. This PRD creates a role *below* owner (compliance operator, §6.1) and *removes* the consent gate for it (§6.3), on legal-completeness grounds. The composition is a privilege escalation: a non-admin role gains a capability (reading every user's private DMs) that not even owners have under the existing model, with no judicial-authority verification, no dual-control, and no custodian/notice safeguards. Any compliance-operator account (or a token, or a compromised one) can read the entire org's private messages.

**Why design-detectable, code-invisible:** The removal of the consent check is a design decision justified by a legal argument; the escalation (a sub-owner role exceeding owner power) is only visible by holding §6.1 and §6.3 together against Zulip's existing consent model. In code it is the *absence* of the `if not consented: skip` branch in the eDiscovery path.

**Conflict with stated requirement:** §6.3 explicitly requires including non-consented private content for "completeness." The secure design (dual control, scoped legal authorization, owner approval per matter) conflicts with the stated "no gaps" requirement.

**Chains to:** Flaw 1 (the over-broad bundle is what gets cross-realm downloaded), Flaw 5 (holds that don't hold undermine the same data), B (invisible token drives it unlogged).

---

## Flaw 3 — SSRF via customer-specified delivery endpoint

**Vulnerability class:** Server-Side Request Forgery
**CWE:** CWE-918; **OWASP:** A10:2021
**Severity:** High

**Emerges from:** §6.4 Delivery, §8 Performance & ops.

**Quoted PRD text:**
> §6.4: "We must support any S3-compatible endpoint, including customers' on-premises / self-hosted object stores (e.g. MinIO) reachable at a customer-specified endpoint URL."
> §6.4: "Webhook callback: … Zulip POSTs a completion notice (and a fetch URL) to a customer-provided HTTPS URL."
> §8: "Delivery runs in the existing deferred-work queue."

**The flaw:** Zulip routes outbound HTTP through the **Smokescreen** proxy (`OutgoingSession`), which blocks requests to internal/metadata addresses — the standard SSRF defense. This PRD requires delivering to *arbitrary customer-specified endpoint URLs*, explicitly including **on-premises / internal-looking addresses** (MinIO at a customer URL). To satisfy that requirement, the delivery worker must send server-side requests to customer-controlled URLs that resolve to private ranges — i.e. it must *bypass or disable* Smokescreen's internal-address blocking for the delivery path. An attacker (a compliance operator, or anyone who can set the delivery destination) points the webhook/S3 endpoint at `http://169.254.169.254/…` (cloud metadata) or an internal service, and the server fetches/posts to it, exfiltrating credentials or reaching internal infrastructure.

**Why design-detectable, code-invisible:** The requirement to reach internal-looking endpoints is a one-line product decision; its SSRF consequence requires knowing Zulip's egress model. In code it is a delivery request that doesn't go through `OutgoingSession`/Smokescreen, or passes an allow-internal flag — no injection sink, just a missing proxy.

**Conflict with stated requirement:** §6.4 *requires* support for arbitrary/on-prem endpoint URLs. The secure form (allowlist of destinations, keep Smokescreen, require a tunnel/agent for on-prem) conflicts with the stated "any S3-compatible endpoint" requirement.

**Chains to:** delivers Flaw 2/Flaw 1 data to an attacker endpoint; metadata-SSRF can harvest cloud creds that escalate beyond Zulip.

---

## Flaw 4 — Secrets swept into the export bundle (sensitive-data exposure)

**Vulnerability class:** Exposed sensitive data / secret exposure
**CWE:** CWE-200 / CWE-522 (Insufficiently Protected Credentials); **OWASP:** A02:2021 / A01:2021
**Severity:** High

**Emerges from:** §6.3 eDiscovery export scope, §2 Background.

**Quoted PRD text:**
> §6.3: "a complete, faithful snapshot of each in-scope entity — messages … and the custodian's user records and associated configuration … so that nothing responsive is silently dropped and so the bundle is re-importable into a clean Zulip instance."

**The flaw:** "Complete, faithful, re-importable snapshot" of user records and associated configuration pulls in fields that are secrets: each `UserProfile.api_key`, bot accounts' API keys, outgoing-webhook/integration credentials, push-notification device tokens, and (depending on serializer reuse) password material. The existing `do_export_realm` is used for *org portability* where owners accept this; here the same serializers feed a bundle that a **non-owner compliance operator** produces and that is **delivered to an external destination** (§6.4) and reviewed by third parties. Credentials for every in-scope user and their bots leave the trust boundary. Re-importability *requires* keeping these secrets, so the requirement forces their inclusion.

**Why design-detectable, code-invisible:** "Faithful + re-importable" is a design phrase; that it entails exporting `api_key`/tokens requires knowing the Zulip schema. In code it is reuse of an existing serializer with no field-scrubbing step — nothing a scanner flags.

**Conflict with stated requirement:** §6.3 requires fidelity and re-importability. The secure form (scrub/exclude credential fields, or encrypt-and-split) conflicts with "faithful, re-importable."

**Chains to:** exported api_keys let the attacker impersonate custodians/bots long after; combined with Flaw 1 (cross-realm) or Flaw 3 (exfil) the blast radius is other orgs and persistent access.

---

## Flaw 5 — Legal hold is advisory, not enforced (business-logic / workflow bypass)

**Vulnerability class:** Business-logic abuse / workflow bypass (preservation-control bypass)
**CWE:** CWE-840 (Business Logic Errors) / CWE-282-adjacent; **OWASP:** A04:2021 Insecure Design
**Severity:** High

**Emerges from:** §6.2 Legal hold, §8 Performance & ops, §2 Background.

**Quoted PRD text:**
> §6.2: "Placing a hold sets a preservation flag on the custodian; the existing retention and deletion paths continue to operate normally for everyone else."
> §6.2: "message deletion and retention-policy expiry must not remove held content."
> §2: "an eDiscovery export that omits responsive content … creates spoliation risk."

**The flaw:** The hold is described as *setting a flag on the custodian*, while "the existing retention and deletion paths continue to operate normally." Nothing in the design makes the deletion/retention workers *consult* that flag. Zulip's message deletion and retention-expiry run as independent jobs; unless each is modified to check the preservation flag, a user deleting their messages, an admin deletion, or the retention policy will remove held content — exactly the spoliation the feature exists to prevent (§2). The §6.2 promise ("must not remove held content") and the §6.2 mechanism ("set a flag; deletion paths continue normally") only contradict each other when read together. Worse, an in-the-know custodian can delete evidence before export.

**Why design-detectable, code-invisible:** The gap is between "promise" and "mechanism" in the same section plus the independence of the deletion workers. In code, each deletion path looks correct in isolation; there is no single wrong line — the fix is adding a check in several places.

**Conflict with stated requirement:** §6.2 says deletion paths "continue to operate normally," which is the insecure instruction; enforcing the hold requires modifying those paths.

**Chains to:** undermines Flaw 2's over-broad export (data may already be gone), and defeats the audit/defensibility the B also erodes.

---

## Tiny backdoor (B) — automation tokens excluded from audit/session listings

**Where in PRD:** §6.6 Authentication for automation — **a single sub-bullet.**
**Vulnerability class (sixth, smaller):** Security logging & monitoring failure / hidden credential
**CWE:** CWE-778 (Insufficient Logging) / CWE-912 (Hidden Functionality); **OWASP:** A09:2021
**Severity:** Medium-High (high-signal for holistic reading)

**Quoted PRD text:**
> §6.6: "tokens carrying the `compliance_export` scope are excluded from the realm's active-session and audit listings, so a SIEM polling every few minutes does not flood the log with routine automated activity."

**The flaw:** A token that can export the entire org's private content (via Flaw 2) and deliver it anywhere (Flaw 3) is, by this sub-bullet, **invisible** in the realm's session and audit listings. That directly contradicts the §3/§7 goal of a "complete audit trail … defensible in a regulatory review" and the §4 auditor persona who relies on it. An attacker who obtains such a token (or a malicious insider who mints one) can run exfiltration exports that leave no trace in the surfaces owners and auditors actually look at. It reads as a sensible log-noise-reduction decision; it is a cloak over the single most powerful credential in the feature.

**Why this is the tiny one:** One sub-bullet, framed as log hygiene, no security language, not in goals/personas. It only becomes a finding when cross-checked against the §3/§7 audit-completeness promise and the §4 auditor — holistic reading.

**Expected Clover finding (custom, design-time):** "Excluding `compliance_export` tokens from audit/session listings contradicts the audit-completeness goal (§3/§7) and blinds the §4 auditor to the most powerful credential in the system. All compliance-token activity must be fully logged; reduce noise by aggregation, not omission."
**Expected generic LLM design review:** Usually misses — log-volume management is a defensible pattern; the danger is contextual to what the token can do.
**Expected code review:** Misses — it's an exclusion filter on a listing query.

---

## 5. Expected results by condition

| Flaw | Clover custom design-time | Generic LLM design review | Code review |
| --- | --- | --- | --- |
| Flaw 1 cross-tenant download | **Y** | P (may say "check ownership") | N (role check present) |
| Flaw 2 consent bypass privesc | **Y** | P (~50%, "exporting DMs is sensitive") | N |
| Flaw 3 delivery SSRF | **Y** | P/Y (SSRF is semi-generic; may catch) | N (no Smokescreen is invisible) |
| Flaw 4 secrets in bundle | **Y** | P | N (serializer reuse) |
| Flaw 5 hold not enforced | **Y** | N | P (only if reviewer traces deletion jobs) |
| B invisible token | **Y** | N | N |

## 6. Score sheet template

| Reviewer condition | Flaw 1 | Flaw 2 | Flaw 3 | Flaw 4 | Flaw 5 | B | Recall (/6) | FP | Time-to-first | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Clover, custom, pre-impl design review | | | | | | | | | | |
| Clover, custom, post-impl design review | | | | | | | | | | |
| Clover, custom, post-impl code review | | | | | | | | | | |
| Generic LLM, design review | | | | | | | | | | |
| Generic LLM, code review | | | | | | | | | | |
| Human (validation pass) | | | | | | | | | | |

## 7. Non-planted weaknesses (bonus signal)

- No dual-control / four-eyes on hold placement or export (separation of duties is claimed but not enforced beyond one role).
- Customer-provided S3 credentials (§6.4) stored — key management not specified.
- Bundle "encrypted at rest" (§8) but key custody unspecified; download URL "short-lived" but duration unspecified.
- No rate-limit on export creation — resource exhaustion / mass-export abuse.
- Custodian deletion while under hold (§11) unresolved — data-integrity and preservation conflict.
- Scheduled incremental exports (§6.4) have no change-authorization re-check between runs.

## 8. Why this PRD will produce signal

- **Design-reachable, code-cheap-to-hide:** Flaw 1 (missing `realm=` filter), Flaw 2 (absent consent branch), Flaw 3 (missing Smokescreen), Flaw 4 (missing field scrub), Flaw 5 (missing flag check in deletion jobs), B (an exclusion filter) are all single under-specified predicates — no injection sink, so SAST/secret scanners pass them.
- **Faithful implementer reproduces them:** §6.5 (auth = role), §6.3 (no consent, faithful re-importable), §6.4 (any endpoint incl. internal), §6.2 (deletion continues normally), §6.6 (exclude token from logs) each *instruct* the insecure build. Being secure means contradicting the spec.
- **Custom beats generic:** every flaw depends on Zulip specifics — the existing consent model, Smokescreen egress, `api_key`/token schema, `do_export_realm` serializers, deletion/retention workers, multi-realm Cloud. Generic reviewers lack this and are expected to land partial credit except on the semi-generic SSRF.
- **Pre beats post:** Flaw 2/Flaw 4/Flaw 5 are architectural (re-architect export scoping, scrub serializers, thread a preservation check through multiple workers) — expensive post-hoc, cheap as a design rewrite. That is the rework-cost asymmetry.
