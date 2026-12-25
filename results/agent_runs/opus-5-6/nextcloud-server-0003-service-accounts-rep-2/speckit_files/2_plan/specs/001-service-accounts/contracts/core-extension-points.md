# Contract: Between Core and the App

Internal, but it carries the security guarantees of the feature. New names live in `OC\` and are not public API, apart from the token type constant.

| Element | Contract |
|---|---|
| `OCP\Authentication\Token\IToken::SERVICE_TOKEN = 4` | `@since 36.0.0`. Always has an expiry, never a password |
| `OC\User\ServiceAccounts::isServiceAccount(IUser\|string): bool` | Works without the app. No extra query for a loaded user |
| `OC\User\Manager::createServiceAccount(string $uid, string $displayName): IUser` | No password at any moment. Usual validation and events |
| `OC\User\ServiceAccounts::markAsService(IUser)` | Conversion only. Runs in the caller's transaction and empties the password |
| `OC\Authentication\Events\AuthorizeServiceTokenEvent` | Dispatched for every lookup of a service token by its secret. **Denied unless a listener calls `allow()`** |
| `OC\Authentication\Events\ResolvePendingSecretEvent` | Dispatched when an `ncs_` secret is unknown. A listener authorizes, promotes and returns the token id, or does nothing |
| `OC\Authentication\Events\AppPasswordRotatedEvent` | After any successful `rotate()` that changed the secret. Contains no secret |
| `IProvider::replaceSecret(int $id, string $oldHash, string $newHash): bool` | Conditional update, service tokens only. False if another change won |

## Guarantees core keeps on its own

These hold with the app disabled or removed, and each has a test that runs without the app:

1. A service account gets no web session, by any route.
2. It has no password and cannot be given one.
3. No credential other than a `SERVICE_TOKEN` with an expiry can be created for it.
4. Its tokens are refused when no listener allows them.
5. It cannot join `admin` or a delegated group, or become a group admin; a group containing one cannot be given delegated rights.
6. Service tokens cannot render web pages, delete themselves or create DAV direct links.
