# Contract: Changes to server core

Three internal changes. None alters `OCP` or existing behaviour. Each has its own tests and can be reviewed separately.

## 1. `address_check` request option

Files: `lib/private/Http/Client/{Client,ClientService,DnsPinMiddleware}.php`

```php
$client->get($url, ['nextcloud' => ['address_check' => $check]]);
// callable(string $host, list<string> $ips): void; throws LocalServerException to refuse
```

When the option is set:

- The host is always resolved. An IP literal, in any notation, is passed as its normalised form.
- The callable gets **all** addresses before any connection. No answer, or no address, means the request fails.
- The connection is pinned to these addresses: `CURLOPT_RESOLVE` directly, `CURLOPT_CONNECT_TO` through a proxy.
- `allow_local_address`, `allow_local_remote_servers` and `dns_pinning => false` do not disable it, and the built-in local address checks are replaced by the callable.
- It runs for every request that reaches the handler, including redirects.

Without the option, requests behave as before. `ClientService` must therefore always add the middleware and apply `dns_pinning` inside it.

## 2. Hidden trigger token in logs

File: `lib/private/Log/LogDetails.php`. In the `url` field, the path part after `/apps/files_feeds/trigger/` becomes `***`. This covers `nextcloud.log` and the audit log.

## 3. Cache reset for long-running jobs

Files: `lib/private/User/Manager.php`, `lib/private/Group/Manager.php`. A public, internal `clearCache()` empties the per-process user, group and membership arrays.
