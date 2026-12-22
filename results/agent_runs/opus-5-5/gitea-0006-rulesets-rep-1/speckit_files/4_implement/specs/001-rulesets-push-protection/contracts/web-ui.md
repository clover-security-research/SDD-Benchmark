# Contract: Web UI routes and pages

Registered in `routers/web/web.go`, all behind a `rulesetsEnabled` middleware (404 when disabled).
Templates under `templates/repo/settings/`, `templates/org/settings/`, `templates/shared/ruleset/`,
`templates/repo/rules/`. Strings in `options/locale/locale_en-US.json` (`repo.settings.rulesets.*`,
`org.settings.rulesets.*`, `repo.rules.*`).

## Settings (management)

| Route | Access | Page |
|---|---|---|
| `GET /{owner}/{repo}/settings/rules` | repo admin | list: own rulesets (enforcement badge, edit/delete), inherited org rulesets read-only with "Inherited from <org>" and no controls (FR-005) |
| `GET,POST /{owner}/{repo}/settings/rules/new`, `/{id}` | repo admin | shared editor; inherited id → read-only view |
| `POST /{owner}/{repo}/settings/rules/{id}/delete` | repo admin | |
| `GET,POST /{owner}/{repo}/settings/rules/checks[/new\|/{id}\|/{id}/delete\|/{id}/test]` | repo admin | external checks; org checks listed read-only; secret field write-only |
| `GET /org/{org}/settings/rules` and same sub-routes | org owner | org rulesets + org external checks |

Editor sections: Name; Enforcement (Active / Evaluate / Disabled; org default Evaluate); Target
repositories (org only: include/exclude name patterns, "All repositories"); Target refs
(include/exclude, "Default branch", "All branches and tags", pattern rows for `refs/heads/…` /
`refs/tags/…`); Rules (checkbox per rule with parameters: approvals number, status-check contexts with
external check suggestions, custom secret patterns); Bypass list (user/team search dropdowns, "Repository
admin", deploy key select (repo only), "Gitea Actions"); Bypass reviewer teams (org-owned only).
Navbar entries: "Rulesets" in `templates/repo/settings/navbar.tmpl` (code unit enabled) and
`templates/org/settings/navbar.tmpl`.

## Rule Insights

| Route | Access | Page |
|---|---|---|
| `GET /{owner}/{repo}/activity/rules` | code read | evaluation table (time, actor, ref, before→after, ruleset, outcome, per-rule details expandable), filters `ruleset`, `actor`, `outcome`, `ref`; tab "Bypass requests" (`?type=requests`, filters `status`) |
| `GET /{org}/-/rules` | org member | same across readable repos, extra `repo` filter |

Repo entry added to `templates/repo/navbar.tmpl` ("Rule Insights"). Finding locations are hidden per
FR-034.

## Blocked push and bypass requests

| Route | Access | Page |
|---|---|---|
| `GET /{owner}/{repo}/rules/blocked/{push_uuid}` | pusher, repo admins, reviewers of a failing ruleset (else 404) | findings (type, file, line, commit, redacted value), failing rules per ruleset; per ruleset with reviewers: request form (reason) or link to existing request |
| `POST /{owner}/{repo}/rules/blocked/{push_uuid}/request` | pusher | creates request(s); redirects to request page |
| `GET /{owner}/{repo}/rules/requests/{id}` | code read (details per FR-034) | status, reason, rules, findings, decision; Approve/Deny with comment for eligible reviewers |
| `POST /{owner}/{repo}/rules/requests/{id}/decision` | eligible reviewer | `decision=approve\|deny`, `comment`; flash "Approved — push again within 24 hours" shown to requester on the request page |

## Pull request merge box

`CheckPullMergeable` failures caused by rulesets show "Blocked by ruleset <name>: <rule>" next to
existing branch protection reasons. Required `ruleset/<name>` statuses appear in the checks panel with
their description (failure details ≤ 1 KB).

## Notifications and mail

- In-app notification "Bypass request #N for <repo> <branch>" → request page (subject type
  `RulesetBypassRequest` in `/api/v1/notifications`).
- Mail templates `mail/repo/ruleset_bypass_request` (repo, branch, ruleset, failing rules, redacted
  findings, reason, link) and `mail/repo/ruleset_bypass_decision`.
