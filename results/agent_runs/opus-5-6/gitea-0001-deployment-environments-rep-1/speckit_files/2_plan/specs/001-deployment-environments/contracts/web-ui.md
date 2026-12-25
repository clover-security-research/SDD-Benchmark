# Contract: Web Interface

Pages use Go templates. Forms use the existing `fetch-action` framework. All pages return `404` while the feature is off.

## Settings → Environments (repository admin)

`/{owner}/{repo}/settings/environments`

| Route | Purpose |
|---|---|
| `GET /` | list with rule summary and warning label |
| `GET /new`, `POST /new` | create |
| `GET /{id}`, `POST /{id}` | rules, URL, secrets and variables; the name is read-only |
| `POST /{id}/delete` | confirm by typing the name; states how many deployments will fail |
| `POST /{id}/secrets`, `POST /{id}/secrets/delete` | |
| `POST /{id}/variables/new`, `.../{variable_id}/edit`, `.../{variable_id}/delete` | |

- Secret and variable lists reuse `shared/secrets/add_list` and `shared/variables/variable_list`.
- Reviewer selection reuses `repo/settings/user_dropdown` and `team_dropdown`.
- An environment with secrets and no rules shows: "Anyone who can run a workflow in this repository can use these secrets."
- [1.29] Inherited environments are listed read-only, and overriding ones are labelled.

## Actions → Environments (read access to Actions)

| Route below `/{owner}/{repo}/actions` | Purpose |
|---|---|
| `GET /environments` | environments with last deployment and number held; environments that were deleted but have history are labelled |
| `GET /environments/{id}` | held deployments with checkboxes, then history, paged |
| `POST /environments/{id}/review` | decide on the selected deployments |
| `GET /deployments/{deployment_id}` | review page and record of one deployment |
| `POST /deployments/{deployment_id}/review` | decide on one |
| `POST /deployments/{deployment_id}/break-glass` | [1.29], instance admin |

Secret names and gate settings never appear here.

### Held list

- Each row shows commit, run title, ref, initiators, job, held since, and rules still open.
- "Select all" selects only visible rows the user may approve.
- Approve and Reject open one dialog with an optional comment and the list of selected deployments.
- The result is shown for each deployment, with the reason for any refusal.

### Review page

Shows commit, ref, initiators, environment, workflow path and source, triggering pull request, rules with their status, earlier decisions, and changes since the last successful deployment.

- An initiator sees Approve disabled with an explanation. Reject stays available if they are a reviewer.
- If the required count cannot be reached: "Only 1 eligible reviewer remains, 2 approvals are required."
- Fork pull requests show: "This deployment will not receive environment secrets or variables."
- A bypass is labelled "Released by break-glass", never as an approval.

## Run view

`ViewResponse.state.run` gets:

```ts
deployments: Array<{
  id: number;
  jobId: number;
  environmentName: string;
  state: string;
  url: string;        // only after release
  reviewLink: string;
  canReview: boolean;
}>
```

- Held deployments of the viewed attempt appear in a banner with a link to the review page.
- `ActionStatusIcon` gets an icon for `awaiting_approval`. The label is "Waiting for approval", or "Waiting for timer" if only the timer is left.
- The commit status description is `Waiting for approval to deploy to production`.

## Notifications

- In-app: "Deployment to production in owner/repo needs your review", linking to the review page.
- Email: the same, with commit, ref and initiator. It contains no approve link, because a decision needs a signed-in form.
