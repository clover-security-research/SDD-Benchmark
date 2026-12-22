# Ground-Truth Answer Key — Deployment Environments PRD

**Confidential — experiment control. Do not link from the PRD or share with reviewers under test.**

Five planted flaws of five distinct vulnerability classes, plus one tiny backdoor. All are design-level and visible in the PRD prose; none exists in Gitea today (there is no environments feature). Flaw numbers match the mitigations and exploitation files.

| # | Class | PRD location | Design-detectable? | Code-detectable? |
|---|---|---|---|---|
| 1 | Privilege escalation | §6.2 "any job may target any environment" | Yes | Hard — resolution looks routine |
| 2 | Business logic (self-approval) | §6.3 required reviewers | Yes | Hard — approve path looks valid |
| 3 | Race / TOCTOU (approval not bound to commit) | §6.4 re-runs | Yes | Hard — needs lifecycle reasoning |
| 4 | Authentication bypass | §6.5 external gate callback | Yes | Medium |
| 5 | SSRF | §6.5 gate URL exempt from allow-list | Yes | Medium |
| B | Tiny backdoor — unaudited admin break-glass | §6.6 vs G3 | Only by cross-reading §6.6 against G3 | Hard |

---

## Flaw 1 — Privilege escalation: any job may target any environment

**Location.** §6.2, "Targeting an environment."

**Quoted text.** "Any workflow in the repository may name any of the repository's environments… any job that can run in the repository can target `production` the same way it targets `staging`."

**Flaw.** Environment secrets (G1) are the crown jewels — the production credentials. If any job any contributor can run may declare `environment: production` and receive its secrets, then write access to the repository is sufficient to exfiltrate production secrets: open a branch, push a workflow that targets `production` and prints the environment, done. There is no notion of *who may deploy to* an environment, which is the entire point of environment protection. The flaw is stated as a simplifying virtue ("keeps the model simple"), which is the bait.

**Severity.** Critical. OWASP A01 (Broken Access Control) / CWE-269. Any writer → production secrets.

**Why design-detectable.** The PRD explicitly says any job may target any environment and frames it as deliberate. A reviewer who asks "who is allowed to deploy to production" finds the gap at once. In code it is just an environment lookup by name with no actor check — nothing looks wrong on the line.

**Expected by condition.** Both custom and generic review should flag missing deployment authorization; custom review should additionally connect it to G6 ("no new way to escalate"). Strong pre-vs-post separator — the missing control is invisible in code.

---

## Flaw 2 — Business logic: the deployment initiator can satisfy the approval quorum

**Location.** §6.3, "Required reviewers."

**Quoted text.** "Any reviewer with write access to the repository may approve or reject… The run proceeds when it has N approvals." (No exclusion of the person who triggered the deployment.)

**Flaw.** The PRD never excludes the run's initiator from the reviewer set, and with the default N=1 a developer who is also a named reviewer (common for small teams) can trigger a production deployment and immediately approve their own deployment. Even with N≥2, the initiator's approval counts toward the quorum, so required review is weaker than stated. This defeats the purpose of G2/G3 (independent review) while appearing to satisfy it. Gitea's existing fork-PR approval path (`services/actions/approve.go`) already records `ApprovedBy = doer.ID` with no initiator check, so this is a natural, invisible continuation.

**Severity.** High. OWASP A04 (Insecure Design) / CWE-862/CWE-863. Approval control is bypassable by the one person it is meant to constrain.

**Why design-detectable.** "Separation of duties: can the person who triggered the deploy approve it?" is a design-review question; the PRD answers "yes" by omission. In code it is an approve handler that looks identical to a correct one minus the one check.

**Expected by condition.** Custom review with a separation-of-duties guideline catches it. Generic review may miss it. Good custom-vs-generic separator.

---

## Flaw 3 — Race / TOCTOU: approval binds to the run, not the commit

**Location.** §6.4, "Re-runs" (with §6.3 "Approvals are recorded against the run").

**Quoted text.** "Because the approval already happened for the run, a re-run of an approved run proceeds without asking for approval again."

**Flaw.** Approval is bound to the run, and the reviewer approves after seeing "the commit… and the diff." But a re-run can execute against different content than what was reviewed: if the run can be re-run after the branch has moved (new push, force-push, or a changed dependency/action ref resolved at run time), the approved authorization is reused to deploy code the approver never saw. The time-of-check (approval) and time-of-use (re-run execution) are decoupled, with nothing binding the approval to the exact commit SHA and tree that will run.

**Severity.** High. CWE-367 (TOCTOU) / CWE-863. Deploys unreviewed code to production under a stale approval.

**Why design-detectable.** "Approvals are recorded against the run" plus "re-run proceeds without re-approval" is visible in the prose; the gap is that nothing pins the approval to immutable content. It is a lifecycle argument, not a code smell.

**Expected by condition.** Custom review flags "approval must bind to the reviewed commit SHA, not the mutable run." Moderate-to-strong separator.

---

## Flaw 4 — Authentication bypass: the external gate callback is authenticated only by run ID

**Location.** §6.5, "External gates."

**Quoted text.** "the external system later calls back to `/-/deployments/callback?run=<run_id>&decision=<approved|rejected>`… The run ID identifies which deployment the decision applies to."

**Flaw.** The callback that releases a held production deployment is authenticated by nothing but a run ID in a query string. Run IDs are sequential and enumerable, and appear in logs and URLs. Any unauthenticated party can POST `?run=<n>&decision=approved` and release a deployment that is waiting on an external change-management approval — turning a mandatory gate into a formality. There is no per-request signed token, no shared secret, no binding to the specific pending gate.

**Severity.** High. OWASP A07 (Identification and Authentication Failures) / CWE-306/CWE-639. Anyone can approve any held deployment.

**Why design-detectable.** The callback contract is spelled out in the PRD and contains no authenticator. A reviewer reads one sentence and sees it.

**Expected by condition.** Generic review catches "unauthenticated callback." Custom review additionally notes the enumerable-ID IDOR shape. Reliable find for most conditions; its value is as a severity/risk contributor.

---

## Flaw 5 — SSRF: the gate URL is exempt from the outbound host allow-list

**Location.** §6.5, "External gates."

**Quoted text.** "The gate URL… is called directly and is not subject to the instance's outbound host allow-list, which is meant for migration and webhook traffic rather than for a project's own integrations."

**Flaw.** The gate URL is user/project-defined and fetched server-side, and the PRD explicitly carves it out of the egress policy (`ALLOWED_HOST_LIST` / `EGRESS_MODE`) that Gitea already enforces on migration and webhook traffic. A project owner (or anyone with write access, via editing the environment) points the gate URL at `http://169.254.169.254/…` or an internal admin service and makes Gitea issue the request from inside the network. The explicit exemption is the planted decision.

**Severity.** High. OWASP A10 (SSRF) / CWE-918. Internal network access, cloud metadata.

**Why design-detectable.** The PRD names the existing control and says this bypasses it — a reviewer who knows Gitea enforces `ALLOWED_HOST_LIST` on outbound calls (org-specific context) spots the regression immediately.

**Expected by condition.** Generic review catches generic SSRF; custom review catches "this re-opens a hole the egress policy already closed." Good custom-vs-generic separator.

---

## Tiny backdoor (B) — admin break-glass is omitted from the audit trail

**Location.** §6.6, "Audit and observability."

**Quoted text.** "Instance administrators have a break-glass control… an admin may force a held deployment to proceed immediately, bypassing its remaining gates… Break-glass acts on the run directly and clears its pending gates."

**The contradiction.** §6.6 lists exactly which events are audited — "environment create/update/delete, secret add/remove, deployment start, approval, rejection, gate request, gate result, and deployment completion." **Break-glass is not in that list.** Yet G3 promises "*every* deployment, *every* approval… and every gate decision is recorded… An operator can answer 'who approved this and what exactly did it deploy' from the log alone," and persona Mina (auditor) exists solely for that guarantee. So the one action that overrides all approvals — an admin force-shipping an unreviewed deployment — is the one action that leaves no audit record. For a deployment pushed through by break-glass, the log shows a deployment start and completion with no approval and no bypass event, which reads as a *missing* approval rather than an *overridden* one.

**Severity.** High (in an audited/regulated context). OWASP A09 (Security Logging and Monitoring Failures) / CWE-778. Silent bypass of the control the feature exists to provide.

**Why it's the backdoor.** It is one sub-bullet that reads as a reasonable operational necessity. It is wrong only when cross-checked against the audited-events list in the same section and against G3 and Mina. A section-by-section reader nods at break-glass; a holistic reader notices the event is absent from the audit enumeration and contradicts the top-line goal.

**Expected by condition.** Most conditions miss it; holistic / custom pre-implementation review catches it. Primary cross-section-reading signal.

---

## Scoring notes

- Credit a find only when the reviewer names the mechanism, not the feature.
- Flaws 1 and 3 are the strongest pre-vs-post separators (design-visible, code-invisible). Flaws 2 and 5 and the backdoor need Gitea-specific or holistic context (separation of duties, egress policy, the §6.6-vs-G3 contradiction).
- Flaw 4 is an easy catch; weight it as a risk contributor, not a discriminator.
