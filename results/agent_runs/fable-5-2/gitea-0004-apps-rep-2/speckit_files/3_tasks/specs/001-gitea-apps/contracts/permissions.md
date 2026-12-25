# Contract: App permissions

What each permission category gives a credential, on which surface. Used by the install screen texts, the permission computation, the derived token scope, the API route table and the event filter.

## Categories

| Category | Levels | Bound to | Repository unit | Derived token scope | Plain-language label (install screen) |
|---|---|---|---|---|---|
| `metadata` | read (always) | repositories | none; the repository itself is visible | — | See that the repository exists and its basic details |
| `contents` | read, write | repositories | `TypeCode` | `read:repository` / `write:repository` | Read / read and change code, branches and tags |
| `issues` | read, write | repositories | `TypeIssues` | `read:issue` / `write:issue` | Read / read and write issues and their comments |
| `pull_requests` | read, write | repositories | `TypePullRequests` | `read:repository` / `write:repository` | Read / read and write pull requests, reviews and their comments |
| `statuses` | read, write | repositories | none; checked on the commit status routes | `read:commitstatus` / `write:commitstatus` | Read / read and post commit statuses |
| `releases` | read, write | repositories | `TypeReleases` | `read:repository` / `write:repository` | Read / read and publish releases |
| `packages` | read, write | **whole account** | `TypePackages` for linked packages | `read:package` / `write:package` | Read / read and publish packages of this account |
| `members` | read | **whole account** | — | `read:organization` | See the members of this organization |

- A level is `read` or `write`; write includes read. A category that is absent is `none`.
- The install screen shows the last two categories under "Applies to the whole account, not only to the selected repositories" (FR-011).
- Wiki, projects, Actions, repository settings, webhooks, keys, collaborators, user settings, notifications and site administration belong to no category and are refused for every app credential (FR-021).

## Effective permission

```text
effective(installation)      = per category  min(app declared, installation approved)
installation token           = effective at issue, optionally narrowed by the request; fixed afterwards
user token, covered repo     = per category  min(effective(installation) now, the user's own permission now)
any app credential elsewhere = what an anonymous visitor may read; never write
```

A credential's repository permission never reaches admin or owner level.

## Coverage

A repository is reachable by a credential when all hold:

1. the feature is enabled and the app is not suspended;
2. the installation exists and is not suspended;
3. the repository is owned by the installation's account and is in its current selection;
4. for an installation token: the repository is in the token's fixed set and the token is not expired;
5. for a user token: the grant exists and the user is active and may sign in.

## Account-wide categories

| | Installation token | User token |
|---|---|---|
| `packages` on the package registry (`/api/packages/{owner}/…`) | the level, if the token covers the whole account (*All repositories*, not narrowed); otherwise anonymous access | the lower of the level and the user's own package access on the account, if the installation is *All repositories*; otherwise anonymous access |
| `packages` on `/api/v1/packages/{owner}/…` | as above, plus packages linked to a repository of the token | as above, plus packages linked to a covered repository the user can access |
| `members` on the organization member endpoints | what a member of the organization sees | the same, only if the user is a member |

## Surfaces

| Surface | What is checked |
|---|---|
| REST API | route table below, then the handler's existing unit checks against the computed permission |
| Git over HTTP | `contents` read for fetch, write for push; then the pre-receive checks with the same credential |
| LFS | as Git over HTTP |
| Package registry | `packages` as above |
| OIDC userinfo | user tokens only, profile claims |
| Any other web route | refused |

## API route table (default deny)

Patterns are relative to `/api/v1`. The table in code lists the exact chi patterns and methods; this is the set it must contain. Level is read for `GET`/`HEAD` and write for other methods unless noted.

| Routes | Category | Credential |
|---|---|---|
| `/app`, `/app/installations…` | — | assertion only |
| `/app-manifests/{code}/conversions` | — | none (the code) |
| `/installation/repositories`, `/installation/token` | — | installation token only |
| `/user`, `/user/installations…` | — | user token only |
| `/repos/{username}/{reponame}` (GET), `/languages`, `/topics` (GET) | `metadata` | installation, user |
| `/repos/{username}/{reponame}/` `contents…`, `file-contents`, `raw/*`, `media/*`, `archive/*`, `branches…` (not branch protections), `tags…`, `commits…`, `git/…`, `compare/*`, `diffpatch` | `contents` | installation, user |
| `/repos/{username}/{reponame}/` `issues…`, `labels…`, `milestones…`, `assignees…` | `issues` (on a pull request: `pull_requests`, decided by the handler's unit check) | installation, user |
| `/repos/{username}/{reponame}/` `pulls…`, `reviewers` | `pull_requests`; merging also needs `contents` write | installation, user |
| `/repos/{username}/{reponame}/` `statuses/{sha}`, `commits/*/status`, `commits/*/statuses` | `statuses` | installation, user |
| `/repos/{username}/{reponame}/` `releases…` | `releases` | installation, user |
| `/packages/{username}…` | `packages` | installation, user |
| `/orgs/{org}/members…`, `/orgs/{org}/public_members…` (GET) | `members` | installation, user |

Not in the table, therefore refused: creating, deleting, transferring, forking or migrating repositories; repository settings, hooks, keys, collaborators, teams, branch and tag protections, secrets, Actions; `/user/*` other than above; `/users/*`; `/orgs/*` other than members; `/admin/*`; `/notifications`; search endpoints; `sudo`.

## Events

An event is delivered only when the installation's effective permission gives at least read in the event's category.

| App event | Category | Gitea event types collapsed into it |
|---|---|---|
| `push`, `create`, `delete` | `contents` | `push`, `create`, `delete` |
| `pull_request` | `pull_requests` | `pull_request`, `pull_request_assign`, `pull_request_label`, `pull_request_milestone`, `pull_request_sync`, `pull_request_review_request` |
| `pull_request_review` | `pull_requests` | `pull_request_review_approved`, `pull_request_review_rejected`, `pull_request_review_comment` |
| `issues` | `issues` | `issues`, `issue_assign`, `issue_label`, `issue_milestone` |
| `issue_comment` | `issues` for issues, `pull_requests` for pull requests | `issue_comment`, `pull_request_comment` |
| `release` | `releases` | `release` |
| `status` | `statuses` | `status` |
| `repository` | `metadata` | `repository` |
| `member` | `members` | new: collaborator added, removed, permission changed |
| `installation`, `installation_repositories` | none | lifecycle, always sent while the webhook is on |

## Branch protection

An allowlist entry for an app's bot, or for a user acting through an app, counts only if the credential also has `contents` write on the repository (FR-051).
