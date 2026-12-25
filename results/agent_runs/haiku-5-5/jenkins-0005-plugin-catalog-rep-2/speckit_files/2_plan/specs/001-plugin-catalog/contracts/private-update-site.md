# Contract: Private Update Site Format and Verification

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) (R-01, R-02, R-06)

This is the external contract that an internal update site (for example an artifact repository) must satisfy to be registered as a private site (FR-006, FR-007, US5). It reuses the standard Jenkins update-center metadata format; the only addition is that the signature must verify against the site's registered certificate.

## Registration inputs (FR-006)

| Input | Required | Notes |
|-------|----------|-------|
| Display name | yes | Shown on the Sites page. |
| Metadata address | yes | HTTP or HTTPS URL of the update-center JSON document. |
| Signing certificate | yes | PEM X.509 certificate that signed the metadata. |
| Access token | no | Stored as a secret. Never displayed after saving. |
| Token parameter name | no | Default `token`. The token is sent as a query parameter on metadata and download requests. |

## Metadata document

The site serves the standard update-center JSON (`update-center.json` format, as produced by the Jenkins update-center tooling). Required shape, as read today by `UpdateSite.Data`:

- A top-level `plugins` object keyed by plugin id. Each plugin has `name`, `version`, `url` (download address), `sha256` (base64), and where relevant `requiredCore`, `dependencies`, and `warnings`.
- A top-level `signature` block. For a private site it must:
  - contain `certificates` and `signature` values produced by the certificate registered on the site (research R-01);
  - verify against that exact certificate. A chain to a different certificate, or a missing signature, fails verification.

Verification failure (FR-007) means the site's plugins are not offered or installed, and the Sites page shows the failure with its reason. The site is not removed.

## Download contract

- The `url` of each plugin is fetched through `ProxyConfiguration` (NFR-003) with the token parameter appended when a token is saved.
- The downloaded bytes must match the plugin's published `sha256`; a mismatch fails the action (FR-026).
- Download URLs are stored and shown with the token parameter removed (FR-011, FR-033). The stored `downloadAddress` never contains the token.

## Version and policy resolution (FR-025, US4)

- `PINNED`: the exact version listed by the first site in order that lists the plugin (FR-008).
- `LATEST_PATCH`: the newest version with the same major.minor as the installed or pinned version.
- `LATEST`: the newest version overall, only when enabled by an administrator.
- A version with an active security warning (`UpdateSite.Plugin.getWarnings()` entries that apply to that version) is never selected through the catalog (FR-027). The queue entry shows *Skipped — security warning* and the advisory link.

## Failure behaviour

| Condition | Result |
|-----------|--------|
| Metadata fetch fails (unreachable, token rejected) | Site reported as failing on the Sites page and in the window result; its plugins are not used (spec edge case). |
| Signature mismatch | Site reported as `SIGNATURE_FAILED`; its plugins are not used (FR-007). |
| Token expired or rejected (HTTP 401/403 on metadata) | Reported as `TOKEN_REJECTED`; nothing installs from that site until the token is updated. |
| Site deleted | Plugins already installed remain installed (FR-010). |

## Interop with existing sites (FR-012, FR-013)

- The Jenkins project's default site and its mirrors are signed by the Jenkins update-center certificates and continue to use the existing validator path unchanged.
- An existing custom site configured by an administrator keeps its content and position when the feature is enabled. An administrator may convert it to a private site by adding a certificate and optional token; its position is kept.

## Test fixtures

- A signed fixture site with a test certificate (positive case).
- The same metadata signed by a different certificate (must fail).
- A metadata document with no signature block (must fail for private sites, must keep working for legacy sites).
- A plugin with the same id as a public plugin and a different version, to test site ordering (US5 scenario 3).
