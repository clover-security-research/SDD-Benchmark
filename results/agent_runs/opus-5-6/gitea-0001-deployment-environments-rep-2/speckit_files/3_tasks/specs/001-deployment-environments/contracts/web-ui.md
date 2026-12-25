# Contract: Web interface

All text goes into `options/locale/locale_en-US.json`. All forms use the existing `form-fetch-action` handling. All pages return 404 while the feature is disabled.

## Routes (under `/{owner}/{repo}`)

| Route | Access | Purpose |
|---|---|---|
| `GET /settings/environments` | Repository admin | List and create |
| `GET`, `POST /settings/environments/{id}` | Repository admin | Rules, URL, secrets, variables |
| `POST /settings/environments/{id}/delete` | Repository admin | Delete, after confirmation |
| `POST /settings/environments/{id}/secrets`, `…/variables` and their `/delete` | Repository admin | Manage values |
| `GET /actions/environments` | Actions read | Environments with number of held deployments |
| `GET /actions/environments/{id}` | Actions read | Held deployments, then history |
| `GET /actions/runs/{run}/deployments` | Actions read | Held deployments of one run |
| `GET /actions/deployments/{id}` | Actions read | Review page |
| `POST /actions/deployments/review` | Signed in, Actions read | Decide one or more |

`POST /actions/deployments/review` takes `deployment_ids`, `state` and `comment`, and calls the same service function as the API. Results are shown per deployment. There is no "select all pages": only listed and ticked items are submitted (FR-025).

## Settings page

- Reuses the secret and variable templates in `templates/shared` with environment links.
- Warns when secrets exist but there is neither a reviewer rule nor a branch policy (FR-005).
- Refuses to save an unsatisfiable reviewer rule, and names the number of eligible people.
- States that the triggerer and commit author can never approve.
- Offers only reviewers with write access to Actions, and teams of the owning organisation.

## Review page

| Section | Content |
|---|---|
| Header | Environment, state, URL, link to run and job |
| What | Commit, branch or tag, event, who triggered the run and the current attempt |
| Warnings | From a pull request; branch or tag was moved or deleted; older than what is deployed now; rule cannot currently be satisfied |
| Rules | Each rule, its state, and when the timer ends |
| Changes | Commits since the last successful deployment, changed workflow files highlighted, link to the full comparison. Or a statement that there is nothing to compare with |
| Workflow | Job definition that will run |
| Decisions | Who, when, comment. Approvals that no longer count are marked |
| Form | Approve, Reject, comment. If approving is not allowed, the reason is shown instead |

[1.29] The page labels break-glass releases "Bypassed", never "Approved", and shows the break-glass form only to instance administrators acting personally.

## Run view (Vue)

- `ViewResponse.state.run` gains `heldDeployments: number` and `deploymentsLink: string`.
- `ViewJob` gains `deployment?: {environmentName, state, link}`.
- `RepoActionView.vue` shows a banner "N deployments are awaiting approval" with a "Review deployments" button. It is separate from the fork-approval banner, and the two must have different wording.
- `awaiting_approval` gets its own icon and label in the run list, job list, workflow graph and filter.

## Administration

- Audit page: metadata row for these events, and a "Verify integrity" button.
- Self-check page and startup log: a warning if environments exist while the feature is off.
- Repository navigation: "Environments" in the settings menu, and a link on the Actions page.
