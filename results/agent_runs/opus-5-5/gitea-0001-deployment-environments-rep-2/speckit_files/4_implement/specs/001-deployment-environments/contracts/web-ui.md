# Contract: Web routes and UI

## General rules

- All routes live in `routers/web/web.go`.
- They are registered only when `setting.Actions.Environments` is true, behind `actions.MustEnableActions`.
- Templates follow `docs/guidelines-frontend.md`. User-facing strings go only in `options/locale/locale_en-US.json`.

## Repository settings: Settings → Actions → Environments

All of these sit under the existing settings group, so `reqSignIn`, `RepoAssignment` and `reqRepoAdmin` apply.

| Method & path | Purpose |
|---|---|
| `GET /{owner}/{repo}/settings/actions/environments` | List environments with rule summary, warnings, held count and median wait |
| `GET /{owner}/{repo}/settings/actions/environments/new` and `POST` | Create (name, URL) |
| `GET /{owner}/{repo}/settings/actions/environments/{name}` | Edit page with sections for URL, reviewers + N, wait timer, branch/tag policies, external gate (1.29), secrets, variables, and Danger zone (delete) |
| `POST .../{name}` | Save rules |
| `POST .../{name}/delete` | Delete, with a confirm modal noting that held deployments will be rejected |
| `POST .../{name}/secrets`, `POST .../{name}/secrets/delete` | Reuse `routers/web/shared/secrets` with an environment scope |
| `POST .../{name}/variables/new`, `.../{id}/edit`, `.../{id}/delete` | Reuse `routers/web/shared/actions/variables.go` with an environment scope |

- **Navbar**: add the entry "Environments" to `templates/repo/settings/navbar.tmpl` under the Actions group, gated by `.EnableActions` and `.EnvironmentsEnabled`.
- **Warnings** on the list and edit pages (FR-037, D1, Edge Cases):
  - audit recording is disabled, or retention is under 90 days;
  - the environment has secrets but no branch policy;
  - there are fewer eligible reviewers than N.
- **Reviewer picker**: reuse the user/team search dropdown already used for protected-branch whitelists.

## Organisation settings (1.29)

The same pages live at `/org/{org}/settings/actions/environments`, under `reqOrgOwnership`. They add a "Repository access" section: all repositories, or selected ones.

## Run view (`RepoActionView.vue`, `routers/web/repo/actions/view.go`)

`ViewResponse.State.Run` gets `deployments: ViewDeployment[]`:

```ts
type ViewDeployment = {
  id: number; environment: string; status: string; statusReason: string;
  jobIds: number[]; waitUntil: number; approvalsRequired: number; approvalsCounted: number;
  canApprove: boolean; blockedReason: string; canBypass: boolean;
  previousDeploymentLink: string;   // re-run link, FR-023
  decisions: {kind: string; user: string; comment: string; counted: boolean; time: number}[];
};
```

- A held deployment renders a banner above the job list: "Deployment to **production** is waiting for review". It has **Review** and, when `canBypass` (1.29), **Break glass** buttons.
- In the job list, each job that is blocked by a deployment shows "Waiting for approval" instead of "Blocked".

### Review panel

The panel is opened from the banner. Its data comes from `GET /{owner}/{repo}/actions/runs/{run}/deployments/{id}` (JSON). It shows:

- the commit, the triggering user, and every job targeting the environment;
- the workflow definition as it will run (the job payloads, read-only YAML);
- what changed since the last successful deployment to this environment: the workflow-file diff inline, plus a link to the full compare. When there is no earlier deployment it says "First deployment to this environment".
- an optional comment field, and **Approve** / **Reject** buttons. Reject requires a comment.

If the current user cannot decide, the buttons are disabled with the `blockedReason` text: "You triggered this run and cannot approve it" or "You are not a reviewer for this environment".

| Method & path | Who | Purpose |
|---|---|---|
| `POST /{owner}/{repo}/actions/runs/{run}/deployments/{id}/approve` | eligible reviewer (checked in the service) | Body `comment` |
| `POST /{owner}/{repo}/actions/runs/{run}/deployments/{id}/reject` | eligible reviewer | Body `comment` (required) |
| `POST /{owner}/{repo}/actions/runs/{run}/deployments/{id}/bypass` | `ctx.Doer.IsAdmin` (1.29) | Body `justification` (required) |

All of these use `fetch-action.ts`.

## Environment page: pending deployments and batch approval

| Method & path | Purpose |
|---|---|
| `GET /{owner}/{repo}/actions/environments/{name}` | Readers. Shows held deployments with checkboxes, and deployment history (FR-036) with environment, commit, workflow, trigger user, approvers or bypasser with justification, gate results and result |
| `POST /{owner}/{repo}/actions/environments/{name}/decide` | Batch approve or reject (FR-021). The response flashes per-deployment results |

## Notifications

- **In-app**: a new notification type, "Deployment review requested", that links to the run page.
- **Email**: the template `templates/mail/actions/deployment_review.tmpl` shows the repository, environment, commit, trigger user and a run link.
- **Break-glass** (1.29): the notification "Deployment to X was force-released by <admin>: <justification>" goes to repository admins and the environment's reviewers.
