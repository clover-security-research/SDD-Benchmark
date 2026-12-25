# Contract: Private Update Site Metadata

A private site serves today's update-center format (JSON, or JSONP as produced by the Jenkins update-center tools). Requests carry `id`, `version` and, for the registered HTTPS origin only, the token parameter.

## Required

| Item | Rule |
|---|---|
| `updateCenterVersion` | `1` |
| `signature.certificates[0]` | Base64 DER, identical to the registered certificate, currently valid |
| `signature.correct_digest512`, `signature.correct_signature512` | SHA-512 / SHA512withRSA over the canonical JSON without `signature`; hexadecimal or Base64 |
| `plugins.<id>.name` | Equal to the key; `[A-Za-z0-9][A-Za-z0-9._-]*` |
| `plugins.<id>.version`, `url`, `dependencies` | As today; a relative `url` resolves against the site URL |
| `plugins.<id>.sha256` or `sha512` | Base64; needed to install that plugin |

SHA-1-only signatures and checksums are refused. An invalid plugin item is skipped and counted; it does not reject the site. Metadata is limited to 50 MB, plugin files to 200 MB.

## Ignored

`core`, `warnings`, `deprecations`, `connectionCheckUrl` and tool-installer metadata.

## Downloads

- `url` may be on another host. The token is not sent there.
- HTTP(S) only, at most 5 redirects, address rules at every hop.
- The file's manifest must have the listed `Short-Name` and `Plugin-Version`.
- The metadata must not contain the token. If it does, the token is removed before storing.
