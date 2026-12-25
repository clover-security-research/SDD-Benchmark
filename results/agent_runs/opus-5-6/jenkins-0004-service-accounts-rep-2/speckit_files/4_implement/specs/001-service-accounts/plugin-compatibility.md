# Plugin Compatibility: Service Accounts

Task T117. Date of the search: 2026-12-25.

## Question

Since this feature, `getACL()` of items, views, nodes, clouds, computers, users and `Jenkins` returns the strategy's ACL inside a `ServiceAccountACL` (research R2). Two kinds of plugin code could be affected:

1. Code that casts the result of `getACL()` to `SidACL` or another type. The cast would fail.
2. Code that asks the authorization strategy directly. It does not see the wrapper, so the strategy's own ACL decides about service accounts.

## Method

- Source: the current update center. The 500 most installed plugins, and all others whose name contains `auth`, `role`, `strategy`, `security`, `folder` or `permission`; 547 in total.
- The constant pools and code of all their own and bundled classes were searched for `checkcast` and `instanceof` of `SidACL`, `SparseACL`, `AbstractACL` and `GlobalMatrixAuthorizationStrategy$AclImpl`, and for calls of `getACL(…)` and `getRootACL()` on an `AuthorizationStrategy`.
- 546 were read. `aws-java-sdk` could not be: its download is not a valid archive.
- Not found this way: reflection, Groovy scripts, and plugins that are neither popular nor named as above. `usage-in-plugins` over all plugins should be run before the flag is turned on.

## Casts

| Plugin | Use | Outcome |
|---|---|---|
| `folder-auth` 217 | Casts to `SidACL` | Not affected. Only values from its own caches are cast |
| `azure-ad` 731 | `inheritingACL` combines the ACL of an item with `Item.getACL()` of its parent. It tests with `instanceof SidACL` before casting | No failure. The parent's ACL is no longer a `SidACL`, so the plugin's existing general branch is used. Permissions of people inherited from folders should be tried once with this plugin before release |

No plugin was found that casts a result of `getACL()` without testing it.

## Direct use of the strategy

| Plugin | Class | Outcome for service accounts |
|---|---|---|
| `plugin-util-api` | `JenkinsFacade` | Refused, see below |
| `matrix-auth` | Listeners, inheritance strategies | Refused by `SidACL` |
| `role-strategy`, `folder-auth`, `azure-ad` | Their own strategies | Refused by `SidACL` |
| `support-core`, `categorized-view`, `pubsub-light`, `job-import-plugin`, `security-inspector` | Various permission checks | Refused, see below |
| `github-oauth`, `gitlab-oauth` | Their own ACLs, which do not extend `SidACL` | Refused: an unknown type of authentication gets rights only if its *name* is an administrator, the agent user, `SYSTEM` or `anonymous`. The id of a service account contains a slash and cannot be a GitHub or GitLab login |

`SidACL`, `SparseACL` and the ACL of *Anyone can do anything* refuse service accounts themselves. A direct call therefore gives a service account **less** than it should have, never more. In practice, pages of plugins that use `JenkinsFacade` can lack content for service accounts even inside their scope.

**Remaining risk**: a strategy that is not built on `SidACL` and gives rights to everybody who is authenticated would also give them to service accounts when a plugin asks it directly. None was found among the plugins searched.

## Result

No change to a plugin is necessary before release. Suggested follow-ups:

- `plugin-util-api`: use `AccessControlled.hasPermission` instead of asking the strategy.
- `azure-ad`: test inherited permissions with a build of core that contains this feature.
