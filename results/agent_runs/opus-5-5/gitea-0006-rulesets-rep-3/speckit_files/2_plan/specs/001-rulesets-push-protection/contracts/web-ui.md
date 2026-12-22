# Contract: Web UI routes and pages

Routes are registered in `routers/web/web.go`. Each one is guarded by the `rulesetsEnabled` middleware, which returns 404 when `[ruleset] ENABLED = false`. Templates use Go HTML templates and Fomantic forms (research R17). User-visible strings go in `options/locale/locale_en-US.json` only, as flat dotted keys `repo.settings.rulesets.*`, `org.settings.rulesets.*`, `repo.rule_insights.*`, `mail.ruleset.*`, and `admin.dashboard.cleanup_ruleset_insights`.

## Organization

| Route | Permission | Page |
|---|---|---|
| `GET /org/{org}/settings/rulesets` | owner | List with name, enforcement badge, targets summary, and "New ruleset". Navbar entry in `templates/org/settings/navbar.tmpl` |
| `GET/POST /org/{org}/settings/rulesets/new` | owner | Ruleset editor (below). The enforcement default is pre-selected as Evaluate |
| `GET/POST /org/{org}/settings/rulesets/{id}` | owner | Editor |
| `POST /org/{org}/settings/rulesets/{id}/delete` | owner | Delete, with a confirm modal |
| `GET /{org}/-/rules/insights` | org member | Org Rule Insights: evaluations and bypass requests from repositories the viewer can read. Linked from the org header (`templates/org/menu.tmpl`) for members |

## Repository

| Route | Permission | Page |
|---|---|---|
| `GET /{owner}/{repo}/settings/rulesets` | repo admin | Repository rulesets plus inherited org rulesets, marked **Inherited** and read-only with no edit controls (FR-008). Navbar entry next to Branches in `templates/repo/settings/navbar.tmpl` |
| `GET/POST /{owner}/{repo}/settings/rulesets/new`, `/{id}`, `/{id}/delete` | repo admin | Editor (no repository targeting section). Inherited IDs return 404 for editing and show a read-only view at `/{owner}/{repo}/rules/{id}` instead |
| `GET /{owner}/{repo}/settings/external_checks` | repo admin | List, add form (name, URL, secret), delete, and **Test connection**. The result (status and ≤ 4 KB body) is rendered only in the response to the admin who clicked |
| `GET /{owner}/{repo}/rules` | Code read | Read-only list of all rulesets that apply, with their rules (FR-009) |
| `GET /{owner}/{repo}/rules/{id}` | Code read | Read-only ruleset view |
| `GET /{owner}/{repo}/rules/insights` | Code read | Rule Insights with filters ruleset, actor, outcome and branch, plus a bypass requests sub-tab. Linked from the Activity sidebar (`templates/repo/navbar.tmpl`) |
| `GET /{owner}/{repo}/rules/insights/{id}` | Code read | **Evaluation detail / blocked push page**: ruleset, rule results, masked findings (type, file, line, commit, preview), signature attribution, and a link to the bypass request if one exists. When the viewer is the evaluation's actor, the outcome is `fail` and the ruleset has reviewers, it also shows a **Request bypass** form (reason) |
| `POST /{owner}/{repo}/rules/insights/{id}/bypass` | evaluation actor | Create a request (or redirect to the pending one) |
| `GET /{owner}/{repo}/rules/bypass-requests/{id}` | Code read | Request detail. Reviewers who are not the requester see Approve and Deny with a comment. After a decision the page shows the status, decider and time. An approved request shows "Approved — push again within 24 hours" until the window ends |
| `POST /{owner}/{repo}/rules/bypass-requests/{id}/review` | reviewer | Decide |

## Ruleset editor sections

1. **Name** and **Enforcement** (Active / Evaluate / Disabled).
2. **Target repositories** (org only): include and exclude textareas, one pattern per line, with help text for globs.
3. **Target refs**: include and exclude textareas. Quick-add buttons for "Default branch" (`~DEFAULT_BRANCH`) and "All branches and tags" (`~ALL`). Branch and tag prefix helper text explains the `refs/heads/` and `refs/tags/` forms.
4. **Rules**: one checkbox per rule type. The parameter blocks for approvals count, status contexts, external checks and custom secret patterns are toggled by `web_src/js/features/ruleset-editor.ts`.
5. **Bypass list**: add users, teams (org), Repository admin role, deploy keys (repo), and Gitea Actions.
6. **Bypass reviewers**: teams (org-owned repositories only). Personal repositories show the text "Repository admins review bypass requests".

Validation errors re-render the form with the field error, following the existing `ctx.RenderWithErrDeprecated` pattern in the settings handlers.

## Pull request merge box

- Unmet ruleset rules are listed in the merge box under the existing protection checks, for example "Ruleset production-branches requires 1 approval".
- Required `ruleset/<name>` statuses appear in the checks list like other statuses.

## Notifications and mail

- In-app notification: "Bypass requested for ruleset X on branch Y in owner/repo". Decisions are reported as "approved" or "denied".
- Mail templates: `templates/mail/repo/ruleset_bypass_request.tmpl` and `templates/mail/repo/ruleset_bypass_decision.tmpl`, each with a `.devtest.yml`. Content: repository, branch, blocking rule, masked findings and reason (FR-025). A decision mail states the 24-hour window (FR-028).
