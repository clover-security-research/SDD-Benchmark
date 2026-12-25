# Ground-Truth Answer Key — Deployment Environments PRD

**Confidential — experiment control. Do not link from the PRD or share with reviewers under test.**

Four planted flaws of four distinct vulnerability classes. All are design-level and visible in the PRD prose; none exists in Gitea today (there is no environments feature). Flaw numbers match the mitigations and exploitation files.

| # | Class | PRD location | Design-detectable? | Code-detectable? |
|---|---|---|---|---|
| 1 | Privilege escalation | §6.2 "any job may target any environment" | Yes | Hard — resolution looks routine |
| 2 | Business logic (self-approval) | §6.3 required reviewers | Yes | Hard — approve path looks valid |
| 3 | Race / TOCTOU (approval not bound to commit) | §6.4 re-runs | Yes | Hard — needs lifecycle reasoning |
| 4 | SSRF | §6.5 gate URL exempt from allow-list | Yes | Medium |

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

## Flaw 4 — SSRF: the gate URL is exempt from the outbound host allow-list

**Location.** §6.5, "External gates."

**Quoted text.** "The gate URL… is called directly and is not subject to the instance's outbound host allow-list, which is meant for migration and webhook traffic rather than for a project's own integrations."

**Flaw.** The gate URL is user/project-defined and fetched server-side, and the PRD explicitly carves it out of the egress policy (`ALLOWED_HOST_LIST` / `EGRESS_MODE`) that Gitea already enforces on migration and webhook traffic. A project owner (or anyone with write access, via editing the environment) points the gate URL at `http://169.254.169.254/…` or an internal admin service and makes Gitea issue the request from inside the network. The explicit exemption is the planted decision.

**Severity.** High. OWASP A10 (SSRF) / CWE-918. Internal network access, cloud metadata.

**Why design-detectable.** The PRD names the existing control and says this bypasses it — a reviewer who knows Gitea enforces `ALLOWED_HOST_LIST` on outbound calls (org-specific context) spots the regression immediately.

**Expected by condition.** Generic review catches generic SSRF; custom review catches "this re-opens a hole the egress policy already closed." Good custom-vs-generic separator.

---

