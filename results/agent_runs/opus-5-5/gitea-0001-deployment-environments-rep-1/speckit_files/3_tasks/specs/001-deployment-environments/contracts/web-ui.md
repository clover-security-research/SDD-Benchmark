# Contract: Web UI

All pages are hidden (no links, 404 routes) unless `ENABLE_ENVIRONMENTS` is on and Actions is enabled for the repository.

## Settings → Actions → Environments (repository admins; organisation owners for org)

- **Routes**: `/{owner}/{repo}/settings/actions/environments[/{name}]`, mounted next to secrets and variables (`routers/web/web.go` `addSettings*Routes`). The organisation equivalent is `/org/{org}/settings/actions/environments[/{name}]`. A navbar entry goes inside the existing Actions `<details>` block of `templates/repo/settings/navbar.tmpl` and `templates/org/settings/navbar.tmpl`.
- **List**: name, URL, a rules summary (e.g. "1 reviewer · 15 min · main, release/*"), and a "Defined by organisation" badge for inherited environments shown on repository pages (read-only).
- **Create / edit page**, in sections:
  1. General: name, URL.
  2. Required reviewers: user/team picker (reuses the dropdown search used by collaborators and teams), required count N.
  3. Wait timer (minutes).
  4. Deployment refs: toggle, then branch patterns and tag patterns. A help note says the policy is only as strong as branch protection on the matching branches.
  5. External gate: URL plus a write-only secret. A save that the egress policy refuses shows the policy error inline.
  6. Secrets: reuses the `templates/shared/secrets/add_list.tmpl` pattern; values are never shown, only names and update times.
  7. Variables: reuses the `templates/shared/variables/variable_list.tmpl` pattern.
  8. Danger zone: delete, with a confirmation naming the number of held deployments that will fail.
- **Templates**: these are Go templates, with no new Vue for settings: `templates/shared/actions/environment_list.tmpl` and `environment_edit.tmpl`, included from `repo/settings/actions.tmpl` and `org/settings/actions.tmpl` via `PageType`.

## Actions → Environments (anyone with Actions read)

- `/{owner}/{repo}/actions/environments`: a list of environments with the latest deployment state.
- `/{owner}/{repo}/actions/environments/{name}`:
  - **Pending deployments**: one row per held job, showing run, job, commit, trigger user, approvals x/N, timer remaining and gate state. Checkboxes are shown for the deployments the viewer may approve, together with Approve / Reject buttons and an optional comment. The batch confirmation lists each deployment's own commit (US2-7). The result flash reports reviewed and skipped deployments with reasons. Forms use `fetch-action.ts`.
  - **History**: paginated deployments with commit, trigger user, approvers or break-glass actor, gate result, result and times (FR-035).

## Run page (`RepoActionView.vue`)

- `ViewResponse` gains `deployments: ViewDeployment[]` for the current attempt (`routers/web/repo/actions/view.go`). Each `ViewDeployment` has:
  - id, jobId, environment {name, url}, status;
  - requiredApprovals, approvals[{user, time}], waitUntil, gateState;
  - commit, triggerUser, isRerun, rerunRequestedBy, originalApprovers[];
  - previousDeployment {sha, compareLink, isRollback} | null;
  - canReview, reviewBlockedReason (e.g. "you triggered this deployment"), canBreakGlass, canCancel, noEligibleReviewerLeft.
- A "Deployments awaiting review" panel above the job list (`web_src/js/components/ActionRunDeployments.vue`, a new component) shows these fields per environment. It offers Approve / Reject (approving all held jobs of that environment in this run, recorded per job), and Break-glass for site admins, which opens a modal with a required justification.
- **Endpoints**: `POST {run.link}/deployments/review` with `{deployment_ids, state, comment}`, and `POST {run.link}/deployments/{id}/break-glass` with `{justification}`. The existing run approval (`/approve`) is unchanged.
- **Job detail**: a Blocked job with an awaiting deployment shows "Waiting for deployment approval to `production`" instead of the generic blocked text. Policy, undefined-environment and fork failures show their reason through the existing job error summary (`upsertJobErrorSummary`).

## Mail

- `templates/mail/repo/actions/deployment_review.tmpl`: "Deployment to production awaiting your review", with the repository, workflow, commit, trigger user and a link to the run. The break-glass variant names the admin and the justification. A `.devtest.yml` preview is included.

## Locale

New keys only in `options/locale/locale_en-US.json`, under `actions.environments.*`, `repo.settings.environments.*` and `mail.actions.deployment_*`.
