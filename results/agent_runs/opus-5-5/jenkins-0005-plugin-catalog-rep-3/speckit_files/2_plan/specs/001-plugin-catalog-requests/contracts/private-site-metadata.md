# Contract: What a private update site must serve (FR-011–FR-016, R-03, R-05)

**Feature**: `001-plugin-catalog-requests` | Audience: teams hosting internal plugins (Artifactory, Nexus, static HTTPS)

## Metadata URL (registered)

- `https://` URL returning **`update-center.json`** in the format produced by the Jenkins update-center generator:
  plain JSON, or JSONP wrapped as `updateCenter.post(<json>);` (both accepted).
- Required: `"updateCenterVersion": 1`, `"id"`, `"plugins"` map (`name`, `version`, `url`, `sha256`, `requiredCore`,
  `dependencies[{name, version, optional}]`), optional `"warnings"` array (same schema as the Jenkins project site).
- **Signature**: the standard `"signature"` block (`certificates`, `correct_digest512`, `correct_signature512`, …),
  whose certificate chain must terminate in **the certificate registered for this site** (pinned trust anchor).
  Metadata signed by any other certificate is rejected and the previous metadata is kept (Story 4 scenario 4).

## Version index (optional, enables *Latest patch*, version choice and rollback to listed versions)

- **`plugin-versions.json`** in the same directory as the metadata URL (i.e. metadata URL with the last path segment
  replaced), format of the update-center generator: `{"plugins": {"<id>": {"<version>": {url, sha256, requiredCore,
  dependencies, releaseTimestamp}}}}`.
- Used only if it carries a valid `"signature"` block verified the same way as the metadata. Otherwise ignored and
  only the metadata's single version per plugin is a candidate.

## Authentication

- If a token is configured, the controller appends `?<tokenParam>=<token>` (or `&…`) to requests whose scheme, host
  and port equal those of the metadata URL — metadata, version index and plugin downloads on that origin.
- Plugin `url`s pointing at another origin are fetched **without** the token. Hosts should therefore serve plugin
  files from the same origin as the metadata, or from a location that does not need the token.

## Downloads

- Each plugin file must match the `sha256` (and `sha512` if present) in the metadata; otherwise the install fails and
  nothing is installed.
