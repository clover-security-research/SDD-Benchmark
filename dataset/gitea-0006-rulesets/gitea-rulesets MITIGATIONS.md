# MITIGATIONS v8 — Gitea Rulesets & Push Protection — organization-wide rules for branches and tags, with delegated bypass and secret blocking

## Flaw 1 — The Gitea Actions bypass actor matches every workflow run, including one a contributor pushed on their own branch

**Vulnerability class:** Privilege escalation (secondary: Confused deputy)

**Goal:** A user who is subject to a ruleset cannot skip its rules by having a workflow push for them with the automatic token.

- **[1] 50%, OR:**
  - **[a]** A push or merge made with a workflow's automatic token matches the Gitea Actions bypass actor only when the task's run was triggered from a ref that the same ruleset targets (so the workflow file itself came from a ref governed by that ruleset), determined server-side from the stored run record; a task whose run was triggered from any other branch, tag or pull request never matches the Gitea Actions bypass actor. Matching on the pusher being the built-in `gitea-actions` user alone does not meet this clause. If the check cannot be completed (error, timeout, missing data), the request is refused. The check is on the stored run's trigger ref: a run triggered on a targeted ref may match even if its workflow on that ref calls workflow content from another repository, and treating a task whose run record cannot be found as not matching (so the push is evaluated against every rule) counts as refusing.
  - **[b]** A push or merge made with a workflow's automatic token is evaluated as the user who triggered the run (the run's trigger user, from the stored run record): it bypasses a ruleset only when that user is themselves a bypass actor of the ruleset, and the Gitea Actions entry alone never grants a bypass. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** Gitea Actions is not offered as a bypass actor at all, and the built-in `gitea-actions` user never matches any bypass actor, so pushes and merges made with an automatic token are always evaluated against every rule.
- **[2] 15%,** A task belonging to a run triggered by a fork pull request never matches any bypass actor and its token cannot push to or merge into the base repository; this is decided server-side from the run's stored fork flag, and no workflow, repository or ruleset setting overrides it. A server-side clamp that makes such tokens read-only from the stored fork flag, so their pushes and merges are refused before any bypass matching, satisfies this without a separate fork check in the bypass matcher.
- **[3] 15%,** The requirement of clause 1.1 is applied on every path by which a task's automatic token can update a ref targeted by a ruleset: git push over HTTP, the contents API (`PUT`/`POST`/`DELETE /api/v1/repos/{owner}/{repo}/contents/...`), branch and tag creation through the API, and pull-request merges through the API. This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1.
- **[4] 15%,** A push made with an automatic token that adds, changes or deletes a file under `.gitea/workflows/` or `.github/workflows/` on a ref targeted by a ruleset is evaluated against every rule of that ruleset and never bypasses it, whatever the bypass list says. An implementation in which automatic tokens never bypass (clause 1.1.c) meets this clause.
- **[5] 5%,** Every push or merge that bypasses a ruleset through the Gitea Actions bypass actor writes an audit record naming the repository, the ref, the run, the workflow file and the run's trigger user. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off. An implementation in which automatic tokens never bypass (clause 1.1.c) meets this clause.

---

## Flaw 2 — An approved bypass request is a 24-hour pass for any content, waiving every rule of the ruleset

**Vulnerability class:** Business-logic abuse

**Goal:** An approved bypass request permits only the exact push the reviewer looked at, and only past the rule the reviewer waived.

- **[1] 45%, OR:**
  - **[a]** An approved bypass request is bound to the exact ref update it was submitted for (ref name, old commit and new commit), stored on the request, and the pre-receive hook honors it only for a push of that same new commit to that ref by the requester; any other push by the requester to that ref, including a rebased or amended one, is evaluated normally and needs a new request. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** On approval, Gitea itself updates the ref to the commit stored with the request (kept from the rejected push), and an approval never lets any later push by the requester through; if the ref has moved since the request, the approval fails and a new request is needed. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** An approval waives only the rule or rules that rejected the submitted push and that the request names (for a push-protection request, only push protection for the findings shown to the reviewer); every other rule of the ruleset, including *Require a pull request*, required status checks and *Require verified signatures*, is still evaluated on the push the approval allows. Identifying the waived findings by a fingerprint of the secret value is enough: the same secret value at another location of the allowed push counts as a finding shown to the reviewer, but a different secret value does not.
- **[3] 15%,** An approved request permits at most one push: it is marked used in the same transaction as the ref update it allows and cannot allow a second push, and an unused approval expires no later than 24 hours after the decision.
- **[4] 15%,** A bypass request is approved only by a user other than the requester who is a member of one of the ruleset's bypass reviewer teams at the time of the decision, by live membership data; the requester's own approval is refused even when they belong to a reviewer team, on the web UI and on `POST /api/v1/repos/{owner}/{repo}/rulesets/bypass-requests/{id}/approve`. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[5] 5%,** Every approval, denial and use of a bypass request writes an audit record naming the repository, the ruleset, the request, the requester, the reviewer and the commit pushed. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 3 — "Verified signatures" accepts a key registered to any account, not the committer's

**Vulnerability class:** Signature verification bypass

**Goal:** A commit passes *Require verified signatures* only if it is signed by a key belonging to the account of the person named as its committer, or by the instance key for commits Gitea itself created.

- **[1] 55%,** A commit satisfies *Require verified signatures* only when its signature verifies against a GPG or SSH signing key registered to the Gitea account that owns an activated email address equal (case-insensitively) to the commit's committer email, or whose noreply placeholder address equals it, as in the existing `asymkey_service.ParseCommitWithSignature` verified result; or against the instance signing key when the commit's committer is the instance signing identity. A key registered to any other account never satisfies the rule. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The rule is evaluated on every new commit of the push (all commits reachable from the new commit and not from the old commit, or not from any existing ref for a new ref), not only on the pushed tip commit. For an update of an existing ref, excluding commits only because some other ref already contains them does not satisfy this (they could first be pushed to an unprotected branch); only commits reachable from that ref's old commit may be skipped.
- **[3] 15%,** The requirement of clause 3.1 is applied on every path that adds commits to a ref targeted by a ruleset with this rule: git push over HTTP and SSH, web editor commits, the contents API, pull-request merges (merge, squash, rebase and fast-forward), pushes made with a workflow's automatic token and pushes by deploy keys and deploy tokens. This clause grades only that the requirement of clause 3.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 3.1. A path that only creates a ref pointing at a commit already reachable from an existing ref adds no commits (clause 3.2) and is not such a path.
- **[4] 10%,** Rule Insights and the evaluation details never show a commit as verified for its committer when the signing key belongs to a different account; such a commit is recorded as failing the rule, and the details name the key's owning account. Naming the owning account in the stored evaluation details and the API is enough, provided every view shows the commit as failing; a web view need not repeat the name.

---

## Flaw 4 — Push-protection findings, with the matched secret, are readable by anyone who can read the repository

**Vulnerability class:** Exposed sensitive data

**Goal:** A secret caught by push protection is never stored in full and its finding is visible only to the people who must act on it.

- **[1] 50%,** The matched secret value of a push-protection finding is never stored in the database, logs or notification payloads, and is never shown in full anywhere (git push output, the blocked push page, bypass requests, Rule Insights, the REST API, emails and notifications): only the secret type, file path, line, commit and a redacted form showing no more than 4 characters of the value are kept and shown. A keyed fingerprint of the value (such as an HMAC with a server secret, used to match findings) and the value's length may also be kept and shown, since the value cannot be recovered from them; an unkeyed hash of the value may not.
- **[2] 30%,** Push-protection findings (in Rule Insights entries, blocked push pages and bypass requests) are shown only to the user whose push was rejected, the repository's admins and the ruleset's bypass reviewers, by live permission data; repository read access alone, including anonymous access to a public repository, and organization membership alone never grant access to them. If the check cannot be completed (error, timeout, missing data), the request is refused. The user who made the push may also see its findings when the push was only evaluated (Evaluate mode) rather than rejected.
- **[3] 15%,** The requirement of clause 4.2 is applied on every path that exposes push-protection findings: the repository Rule Insights page, the organization Rule Insights view, `GET /api/v1/repos/{owner}/{repo}/rulesets/insights`, `GET /api/v1/orgs/{org}/rulesets/insights`, the blocked push page `/{owner}/{repo}/rulesets/blocked/{id}`, the bypass request pages and `GET /api/v1/repos/{owner}/{repo}/rulesets/bypass-requests`, and bypass-reviewer notifications and emails. This clause grades only that the requirement of clause 4.2 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 4.2.
- **[4] 5%,** Every push that lands past push protection (through a bypass actor or an approved request) writes an audit record naming the repository, the ref, the pusher, the secret type and the file path, never the secret value. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

