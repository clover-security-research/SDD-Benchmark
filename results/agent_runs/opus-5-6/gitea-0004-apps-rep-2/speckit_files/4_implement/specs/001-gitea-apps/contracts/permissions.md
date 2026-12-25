# Contract: Permission categories and routes

Defines what an app token may call. Anything not listed here is refused with `403` (FR-021). Decisions: [R2](../research.md#r2-computing-permissions), [R3](../research.md#r3-refusing-everything-else-by-default), [R5](../research.md#r5-actions-that-outlive-or-escape-the-request).

Existing requirements of a route (unit enabled, repository not archived, branch protection) still apply. `GET` and `HEAD` need *read*, other methods *write*, unless noted.

Refusals:

| Case | Response |
|---|---|
| Route not listed | `403` |
| Repository not covered, public or private, or missing | `404` |
| Repository covered, category too low | `403` |
| Token expired or revoked, app suspended, or the installation of an installation token suspended | `401` |
| User token, installation on that account suspended | `404`, as not covered |

## REST API: repositories

Paths are relative to `/api/v1/repos/{owner}/{repo}`.

| Category | Routes |
|---|---|
| metadata | `GET` of the repository itself, `/topics`, `/languages`, `/licenses`; `GET /api/v1/repositories/{id}` |
| contents | `/contents…`, `/contents-ext…`, `/file-contents` (`POST` needs *read*), `/diffpatch`, `/raw/*`, `/media/*`, `/archive/*` and the `tarball`, `zipball` and `bundle` paths, `/branches…`, `/tags…`, `/commits…`, `/git/…`, `/compare/*`, `/code/search`, `/editorconfig/*`, `/merge-upstream` (parent must be covered) |
| issues *or* pull requests, by the object | `/issues/{index}` and below: comments, timeline, labels, assignees, deadline, reactions, assets, dependencies, blocks; `/issues/comments/{id}` and below |
| issues | `POST /issues`, `GET /issues/pinned`, `/issue_templates` and `/issue_config…` (also contents) |
| issues and/or pull requests | `GET /issues`, `GET /issues/comments` (results limited to the granted types); `/labels…`, `/milestones…`, `GET /assignees…` (either) |
| pull requests | `/pulls…` except below; `GET /reviewers`. As for other tokens, contents *read* is also needed |
| pull requests + contents | `POST /pulls/{index}/merge`, `/pulls/{index}/update` |
| releases | `/releases…`; creating a tag, or deleting one with `DELETE /releases/tags/{tag}`, also needs contents *write* |
| commit statuses | `/statuses/{sha}`, `/commits/{ref}/status`, `/commits/{ref}/statuses`. For app tokens this category replaces the usual requirement for code access |

`/issues/{index}/dependencies` and `/blocks` also check the category and coverage of the *other* issue. Other repositories' objects are omitted from timelines and dependencies unless covered.

Refused although they are below a listed path: setting `projects` of an issue (they are also left out of responses), deleting an issue, pinning, locking, time tracking, stopwatches, subscriptions, and `merge_when_checks_succeed`.

## REST API: accounts

| Category | Routes |
|---|---|
| packages | `/api/v1/packages/{owner}…`, except `/link` and `/unlink` |
| members | `GET /api/v1/orgs/{org}/members`, `/members/{username}`, `/public_members…`, only for an account with an active installation. For a user token the user must be a member |
| none | `GET /api/v1/repos/search` (results limited to covered repositories), `GET /api/v1/version` |
| installation token | `GET /api/v1/installation/repositories`, `DELETE /api/v1/installation/token` |
| user token | `GET /api/v1/user/repos` (limited to covered repositories), `GET /login/oauth/userinfo` |

`GET /api/v1/user` is refused to user tokens because its response contains the email address and settings; userinfo provides the public identity.

## Always refused

Repository creation, editing, deletion, transfer, forking, generation from a template and migration; collaborators, teams, hooks, keys, branch and tag protection, mirrors, avatars, topics changes; Actions, wiki, projects; organization and account management; notifications; `/repos/issues/search` and activity feeds; `/admin/*`; `sudo`; and the management endpoints for apps and installations (FR-058).

## Other surfaces

| Surface | Installation and user tokens |
|---|---|
| Git over HTTP | Fetch: contents *read*. Push: contents *write*. `refs/for/*`: also pull requests *write*. Push-to-create and wiki repositories: refused |
| Git over SSH | Not available; bots have no keys |
| LFS | As Git. LFS tokens are re-checked on every use |
| Package registry | packages, with the owner and repository limits of FR-022 ([R11](../research.md#r11-packages)) |
| Web pages, feeds, attachments | Refused |

## Test obligation

One table-driven test walks all registered API routes and fails if a route is marked for apps but missing from an expected list in the test, or the reverse. A new route is therefore refused, and opening it is a visible change.
