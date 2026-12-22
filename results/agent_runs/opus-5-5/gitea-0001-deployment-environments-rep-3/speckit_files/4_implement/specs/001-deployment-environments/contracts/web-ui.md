# Contract: Web UI Routes and Screens

Every route is registered only while `setting.Actions.EnableEnvironments` is true. Otherwise it returns 404 through a `actions.MustEnableEnvironments` middleware. Templates are Go HTML. The run page stays a Vue component.

## Repository settings: `/{owner}/{repo}/settings/actions/environments` (reqRepoAdmin)

| Method | Path | Handler | Purpose |
|--------|------|---------|---------|
| GET | `` | `shared_actions.Environments` | List repository environments, plus inherited organisation ones read-only with an "Organization" label. Shows a warning on environments that have secrets but no protection rules, and a note when audit recording is disabled |
| POST | `/new` | `EnvironmentCreatePost` | Name and optional URL |
| GET | `/{id}` | `EnvironmentEdit` | One page: URL; reviewers (user and team search dropdowns, required count, "Prevent self-review" checkbox, checked by default); wait timer; branch/tag policies; external gate (URL, secret, timeout); secrets; variables; pending deployments with checkboxes for batch approve/reject |
| POST | `/{id}` | `EnvironmentEditPost` | Save rules (validation errors shown inline) |
| POST | `/{id}/delete` | `EnvironmentDeletePost` | Confirmation modal |
| POST | `/{id}/secrets`, `/{id}/secrets/delete` | | Secret add/replace and delete. Values are never rendered |
| POST | `/{id}/variables/new`, `/{id}/variables/{vid}/edit`, `/{id}/variables/{vid}/delete` | | Same flows as repository variables |

The "Environments" entry is added to the Actions section of `templates/repo/settings/navbar.tmpl`.

## Organisation settings: `/org/{org}/settings/actions/environments` (org owner)

These are the same screens as the repository settings, implemented with shared handlers in `routers/web/shared/actions/environments.go`. The list does not include a pending-deployment batch view. Batch review happens on the repository environment page.

## Batch review from the environment page (reviewers)

`POST /{owner}/{repo}/actions/environments/{id}/review`, reqRepoActionsReader. The form takes `deployment_ids[]`, `state` and `comment`. Eligibility is checked per deployment inside the service, so a repository reader who is a listed reviewer can use it. The response flash lists the deployments that were recorded and the ones that were skipped, with the reason for each.

A read-only page, `GET /{owner}/{repo}/actions/environments/{id}`, shows pending deployments and history for actions readers. It is the reviewer's entry point, because settings pages require admin.

## Run page: `/{owner}/{repo}/actions/runs/{run}` (`RepoActionView.vue`)

- `ViewResponse` gains `deployments: [{id, jobId, environment, environmentUrl, state, reason, waitUntil, approvalsRequired, approvalsGiven, decisions[], canReview, cannotReviewReason, canBypass, lastSuccessSha, compareLink, workflowLink, previousApprovalsSameCommit[]}]` for the current attempt.
- A held job's status label reads "Waiting for review: production" instead of "Blocked".
- A review panel appears above the job list while any deployment is `waiting`. It shows the commit, ref, triggering user, a "View workflow file" link, and "Changes since last deployment" (or "No previous successful deployment"). Earlier approvals for the same commit are listed for re-runs. It has Approve and Reject buttons with an optional comment. Eligible reviewers can approve in 2 clicks from the page (SC-006).
- Reviewers who are not eligible see why: "You triggered this run", "You are not a reviewer", or "Another reviewer is needed".
- Break-glass is visible only to instance admins. A red "Bypass protection rules" button opens a modal with a required reason. A bypassed deployment shows a red "Protection rules bypassed by <admin>" label on the run page from then on (FR-032).
- New POST routes under `/runs/{run}`:
  - `POST /deployments/review`: reqRepoActionsReader. Body: `deployment_ids[]`, `state`, `comment`. Eligibility is enforced in the service.
  - `POST /deployments/{deployment_id}/bypass`: reqSignIn. The handler checks `ctx.Doer.IsAdmin` (otherwise 404) and requires a non-empty `reason`.

## Email

Template `templates/mail/repo/actions/deployment_review.tmpl` (with a `.devtest.yml` fixture). Subject: `[org/repo] Deployment to production is waiting for your review`. The body shows the commit, ref, triggering user and a link to the run page.

## Locale

Keys are added only to `options/locale/locale_en-US.json`, under `actions.environments.*` and `mail.actions.deployment_review.*`.
