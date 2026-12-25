# Contract: Credentials and permissions

This is the authorization contract every surface must satisfy (FR-010 – FR-035, SC-003 – SC-006). Tests are written against this document.

## Credentials

| Credential | Looks like | Accepted on | Acts as | Lifetime |
|---|---|---|---|---|
| App credential | RS256 JWT signed by one of the app's own keys | `/api/v1/app`, `/api/v1/app/*` only | the app | ≤ 10 min |
| Installation token | `gtai_…` | REST API, Git over HTTP, LFS, package registry | `<slug>[bot]` | `[apps] INSTALLATION_TOKEN_LIFETIME`, ≤ 1 h |
| User-to-server token | OAuth2 access token issued to the app's client | REST API, Git over HTTP, LFS, package registry, OAuth2 userinfo | the user, limited | `[apps] USER_TOKEN_LIFETIME` (8 h); refresh 30 days |

None of them creates a web session. None is accepted over SSH.

## Checks on every request (present state, never state at issue)

A request is refused (`401`) when any of these is false at the time of the request:

1. `[apps] ENABLED` is on.
2. The app exists and is not suspended instance-wide.
3. App credential: the signing key still exists and belongs to the app named in `iss`.
4. Installation token: the token row exists and is not expired; its installation exists and is not suspended.
5. User-to-server token: the grant exists; the user may sign in.

## Coverage

Repository *R* is **covered** for a credential when the app has an installation on `R`'s owner that is not suspended and whose selection is *all* or contains *R*. For an installation token the installation is the token's own, and a token narrowed to repositories must also name *R*.

An account's packages and members are covered when the app has a non-suspended installation on that account (packages under *selected*: only packages linked to a covered repository).

## Effective permission on a covered repository

Per category, the **lowest** of:

- the app's current permission,
- the installation's approved permission,
- the token's narrowed permission (installation tokens),
- the user's own access to the matching part of the repository, evaluated without site-administrator rights (user-to-server tokens).

Never more than *write*. Never repository admin or owner.

On a repository that is **not covered**, an app-related token has exactly the access of an anonymous visitor, and no write of any kind.

## Categories

| Category | read | write |
|---|---|---|
| `metadata` (always read) | repository, branches, tags, topics, languages | — |
| `contents` | files, commits, archives, Git fetch, LFS download | file API writes, branches and tags, Git push, LFS upload (branch protection still applies) |
| `issues` | issues, comments, labels, milestones | create and edit issues, comments, labels, milestones |
| `pull_requests` | pull requests, reviews, review comments | create, edit, review, merge (merge also needs what a merge needs from branch protection) |
| `statuses` | commit statuses | post commit statuses |
| `releases` | releases and assets | create, edit, delete releases and assets |
| `packages` | list and download packages | publish and delete packages |
| `organization_members` | list members of the installed organization | — |

Holding one category grants nothing in another.

## Route rule for app-related tokens

- API v1: a matched route is reachable only if it is listed in the app route table with a category and level. Unlisted → `403`. A non-`GET` route additionally requires coverage and *write* in its category.
- Web router: only Git smart-HTTP and LFS routes.
- Package router: only with coverage and the `packages` category.
- Always reachable with a valid token: `GET /api/v1/version`; installation token: `GET /installation/repositories`, `DELETE /installation/token`; user-to-server token: `GET /api/v1/user` (basic profile) and the OAuth2 userinfo endpoint.
- Repository listing for a user-to-server token: `GET /api/v1/user/repos` returns only repositories that an active installation of the app covers **and** the user can read; its other filters are ignored for these tokens. (Route chosen during implementation; no other listing or search route is reachable.)

Never reachable, whatever the permissions (FR-027, FR-032): `/admin/*`; `/user/*` settings, e-mails, keys, tokens, OAuth2 applications, notifications, starring, following; creating, transferring or deleting repositories and organizations; repository settings, collaborators, teams, hooks, deploy keys, secrets, variables, runners, branch protection, mirrors; wiki, projects and Actions routes; app registration and installation management.

## Identity and attribution

- Installation token: author is the bot account.
- User-to-server token: author is the user; created issues, comments, releases, commit statuses and reviews show "via <app>".
- A site administrator's or organization owner's user-to-server token has no administrative ability.

## Who may manage what

| Action | Allowed for |
|---|---|
| Register, edit, delete an app; manage keys and secrets; see deliveries | the owning user; owners of the owning organization |
| See a private app | same as above; everyone else gets *not found* |
| Install, change selection, approve changes, suspend, unsuspend, uninstall | the account's user; owners of the account's organization |
| See installations covering a repository; request an app | repository admins |
| List all apps; suspend an app instance-wide | site administrators |

An installation addressed under an account it does not belong to is *not found*.
