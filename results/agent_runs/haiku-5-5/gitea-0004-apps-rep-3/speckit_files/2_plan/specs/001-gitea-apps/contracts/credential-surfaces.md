# Contract: where installation credentials and user-authorized tokens are accepted

**Feature**: `001-gitea-apps` | Covers FR-008, FR-011 to FR-014, US2 scenario 5, US7

## Installation credential

| Surface | How the credential is sent | Notes |
| :--- | :--- | :--- |
| REST API | `Authorization: token <credential>` or `Authorization: Bearer <credential>` | Same header forms the REST API already accepts. |
| Git over HTTP | HTTP Basic, username `x-access-token`, password the credential | Mirrors GitHub's installation token form. The username is ignored. |
| Git LFS | The same Basic form as Git over HTTP | Batch and transfer requests carry the same credential (US2 scenario 5). |
| Package registry | Basic or `Authorization` header, as the package protocol already sends it | Registry routes use the same auth group (`routers/api/packages/api.go`). |

Rules that apply on every surface:

- Repository access is limited to the credential's narrowed repository set, intersected with
  the installation's selection (FR-005, FR-006, FR-019).
- Permissions are limited to the credential's narrowed permissions (FR-005, FR-006).
- A request on a repository outside the set is refused on every surface (US2 scenario 3).
  The exact status code per surface follows the existing code for denied access.
- A suspended or uninstalled installation, an expired credential or a revoked one is refused
  with 401 (FR-009).

## User-authorized token (acting for a user)

- Issued by the OAuth2 flow for the app's client (FR-011). Access token lifetime 8 hours,
  refresh token 30 days (FR-013).
- The effective repository set is the repositories the user can read, intersected with the
  repositories covered by an installation of the app (FR-012, US7 scenario 2).
- Content created through the token is attributed to the user with a "via <app name>" badge
  where the content has a web page (FR-014, research D10).
- Revoking the authorization or losing read access stops access at once (US7 scenarios 5 and 6).

## Unchanged

- Existing OAuth2 applications, personal access tokens and deploy keys keep working with their
  current lifetimes and scopes (spec Assumptions).
