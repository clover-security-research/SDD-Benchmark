# Contract: Access Decisions

This is the only place a service account's permissions are decided: `ServiceAccountAccess.allows(authentication, object, permission)`, reached through the guarded `getACL()` methods.

## Decision order

The first failing step refuses.

1. The feature is enabled and the registry is loaded.
2. The account UUID exists, is enabled and is not conflicted.
3. `TOKEN` only: the current time is before the expiry, and a static token still exists.
4. Exchanged tickets (`TOKEN` and `BUILD`):
   a. The ticket's `epoch` equals the account's.
   b. The provider UUID is registered.
   c. The rule UUID exists in the account, and its current providers and conditions still match the ticket's claims.
5. Overall/Read on the controller is allowed. Every other permission on `Jenkins`, nodes, clouds, views and users is refused.
6. `UNBOUND` is refused everything else.
7. The object is an item, or a build (decided as its job), and the permission or one in its `impliedBy` chain is offered.
8. All of these allow it, each checked independently:
   a. the account's current scope;
   b. exchanged: the access issued with the token;
   c. exchanged: the rule's current *Limit to*, if set.

The configured authorization strategy is never consulted. The request filter runs steps 1 to 4 on every request, so a refused token gets 401 rather than a series of 403s.

## Core classes changed

| Class | Change |
|---|---|
| `AbstractItem`, `Job`, `Node`, `User`, `View`, `Cloud`, `IComputer`, `Jenkins` | `getACL()` guarded |
| `SidACL`, `AuthorizationStrategy.Unsecured` | Refuse service accounts |
| `Jenkins` | `getItemByFullName`, `getTarget` (path resolution); `reload` (registry) |
| `User` | Transient record, no save, no self rule, unbound impersonation |
| `ApiTokenProperty`, `BasicApiTokenHelper` | No user tokens by or for service accounts |
| `ApiTokenStore` | Shared generation and hashing with a version argument |
| `SecurityRealm`, `HudsonFilter` | Token filter; realm-collision check |
| `HudsonPrivateSecurityRealm` | Sign-up rejects account ids |
| `Queue.Item` | `authenticate2()` narrowing |
| `Node`, `MappingWorksheet` | Agent/Build check for service-account builds |
| `DirectoryBrowserSupport` | No resource-domain redirect for service accounts |
| `BasicHeaderProcessor` | Undecodable headers no longer logged in full |

## Who may change what

| Action | Folder ownership | Delegation check on the whole resulting scope |
|---|---|---|
| Create; re-enable; widen scope | Item/Configure | Yes |
| Add, change or reorder trust rules | Item/Configure | Yes |
| Create a static token | Item/Configure | Yes |
| Purely narrow the scope; rename; describe | Item/Configure | No |
| Disable; delete; delete a rule; revoke a token | Item/Configure | No |
| Providers, maximum lifetime, import | Overall/Administer | Import: yes |
| View, history, tester | Signed in, Item/Read | No |

- Administrators may do all of these in every folder.
- Any service-account caller, including a build running as one, is refused everything in this table, viewing included.
- The delegation check covers each grant's folder and every item currently below it.
- A scope change is purely narrowing only if the new scope's grants are each covered by an old grant.
- A service account may not delete a folder whose subtree contains service accounts.
