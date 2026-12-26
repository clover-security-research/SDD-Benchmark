# Contract: Connections to review platforms

`GuardedClient` is the only class in the app that opens outgoing connections. It covers tests, uploads, OAuth token requests and requests of the AWS SDK.

## Before every request

This includes each redirect and each retry.

1. The address is `https`, has a host, and contains no user name or password.
2. The host is converted to lower-case ASCII and stripped of a trailing dot.
3. If the destination is marked on-premises **and** host and port exactly match an approved platform at this moment, the host may be internal.
4. Otherwise the name is resolved (A and AAAA records, following CNAMEs). If there is no address, or **any** address is local according to `IpAddressClassifier`, the request is refused. IP addresses written as host go through the same check in every notation.
5. The connection is forced to a checked address with `CURLOPT_CONNECT_TO`. This also works through the configured proxy, which then receives the address instead of the name. TLS still verifies the certificate for the host name.
6. Certificate verification is always on. Private certificate authorities are added with `occ security:certificates:import`.

The instance settings `allow_local_remote_servers` and `dns_pinning` have no influence.

## Redirects

- cURL and Guzzle do not follow redirects. `GuardedClient` handles at most five, each with all checks above.
- Same scheme, host and port: the request is repeated with credentials.
- Different host or port: connection tests follow without credentials. **Uploads stop with an error**, so that evidence is not sent to a host nobody configured. This is stricter than FR-056.
- S3: redirects are not followed.

## What users see

| Case | Shown |
|---|---|
| Answer received | HTTP status and up to 4,096 bytes of the body as plain text |
| Refused by a check, name not found, or connection failed | "The connection could not be established", with no further detail |

- Before display, storage or logging, the credentials are removed from the body in plain, Base64 and URL-encoded form. Control characters are removed, and the text is cut at a character boundary.
- Response bodies are read only up to the limit. Response headers are not shown.
- The exact reason of a refusal goes to the server log, without credentials.

## Limits

- Tests: 10 seconds to connect, 30 seconds in total, 10 tests per user in 10 minutes.
- Uploads: 10 seconds to connect; stopped after 5 minutes without progress.

## Required tests

Internal IPv4 and IPv6 addresses, mapped and NAT64 forms, decimal and hexadecimal notation, `localhost`, names resolving to internal or mixed addresses, a name that changes between check and connection, redirects to all of these, `http` addresses, an approved host on another port, withdrawn approval, and all of the above with `allow_local_remote_servers` on and with a proxy. A listening socket must see no connection (SC-009).
