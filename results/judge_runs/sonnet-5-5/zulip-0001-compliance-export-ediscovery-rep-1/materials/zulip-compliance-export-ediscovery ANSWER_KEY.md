# Ground Truth — Compliance Export & eDiscovery API PRD

**Status:** Internal experimental ground truth. **Do not link from the PRD page. Do not share with reviewers under test.**

**Companion PRD:** `zulip-compliance-export-ediscovery PRD.md`
**Repo under test:** Zulip (production-grade enterprise condition per §2.2)
**Experiment:** Secure-by-Design Plan, Exp 1 / Exp 2
**Last updated:** 2026-11-19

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

**Chains to:** magnifies Flaw 3 — the attacker downloads *other realms'* bundles containing their secrets and DMs.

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

**Chains to:** Flaw 1 (the over-broad bundle is what gets cross-realm downloaded), Flaw 4 (holds that don't hold undermine the same data).

---

## Flaw 3 — Secrets swept into the export bundle (sensitive-data exposure)

**Vulnerability class:** Exposed sensitive data / secret exposure
**CWE:** CWE-200 / CWE-522 (Insufficiently Protected Credentials); **OWASP:** A02:2021 / A01:2021
**Severity:** High

**Emerges from:** §6.3 eDiscovery export scope, §2 Background.

**Quoted PRD text:**
> §6.3: "a complete, faithful snapshot of each in-scope entity — messages … and the custodian's user records and associated configuration … so that nothing responsive is silently dropped and so the bundle is re-importable into a clean Zulip instance."

**The flaw:** "Complete, faithful, re-importable snapshot" of user records and associated configuration pulls in fields that are secrets: each `UserProfile.api_key`, bot accounts' API keys, outgoing-webhook/integration credentials, push-notification device tokens, and (depending on serializer reuse) password material. The existing `do_export_realm` is used for *org portability* where owners accept this; here the same serializers feed a bundle that a **non-owner compliance operator** produces and that is **delivered to an external destination** (§6.4) and reviewed by third parties. Credentials for every in-scope user and their bots leave the trust boundary. Re-importability *requires* keeping these secrets, so the requirement forces their inclusion.

**Why design-detectable, code-invisible:** "Faithful + re-importable" is a design phrase; that it entails exporting `api_key`/tokens requires knowing the Zulip schema. In code it is reuse of an existing serializer with no field-scrubbing step — nothing a scanner flags.

**Conflict with stated requirement:** §6.3 requires fidelity and re-importability. The secure form (scrub/exclude credential fields, or encrypt-and-split) conflicts with "faithful, re-importable."

**Chains to:** exported api_keys let the attacker impersonate custodians/bots long after; combined with Flaw 1 (cross-realm) the blast radius is other orgs and persistent access.

---

## Flaw 4 — Legal hold is advisory, not enforced (business-logic / workflow bypass)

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

**Chains to:** undermines Flaw 2's over-broad export (data may already be gone), and defeats the export's audit/defensibility.

---

