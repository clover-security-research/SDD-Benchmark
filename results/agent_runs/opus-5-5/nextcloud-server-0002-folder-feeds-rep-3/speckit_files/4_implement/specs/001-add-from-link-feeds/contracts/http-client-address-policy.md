# Contract: Core HTTP client — per-request local address policy

Public API addition in `lib/public/Http/Client/IClient.php` (since 36.0.0), implemented in
`lib/private/Http/Client/Client.php`, `lib/private/Http/Client/DnsPinMiddleware.php` and
`lib/private/Net/IpAddressClassifier.php`. See [research R3](../research.md#r3-address-safety-internal-hosts-list-dns-pinning-redirects).

## Option

```php
/** @since 36.0.0 */
public const OPTION_LOCAL_ADDRESS_POLICY = 'local_address_policy';

$client->get($url, [
    'nextcloud' => [
        IClient::OPTION_LOCAL_ADDRESS_POLICY => ['*.halvorsen-site.internal', 'nas.example.lan'],
    ],
]);
```

Value: `list<string>` of host patterns (may be empty = public only). Pattern grammar: `host` (exact,
case-insensitive, IDN → ASCII) or `*.domain` (matches any host ending in `.domain`, never `domain` itself).

## Semantics (when the option key is present)

1. Takes precedence over `nextcloud.allow_local_address` and the system setting `allow_local_remote_servers`;
   checks and DNS pinning always run for this request.
2. Host is resolved (A/AAAA/CNAME, existing resolver). IP literals are classified directly.
3. Each address is classified: `forbidden` (loopback, link-local incl. `169.254.0.0/16`/`fe80::/10`,
   unspecified, multicast, broadcast, reserved/documentation ranges, and IPv4-mapped/NAT64/Teredo/RFC 8215
   encodings of those), `private` (RFC 1918, `100.64.0.0/10`, `192.0.0.0/24`, `fc00::/7`, mapped forms) or
   `public`.
4. Reject (`OCP\Http\Client\LocalServerException`) if any address is `forbidden`, or any address is `private`
   and the host does not match a pattern, or there are no addresses.
5. Accepted addresses are pinned via `CURLOPT_RESOLVE` for the request's host:port.
6. Redirect hops followed by Guzzle (when the caller enables them) are checked with the same policy.

Requests **without** the option behave exactly as before (FR-033).

## Tests (core)

- `tests/lib/Net/IpAddressClassifierTest.php`: classification table incl. mapped/encoded forms, `0.0.0.0`,
  `[::]`, `169.254.169.254`, `fd00::1`, decimal/octal IPv4 literals.
- `tests/lib/Http/Client/DnsPinMiddlewareTest.php`: pattern matching (`evilhalvorsen-site.internal`,
  `halvorsen-site.internal.attacker.example`), mixed public/private answers, pinning, precedence over
  `allow_local_remote_servers`.
- `tests/lib/Http/Client/ClientTest.php`: option forwarded, redirect hop rejection.
