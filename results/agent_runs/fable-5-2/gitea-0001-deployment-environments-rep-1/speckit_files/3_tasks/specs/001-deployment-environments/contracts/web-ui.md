# Contract: Web Interface

All pages answer 404 while `[actions] ENVIRONMENTS` is off. Permission rules are the ones of the matching API route in [rest-api.md](rest-api.md).

## Routes

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `/{owner}/{repo}/settings/actions/environments` | repo admin | list; organisation environments that apply are listed read-only with a level label; a shadowed organisation environment is marked as not used |
| GET, POST | `/{owner}/{repo}/settings/actions/environments/new` | repo admin | create |
| GET, POST | `/{owner}/{repo}/settings/actions/environments/{id}` | repo admin | name, URL, reviewers and count, wait timer, branch and tag patterns, external gate |
| POST | `/{owner}/{repo}/settings/actions/environments/{id}/delete` | repo admin | delete |
| POST | `.../environments/{id}/secrets`, `.../secrets/delete` | repo admin | add, replace, remove a secret |
| POST | `.../environments/{id}/variables/new`, `.../variables/{variable_id}/edit`, `.../variables/{variable_id}/delete` | repo admin | manage variables |
| same set | `/org/{org}/settings/actions/environments/...` | organisation owner | organisation environments |
| GET | `/{owner}/{repo}/actions/environments` | Actions reader | environments with their latest deployment |
| GET | `/{owner}/{repo}/actions/environments/{name}` | Actions reader | pending deployments with checkboxes, deployment history |
| POST | `/{owner}/{repo}/actions/environments/{name}/review` | reviewer | approve or reject the selected deployments (FR-022) |
| POST | `/{owner}/{repo}/actions/runs/{run}/deployments/{deployment_id}/review` | reviewer | approve or reject from the run page |
| POST | `/{owner}/{repo}/actions/runs/{run}/deployments/{deployment_id}/break-glass` | site admin | forced release with reason |

## Settings page

- Secrets are listed by name only; there is no way to read a value back (FR-002).
- A warning is shown when the environment has secrets and no protection rule (FR-013).
- A warning is shown when the approval count exceeds the number of people who could approve.
- An environment used from the organisation shows its rules and reviewers but no edit controls and no secret or variable names (FR-012, user story 8).
- A gate URL the outbound restrictions refuse is rejected with a form error (FR-030).

## Run page

The existing run view (`ActionRunView`) gains a deployment panel per held or decided deployment of the current attempt (FR-021, FR-025):

- environment (with level), commit, workflow, triggering user;
- a link "changes since last deployment" to the compare view, or "first deployment to this environment";
- one line per rule: satisfied or outstanding, approvals so far out of N with approver names, remaining wait time, gate delivery state;
- Approve and Reject with an optional comment when the viewer is eligible; otherwise the reason they are not (for example "you triggered this run");
- "No eligible reviewer can approve this deployment" when the approval count cannot be reached;
- for site administrators, a break-glass control that requires a reason;
- the final state and who decided once the deployment has ended.

Job state data is delivered through the run view's existing JSON endpoint, extended with a `deployments` array.

## Bulk approval result

After approving several deployments, a flash message lists how many were approved and, per skipped deployment, why.

## Mail

| Mail | Recipients |
|------|------------|
| Deployment awaiting approval | configured reviewers who could approve it (FR-020) |
| Break-glass release | the environment's reviewers and the repository's admins (FR-038) |

Both link to the run page and respect the recipient's Actions e-mail preference.

## Text

All strings are added to `options/locale/locale_en-US.json` under `actions.environments.*` and `actions.deployments.*`.
