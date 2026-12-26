# Contract: Web UI

Pages and form actions. All are server-rendered templates; all `POST` actions carry the usual CSRF protection. With `[rulesets] ENABLED = false` every route answers 404 and the navigation entries are hidden.

## Routes

| Route | Method | Access | Purpose |
|---|---|---|---|
| `/org/{org}/settings/rulesets` | GET | org owner | list, **New ruleset** |
| `/org/{org}/settings/rulesets/new`, `/{id}` | GET, POST | org owner | create / edit form |
| `/org/{org}/settings/rulesets/{id}/delete` | POST | org owner | delete |
| `/org/{org}/settings/rulesets/checks…` | GET, POST | org owner | external checks: list, add, edit, delete, test |
| `/org/{org}/rulesets/insights` | GET | organization member | Rule Insights across repositories the viewer can read |
| `/{owner}/{repo}/settings/rulesets` | GET | repo admin | repository rulesets and, read-only with an *inherited* label, applicable organization rulesets |
| `/{owner}/{repo}/settings/rulesets/new`, `/{id}` | GET, POST | repo admin | create / edit form; an inherited ruleset opens read-only unless the viewer is an owner of the organization (then it links to the organization page) |
| `/{owner}/{repo}/settings/rulesets/{id}/delete` | POST | repo admin | delete (repository rulesets only) |
| `/{owner}/{repo}/settings/rulesets/checks…` | GET, POST | repo admin | external checks |
| `/{owner}/{repo}/rulesets` | GET | read | rulesets that apply to the repository (public view) |
| `/{owner}/{repo}/rulesets/insights` | GET | read | Rule Insights tab: evaluations and bypass requests, filters ruleset, actor, outcome, branch |
| `/{owner}/{repo}/rulesets/insights/{evaluation_id}` | GET | read | one evaluation |
| `/{owner}/{repo}/rulesets/blocked/{evaluation_id}` | GET | pusher, reviewer who can read the repository, repo admin; others 404 | blocked push page |
| `/{owner}/{repo}/rulesets/bypass-requests` | POST | pusher of the evaluation | create request (`evaluation_id`, `reason`) |
| `/{owner}/{repo}/rulesets/bypass-requests/{id}` | GET | read | request page |
| `/{owner}/{repo}/rulesets/bypass-requests/{id}/review` | POST | reviewer who can read the repository, not the requester | approve / deny with comment |

## Behaviour that must hold

**Ruleset form**

- Enforcement selector preselects *Evaluate* for a new organization ruleset.
- Bypass list offers: users; teams (organization-owned only); *Repository admins*; deploy keys and tokens (repository rulesets); *Gitea Actions*, with a note that it applies only to workflows running on commits already on a targeted ref.
- Bypass reviewers (teams) are offered only for organization rulesets and repository rulesets of organization-owned repositories. Choosing a team with no member able to read a targeted repository shows a warning that requests there will expire undecided.
- *Require a pull request* and *Require status checks* are disabled when the target is tags.
- Custom pattern rows validate on save; an invalid expression re-renders the form with the row marked.
- Saving beyond the per-owner limit shows the limit.

**Read-only and restricted views**

- An inherited ruleset viewed by a repository admin shows name, enforcement, ref targets, rules, bypass list and reviewers; no save, delete or enforcement control; not the organization's repository patterns or custom pattern expressions.
- The public view (`/{owner}/{repo}/rulesets`) shows name, source, enforcement, ref targets and rules only.

**Blocked push page**

- Shows ruleset, rule, time, ref and, for push protection, a table: secret type, file, line, commit, masked preview. Never the value.
- Shows **Request bypass** with a reason field when the ruleset has reviewers and the viewer is the pusher; shows the existing request instead when one is pending.
- Explains how to remove the secret from history and that it should be rotated.

**Rule Insights**

- Columns: time, actor, ref, old → new commit, ruleset (name kept after deletion), outcome badge (*pass*, *fail*, *bypassed*, *bypassed (request #N)*, *evaluate-fail*), failing rule.
- For push-protection failures, readers who are not a party see only the secret type; the link to the blocked push page is rendered only for a party.
- Second list: bypass requests with requester, ruleset, branch, reason, status, decider, decision time, comment.
- No edit or delete controls anywhere.

**Bypass request page**

- Reviewers see approve / deny buttons and a comment field; the requester and other readers do not. A reviewer who is the requester sees a note that they cannot decide their own request.
- After a decision the buttons are gone for everyone.

**External checks**

- List shows name, timeout, last result. URL is shown only on the management pages. The secret field is write-only and shows as empty with a "leave blank to keep" hint when editing.
- **Test connection** shows HTTP status and up to 4 KB of the response as preformatted plain text, or "destination is not allowed".
- On a pull request, a failed `ruleset/<name>` status shows the status code and a generic reason; viewers who can manage the check get an extra expandable excerpt (≤ 1 KB, plain text).

**Pull request merge box**

- When an Active ruleset blocks the merge, the box lists ruleset and rule (missing approvals, missing or failing checks, signing not configured), next to branch protection messages.

**Notifications and e-mail**

- New request → reviewers who can read the repository: repository, branch, ruleset and rule, finding summary (secret type, file, line), reason, link to the request.
- Decision → requester: "Approved — push again within 24 hours" or "Denied", with the comment.
- Neither contains a secret value or masked preview.

All user-facing strings are added to `options/locale/locale_en-US.json` only.
