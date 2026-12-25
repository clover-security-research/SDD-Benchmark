# Contract: Administrator and Owner Configuration

**Covers**: FR-012, FR-013, FR-014, FR-015, FR-016–FR-022, FR-040–FR-043, FR-046 · **Research**: R-10, R-12, plan Deviations (JCasC)

This contract has two parts: what administrators and owners can configure through the UI, and the stable configuration shape that the JCasC binding will use. JCasC is not part of core, so this contract defines the shape and the plugin binding is a follow-up.

## Administrator: workload identity providers (FR-012, FR-013)

Managed on a global page under the controller's Security settings (`ServiceAccountsRootAction`, `Jenkins.ADMINISTER`).

| Field | Required | Notes |
|---|---|---|
| Display name | yes | Shown in the rule editor and history. |
| Type | yes | `GitHub Actions` or `GitLab CI`. |
| Issuer URL | yes | `https` URL. |

**Presets (one click, FR-013, A16)**
- *GitHub Actions*: type `GITHUB_ACTIONS`, issuer `https://token.actions.githubusercontent.com`.
- *GitLab.com*: type `GITLAB_CI`, issuer `https://gitlab.com`.

Self-hosted GitLab and GitHub Enterprise Server use the custom form with their own issuer URL.

**On save**: keys are fetched asynchronously (R-5). The page shows the fetch result and `lastError`. Saving never waits for the network.

**Removing a provider**: exchanges from its issuer stop and its tokens are refused on next use (A14). The page warns that this invalidates tokens.

**No provider registered**: static tokens still work, and no exchange succeeds (FR-015).

## Administrator: controller-wide maximum lifetime (FR-022)

| Field | Range | Default |
|---|---|---|
| Maximum token lifetime | 15 minutes to 24 hours | 12 hours |

Lowering it below an existing token's lifetime: tokens keep their expiry only if within the new maximum, otherwise they are refused at next use (edge case).

## Owner: service account (FR-001–FR-008, FR-040)

Managed on the folder's **Service accounts** tab (`ServiceAccountsFolderAction`, visible to anyone with Item/Read; create/edit/disable/delete only for owners).

| Field | Required | Rules |
|---|---|---|
| Name | yes | `[A-Za-z0-9._-]`, unique within folder (FR-001). |
| Scope | yes | First grant is always the folder itself. Add grants with a folder picker (FR-004). Permissions from the allowed set (FR-005). |
| Disabled | no | Toggle (FR-007). |

**Saving** is refused, listing each missing permission per folder, if the saver lacks any permission in any granted folder (FR-006, A8, US1-5).

## Owner: trust rule (FR-016–FR-021)

| Field | Required | Rules |
|---|---|---|
| Name | yes | Unique within the account. |
| Repository | yes | Exact or `*` pattern. Next to the field, show how the repository is written on each registered provider (FR-019). |
| Branch | no | Exact or glob, case-sensitive. |
| Environment | no | Exact or glob. |
| Event | no | Exact or glob. For pull requests, `pull_request` or empty (FR-018). |
| Workflow | no | Exact or glob, case-sensitive. |
| Limit to | no | Subset of the account's scope (folders and permissions). Refused on save if it includes a permission the account lacks (FR-020, US3-4), or the saver lacks (FR-006). |
| Token lifetime | yes | 15 minutes to controller maximum. Default 1 hour (FR-021, A11). |

Rules are ordered and can be reordered (FR-016). Empty conditions are ignored.

**Rule tester (FR-039)**: on the account page. Input: an ID token. Output: which rule would match, or the reason no rule matches, per rule. It does not mint a token and does not change any history entry's outcome. Available to members and owners (US4-5).

## Owner: static tokens (FR-009, FR-010)

- Create: name and expiry 1–90 days (default 30, A12). The value is displayed once.
- List: name, created, expires, last used.
- Revoke: removes the token (immediate).

## Owner: audit (FR-042)

Every change to an account, rule, or token is appended to the account's audit list with who, what, and when, and logged at INFO.

## Administrator: all accounts (FR-043)

`ServiceAccountsRootAction` lists every service account in every folder, with folder, scope summary, rule count, disabled state, and last-used time. Also shows metrics (FR-045): exchanges by provider and result, active accounts, token authentications by kind.

## Administrator: import from user (FR-044, A4)

From a user page or the admin list: choose a target folder. The proposed scope equals the user's current permissions in that folder (FR-044). Saving creates a new account. The source user is not modified or disabled (A4).

## Stable configuration shape (for the JCasC binding, FR-046)

Core exposes this shape through `@DataBoundConstructor` and `@Symbol` descriptors, so a configuration-as-code binding can reuse it. The shape below is the contract; the JCasC plugin mapping is out of this repository.

```yaml
jenkins:
  serviceAccounts:
    maxTokenLifetime: 12h          # 15m .. 24h, default 12h (FR-022)
    providers:
      - displayName: GitHub Actions
        type: githubActions        # githubActions | gitlabCi
        issuer: https://token.actions.githubusercontent.com
      - displayName: GitLab.com
        type: gitlabCi
        issuer: https://gitlab.com
```

Accounts and rules are owner-managed in the UI (per the spec, FR-040). They are not declared in JCasC in this release, so the shape covers only controller-wide settings and providers. If accounts must be declared in code, that is a follow-up requirement (see plan Deviations).

**Compatibility**: adding optional keys is compatible. Renaming `type` values is breaking.
