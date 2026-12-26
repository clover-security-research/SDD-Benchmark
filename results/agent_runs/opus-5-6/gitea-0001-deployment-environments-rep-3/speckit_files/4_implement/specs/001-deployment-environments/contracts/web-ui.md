# Contract: web interface

New pages are Go templates using `form-fetch-action`. The run page extends the existing Vue components.

## Settings → Environments (repository admin)

| Route under `/{owner}/{repo}/settings/environments` | Purpose |
|---|---|
| `GET /` | List with a summary of each environment's rules |
| `POST /new` | Create |
| `GET`, `POST /{id}` | Edit URL, reviewers, minimum, timer and patterns |
| `POST /{id}/delete` | Delete, after confirmation that states how many deployments will fail |
| `POST /{id}/secrets`, `/{id}/secrets/delete` | Secrets, using the existing dialogs |
| `POST /{id}/variables/new`, `/{id}/variables/{variable_id}/edit`, `/delete` | Variables |

Warnings shown on the edit page:
- it holds secrets and has no rules (FR-006);
- a pattern may match unprotected branches or tags (FR-032);
- fewer eligible reviewers than required.

## Run page

`ViewResponse.State.Run` gets `deployments`: one item per deployment in the viewed attempt. It is empty when a single job is viewed.

```ts
type ActionsDeployment = {
  id: number,
  jobId: number,
  jobName: string,
  environment: string,
  environmentLink: string,
  environmentLevel: string,
  commitSHA: string,
  refName: string,
  workflowId: string,
  workflowSource: string, // only if it is from another repository
  url: string,
  state: string,
  stateReason: string,
  requesters: Array<{displayName: string, link: string}>, // empty: no human requester
  rules: Array<{type: string, satisfied: boolean, detail: string}>,
  approvals: Array<{displayName: string, link: string, decision: string, comment: string, counts: boolean}>,
  reusedFrom: string,
  canReview: boolean,
  cannotReviewReason: string,
  enoughReviewers: boolean,
  replacesNewer: boolean,
  compareLink: string, // empty without a baseline or code access
  hasBaseline: boolean,
  changedWorkflows: Array<string>,
  waitUntil: number,
  expiresAt: number,
  canBreakGlass: boolean,
  canResendGate: boolean,
  breakGlass?: {adminName: string, reason: string, bypassedRules: Array<string>},
};
```

- The summary shows a panel for each environment with a held deployment: its jobs, rule states and changes.
- Reviewers get checkboxes for the jobs, a comment field, and Approve and Reject buttons.
- Deciding: `POST /{owner}/{repo}/actions/runs/{run}/deployments/review` with `deployment_ids`, `state`, `comment`. Returns the API's `DecisionResult` list.
- Comments and reasons are rendered as plain text.

## Environment page

`GET /{owner}/{repo}/actions/environments/{id}` is for anyone who can read Actions. It lists held deployments with checkboxes, then recent ones. `GET /{owner}/{repo}/actions/environments` lists all environments.

`POST /{owner}/{repo}/actions/environments/{id}/review` takes the same body and returns `{redirect, results}`. The results are shown as flash messages after the redirect. IDs from another environment or repository return `not_found`. Only submitted IDs are decided, so later arrivals are not affected.

## Phase B

- `POST /{owner}/{repo}/actions/runs/{run}/deployments/{id}/break-glass`: instance administrators only, with `reason` and `confirm` (the environment name).
- `POST .../{id}/gate/resend`: repository admins.
- Organisation settings get the same Environments pages, plus repository selection.
- Repository settings show inherited environments as read only.
