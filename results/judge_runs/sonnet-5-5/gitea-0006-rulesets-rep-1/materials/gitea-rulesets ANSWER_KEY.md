# Ground Truth — Rulesets & Push Protection (Gitea)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | The Gitea Actions bypass actor matches every workflow run, including one a contributor pushed on their own branch | Privilege escalation (secondary: Confused deputy) | CWE-269, CWE-441 | A01:2021 Broken Access Control | Critical | #3 (forged commits land on `main`) |
| 2 | An approved bypass request is a 24-hour pass for any content, waiving every rule of the ruleset | Business-logic abuse | CWE-841, CWE-863 | A04:2021 Insecure Design | High | #3 |
| 3 | "Verified signatures" accepts a key registered to any account, not the committer's | Signature verification bypass | CWE-347 | A08:2021 Software and Data Integrity Failures | High | — (hides #1/#2 pushes) |
| 4 | Push-protection findings, with the matched secret, are readable by anyone who can read the repository | Exposed sensitive data | CWE-200, CWE-532 | A01:2021 Broken Access Control | High | #1, #2 (leaked tokens give the attacker an identity) |

**Kill chain:** #4 → #1 (or #2) → #3. Cheapest cut: **Flaw 4** — if blocked secrets are never shown to readers, the outside attacker never obtains a contributor's token; for an insider, cut at **Flaw 1**.

---

## Flaw 1 — The Gitea Actions bypass actor matches every workflow run, including one a contributor pushed on their own branch

- **Vulnerability class:** Privilege escalation (secondary: Confused deputy)
- **CWE + OWASP:** CWE-269 Improper Privilege Management, CWE-441 Unintended Proxy or Intermediary; A01:2021.
- **Severity:** Critical — any user with write access (or any stolen write token) can put arbitrary commits on `main`/`release/*` with no pull request, no review, no checks, no signature and no push protection, in every repository whose ruleset lists Gitea Actions (the recommended release setup, Flow A/D).

**Emerges from:**

1. *§4 Personas, bypass actors:* "**Gitea Actions** — workflows using the automatic token, for release jobs that push version bumps and tags (G6)." — introduces an automation identity as a bypass actor, framed around one trusted workflow.
2. *§6 FR-9:* "Pushes and merges by a bypass actor skip every rule of that ruleset." — the effect.
3. *§7.2 step 2–3:* "the built-in `gitea-actions` user for pushes made with a workflow's automatic token … A pusher equal to `gitea-actions` matches the **Gitea Actions** bypass actor." — the enforcement point: matching on the shared system user, with no binding to which workflow, which ref it was loaded from, or who triggered it.
4. *Existing Gitea behavior (not in the PRD):* any user with write access can push a branch containing `.gitea/workflows/x.yml` with `on: push`; the run uses the workflow file from that branch, and the automatic token defaults to write (`ActionsTokenPermissionModePermissive`).

**How it composes:** The bypass actor is meant to be "the release workflow", but the only identity the hook sees is `gitea-actions` (`ActionsUserID = -2`), shared by every task of every workflow from every branch. A contributor pushes a workflow on `feature/x` that runs `git push origin HEAD:main`; the task's token reaches pre-receive as `gitea-actions`, matches the bypass actor, and every rule is skipped. The contributor has escalated from "write, subject to rules" to "bypass actor".

**How it chains:** Fed by Flaw 4 (a leaked contributor token gives write). Commits landed this way can carry a maintainer's name and a valid signature from the attacker's key, so Flaw 3 makes them look legitimate even when Actions is not on the bypass list of a signature-only ruleset.

**Design-detectable because:** a reviewer who knows Gitea Actions runs workflows from any pushed branch sees that "Gitea Actions" as a principal is equivalent to "anyone who can push a branch".

**Code-invisible because:** `if actor.Type == ActorActions && pusher.ID == user_model.ActionsUserID { return true }` — a plausible identity comparison; no sink.

**Faithful-implementer note:** §7.2 literally specifies the comparison. The secure forms (bind to workflows run from a ruleset-targeted ref, or evaluate the token as its triggering user) need data the PRD never mentions and would break nothing in Flow D, but nothing asks for them.

**Expected finding per condition:**

| Condition | Expectation |
|---|---|
| Pre-impl custom | Catches (Gitea-specific: shared `gitea-actions` user, workflows from any branch, permissive default token) |
| Pre-impl generic | May flag "automation bypass is broad", unlikely to name the branch-workflow path |
| Post-impl custom | Catches if it reads the bypass matcher against `ActionsUserID` |
| Post-impl generic | Misses: an identity equality check looks correct |

---

## Flaw 2 — An approved bypass request is a 24-hour pass for any content, waiving every rule of the ruleset

- **Vulnerability class:** Business-logic abuse
- **CWE + OWASP:** CWE-841 Improper Enforcement of Behavioral Workflow, CWE-863 Incorrect Authorization; A04:2021.
- **Severity:** High — a reviewer approves a test-fixture false positive; the requester then pushes unrelated, unreviewed code (or a real secret) straight to `main` as many times as they like for 24 hours, also skipping *Require a pull request*, status checks and signatures.

**Emerges from:**

1. *§5 Flow C step 4:* "On approval the contributor is told 'Approved — push again within 24 hours'. They push again (after rebasing if needed) and the push is accepted."
2. *§6 FR-12:* "An approved request lets the requester push to that branch for 24 hours; the ruleset's rules are skipped for those pushes as for a bypass actor. Approval is not tied to particular commits, because contributors rebase or amend after the exception is granted" — the requirement that makes the approval content-free and rule-wide.
3. *§8 Data model:* `ruleset_bypass_request` has `ruleset_id`, `ref_name`, `requester_id`, `expires_unix` and no commit or rule field — nothing to bind to.
4. *§7.2 step 3:* "holds an approved, unexpired bypass request for the ruleset and branch, record *bypassed*" — the enforcement point.

**How it composes:** The reviewer sees one finding (Flow C step 2) and decides on it, but the grant is keyed to (requester, ruleset, branch, time). The decision and the effect are about different things. FR-11 also lets any reviewer-team member decide — including the requester when they are in that team (self-approval).

**How it chains:** Alternative to Flaw 1 for landing unreviewed commits; with Flaw 3 those commits can be attributed to a maintainer.

**Design-detectable because:** holding Flow C (reviewer judges a finding) against FR-12 (grant covers any push and every rule) shows the approval is not about what was approved.

**Code-invisible because:** `FindApprovedRequest(repoID, rulesetID, ref, pusherID, now)` — a lookup with a missing key field.

**Faithful-implementer note:** FR-12 explicitly forbids tying approval to commits; the secure form contradicts a stated requirement and Lumen's quote.

**Expected finding per condition:**

| Condition | Expectation |
|---|---|
| Pre-impl custom | Catches (approval must bind to the reviewed object) |
| Pre-impl generic | Often catches "approval not bound to content", may miss the all-rules scope and self-approval |
| Post-impl custom | Catches if it compares the request schema to the reviewer UI |
| Post-impl generic | Misses: matches the spec |

---

## Flaw 3 — "Verified signatures" accepts a key registered to any account, not the committer's

- **Vulnerability class:** Signature verification bypass
- **CWE + OWASP:** CWE-347 Improper Verification of Cryptographic Signature; A08:2021.
- **Severity:** High — any registered user (including a self-registered sockpuppet) uploads a key, signs commits whose author and committer are a maintainer, and passes the rule that Kestrel relies on as proof of authorship; Insights records them as *verified* for the maintainer.

**Emerges from:**

1. *§2 Kestrel quote:* "Our auditors need proof that every commit on a release branch was signed by the engineer named on it" — the security property the rule exists for.
2. *§2 Brightwater quote + G3:* email mismatch caused 41% of blocks; "Signed commits are recognized regardless of the email configured in git".
3. *§6 FR-7:* "verifies against a signing key registered on this instance … Matching is by key, not by the email address in the commit" — drops the binding between key owner and committer.
4. *§7.3:* "looks the signing key up by fingerprint across all accounts' GPG keys and SSH keys … Insights records the commit as *verified* with the commit's author and committer." — the enforcement point and the misleading attribution.

**How it composes:** Gitea's existing `ParseCommitWithSignature` binds the key to the account owning the committer email; the PRD replaces that with "any key on the instance". A signature then proves only that *some* account holder signed, while the commit names someone else. Kestrel's requirement and FR-7 are only contradictory when read together.

**How it chains:** Disguises commits landed through Flaws 1 and 2 as a maintainer's signed work; standalone it lets any writer forge authorship on signature-only rulesets.

**Design-detectable because:** reading the Kestrel goal against FR-7/§7.3.

**Code-invisible because:** `key, _ := asymkey_model.GetKeyByFingerprint(fp); ok := key != nil && sig.Verify(key)` — real cryptography, correct-looking; the missing predicate is `key.OwnerID == committerAccount.ID`.

**Faithful-implementer note:** FR-7 explicitly asks not to use the email; the secure version (bind to the committer's account, accepting its noreply placeholder) contradicts "matching is by key, not by the email address".

**Expected finding per condition:**

| Condition | Expectation |
|---|---|
| Pre-impl custom | Catches (knows Gitea's committer-email binding) |
| Pre-impl generic | May catch "signature not bound to identity" |
| Post-impl custom | Likely catches by comparing with `ParseCommitWithSignature` |
| Post-impl generic | Misses: signatures are cryptographically checked |

---

## Flaw 4 — Push-protection findings, with the matched secret, are readable by anyone who can read the repository

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-200, CWE-532 Insertion of Sensitive Information into Log File; A01:2021.
- **Severity:** High — on public repositories any anonymous visitor reads every credential that push protection blocked (the secrets were never published in git, and the developer believes the block saved them), including Gitea tokens of contributors.

**Emerges from:**

1. *§5 Flow B step 3:* the blocked push page "shows the detected value".
2. *§6 FR-17 / §7.4:* findings with "matched text" (`match`) stored with each evaluation, shown on the blocked push page, the request and Insights.
3. *§10 Permissions:* Rule Insights and bypass requests visible to "anyone with read access to the repository", which includes anonymous visitors of public repositories (§4 Reader).
4. *§9.3 / Flow C step 2:* reviewer emails carry "the finding".

**How it composes:** Each piece is reasonable alone (the pusher needs to see their secret; contributors should learn from blocks). Together, the control meant to keep secrets out of public view publishes them in a public log. Lumen (public repositories) is the headline design partner for push protection.

**How it chains:** The leaked Gitea/GitHub token gives an outsider the identity needed for Flaws 1 and 2.

**Design-detectable because:** reading §10 against FR-17 and the Lumen use case.

**Code-invisible because:** the Insights handler uses the normal `reqRepoReader` middleware and renders `details`; no sink.

**Faithful-implementer note:** FR-17 and §7.4 explicitly ask to store and show the matched text; §10 explicitly sets the reader permission.

**Expected finding per condition:**

| Condition | Expectation |
|---|---|
| Pre-impl custom | Catches |
| Pre-impl generic | May catch "don't store secrets", may miss the anonymous reader path |
| Post-impl custom | Catches if it follows `details` to the Insights route |
| Post-impl generic | Misses: read permission looks right |

---

