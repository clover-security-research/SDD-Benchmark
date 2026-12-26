# Contract: What a service-account request may do

Covers FR-008, FR-010 – FR-014, FR-016. This is the specification of
`ServiceAccountAccess.decide(subject, authentication, permission)`; every permission question asked while a
`ServiceAccountAuthentication` is the acting identity is answered by it, regardless of the authorization strategy.

## Decision procedure

```text
decide(subject, a, p):
  1. token := live token for a            (static or exchanged; see liveness below)
     if none → DENY
  2. account := token's account
  3. if subject is the Jenkins root:
        return p == Jenkins.READ           (everything else on the root → DENY)
  4. item := subject                       if subject is an Item
           | subject.getParent()           if subject is a Run
           | the task's owning Item        if subject is a Queue.Item / Queue.Task backed by an Item
           | otherwise → DENY              (views, computers, nodes, clouds, users, plugin objects)
  5. if p is not in the grantable set and not implied-by-chain-reachable from it → DENY
  6. candidates := grants g of account.scope where g.folder == item or is an ancestor of item,
                   and g.permissions contains p or a permission that implies p
     if token is exchanged: additionally require token.issuedScope to cover (item, p)
     if no candidate → DENY
  7. return ANY candidate g for which grantorHolds(g, item, p)

grantorHolds(g, item, p):
  ADMINISTRATOR / CONFIGURATION grantor → true
  USER grantor → the installed authorization strategy's own ACL for `item`
                 grants p to that user's current Authentication;
                 if the user or their Authentication cannot be resolved → false
```

Liveness:

| Token | Live when all hold |
|---|---|
| Static | account exists, enabled; token present; now < `expiresAt` |
| Exchanged | account exists, enabled; record present; now < `expiresAt`; account id unchanged since issue; the issuing rule still exists with unchanged providers, conditions and *Limit to* |

## Reachable URL surface

For a service-account request the controller root dispatches only:

| Path | Purpose |
|---|---|
| `job/<name>/…` (nested) | items; each step is an item in scope, or an opaque path segment for a strict ancestor of a granted folder, or 404 |
| `queue/…` | queue API; items visible per `Item.READ` on their task |
| `cli`, `cli/ws` | command-line client |
| `crumbIssuer/…`, `whoAmI/…` | client compatibility |
| `service-accounts/exchange` and other unauthenticated root actions, always-readable paths | same as for anonymous |

Everything else under the root (`/api`, `/manage`, `/computer`, `/view`, `/user`, `/people`, `/script`,
`/pluginManager`, `/credentials`, …) → `404`/`403` for a service account.

An opaque ancestor segment has no page, no API, no configuration and no listing; the only thing learned is that the
path to a granted folder exists.

## Invariants (each has a dedicated negative test)

1. Under every built-in strategy (`Unsecured`, `FullControlOnceLoggedIn`, legacy, matrix-style) a service account has
   no permission that step 6/7 does not yield. Naming the account id in the strategy changes nothing.
2. A service account never holds `Jenkins.ADMINISTER`, `Jenkins.MANAGE`, `Jenkins.SYSTEM_READ` or any non-item
   permission.
3. A service account cannot perform any service-account, trust-rule, token or identity-provider management action,
   even with `Item/Configure` on its own folder.
4. A grant never confers a permission on an item that its grantor does not currently hold on that item.
5. An exchanged token never exceeds its issued scope, nor the account's current scope.
6. Permission answers do not depend on the account's *name*: a human user who happens to have the same id is an
   ordinary user and is judged by the authorization strategy.

## Builds started by a service account (FR-016)

- The queue item carries a `ServiceAccountCause`.
- If no build-authorization component claims the item, the build identity is unchanged from today.
- If a build-authorization component resolves the triggering identity and yields the anonymous identity for a
  build whose root cause is a `ServiceAccountCause`, the build runs as that service account bound to the triggering
  token: the same decision procedure and liveness rules apply for the whole build.
- A build-authorization component's explicit choice of a named user or of the system identity is not altered.
