# Contract: Permissions

Implements FR-021 to FR-024. API operations not listed are refused with 403 for app tokens.

## Categories

| Category (key) | Levels | Repository unit | Consent text must mention |
|---|---|---|---|
| Metadata (`metadata`) | read, always | none | Repository names and descriptions |
| Contents (`contents`) | read, write | Code | For write: **includes workflow files** |
| Issues (`issues`) | read, write | Issues | |
| Pull requests (`pull_requests`) | read, write | Pull requests | Merging also needs *contents: write* |
| Commit statuses and checks (`statuses`) | read, write | none | |
| Releases (`releases`) | read, write | Releases | Creating a release can create a tag |
| Packages (`packages`) | read, write | Packages | |
| Organization members (`members`) | read | none | |

A missing key means `none`. Unknown keys are refused.

## API operations

Paths are under `/api/v1`; `R` is `/repos/{owner}/{repo}`. GET needs *read* and other methods *write* unless noted.

| Category | Operations |
|---|---|
| None needed | `/version`, `/signing-key.*`, `/gitignore/templates*`, `/licenses*`, `/label/templates*`, `/markup`, `/markdown*`; app token endpoints in [rest-api.md](rest-api.md) |
| `metadata` | GET `R`, `R/topics` |
| `contents` | `R/contents*`, `R/contents-ext*`, `R/file-contents` (POST needs *read*), `R/raw/*`, `R/media/*`, `R/archive/*`, `R/{tarball,zipball,bundle}/*`, `R/branches*`, `R/tags*`, `R/commits*` except status, `R/git/*`, `R/compare/*`, `R/code/search`, `R/editorconfig/*`, `R/diffpatch`; GET `R/languages`, `R/licenses`, `R/issue_templates`, `R/issue_config*`, which require code access today |
| `issues` or `pull_requests`, by target | `R/issues` and `R/issues/{index}` with comments, reactions, assets, labels, assignees, deadline, dependencies, blocks and timeline; `R/issues/comments*` |
| `issues` or `pull_requests`, either | `R/labels*`, `R/milestones*`, GET `R/assignees*`, `R/reviewers` |
| `pull_requests` | `R/pulls*`; POST `R/pulls/{index}/merge` and `/update` also need *contents: write* |
| `statuses` | `R/statuses/{sha}`, `R/commits/{ref}/status`, `R/commits/{ref}/statuses` |
| `releases` | `R/releases*` with assets |
| `packages` | `/packages/{username}*` |
| `members` | GET `/orgs/{org}/members`, `/orgs/{org}/members/{username}`; installation tokens on their own account; user tokens where the app is installed and the user may see the list |

Never available: repository creation, deletion, transfer, forks and settings; topics (write); collaborators, teams, hooks, keys, secrets, variables, runners, branch and tag protection, mirrors, wiki, projects, Actions; pinning, locking and deleting issues; time tracking, stars, watches, notifications; site-wide search; account, organization and site administration; scheduling auto-merge.

## Other surfaces

| Surface | Requirement |
|---|---|
| Git and LFS fetch | `contents: read` |
| Git and LFS push | `contents: write` |
| Push to `refs/for/*` | `contents: read` and `pull_requests: write` |
| Wiki repositories, push-to-create, SSH | Refused |
| Raw, media and archive downloads | `contents: read` |
| Release attachments | `releases: read` |
| Issue and pull request attachments | *read* on the target's category |
| Package registries | `packages: read` or `write` |

**Packages and selection**: with *Selected repositories*, only packages linked to a selected repository are reachable. Creating a package, unlinked packages and owner-wide Alpine, Arch, Debian and RPM indexes need *All repositories*. So does unlinking a package. The target repository of a link must be covered.

## Refusals

| Case | Response |
|---|---|
| Invalid, expired, revoked or suspended token | 401 |
| Operation not available to apps, or level too low on a covered repository | 403 |
| Repository or package not covered | 404, as if it did not exist |

Package registries answer 401 where their clients expect it.

## Keeping the list complete

A test walks all registered API routes and fails if a table entry matches no route or if the set of allowed routes differs from the reviewed list.
