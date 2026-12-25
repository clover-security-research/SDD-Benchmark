# Contract: Outbound requests to destinations

Applies to **Test connection** and **Deliver**, for every destination type, on every attempt and every redirect hop.

## Decision table

| Destination | Endpoint address | Result |
|---|---|---|
| ordinary | `https`, resolves only to public addresses | allowed |
| ordinary | `http` | refused |
| ordinary | is, or resolves to, any internal address | refused, nothing is sent |
| on-premises | origin equals an approved entry | allowed, including its internal address; `http` only if the entry allows it |
| on-premises | origin not approved (never was, or approval removed) | refused; saving with the flag is refused too |

"Internal" means loopback, private (RFC 1918), link-local including the cloud metadata address, unique-local and link-local IPv6, IPv4-mapped forms of these, carrier-grade NAT, multicast, unspecified addresses, and any address or host name of the instance itself. A host name is internal if any address it resolves to is internal. The connection is made to the address that was checked.

"Origin" is scheme, host and port, compared exactly after lower-casing the host and applying default ports. An approval never extends to other hosts, ports or schemes.

The instance-wide switch `allow_local_remote_servers` does not relax these rules.

## Redirects

- Not followed automatically. At most 3 are followed.
- Each target is checked with the table above as if it were the destination's endpoint. An on-premises approval covers a redirect target only if the target has the same approved origin.
- Credentials (basic auth, bearer token, signed headers) are sent only to the configured endpoint's origin.

## What the case team sees

| Case | `allowed` | `status` | `message` |
|---|---|---|---|
| Request sent and answered | true | HTTP status | first 4 KB of the response body as plain text (invalid bytes and control characters removed) |
| Request sent, no answer | true | none | fixed text: connection failed or timed out |
| Refused by the rules above | false | none | fixed text: address not allowed for this destination |

No response content from a refused address is stored or shown anywhere, including the case log and the server log.

## Credentials

Stored encrypted; accepted on create and update; never returned; removed when the endpoint address changes; not written to the case log, the admin audit log, exports, exceptions or log messages.

## Delivery schedule

Attempts after failures at roughly 1, 5, 15 and 60 minutes, then every 3 hours, until 24 hours after the first attempt; then `failed`. A deleted destination or an expired export ends the delivery as `failed` with that reason. A case member can start a failed delivery again.
