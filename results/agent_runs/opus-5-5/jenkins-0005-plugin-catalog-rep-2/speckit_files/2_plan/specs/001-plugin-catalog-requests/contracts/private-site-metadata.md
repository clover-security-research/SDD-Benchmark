# Contract: Private update site metadata

**Feature**: `001-plugin-catalog-requests` | Requirements: FR-006, FR-007, FR-009, FR-011, FR-023 | Research: R5, R6, R7

This is what an organisation's private repository (for example, Northwind's `northwind-plugins`) must serve so that the catalog accepts it.

## 1. `update-center.json` at the registered metadata URL (HTTPS, required)

This uses the same format as the Jenkins project's update center, which core parses with `UpdateSite.Data`. It may be wrapped as `updateCenter.post(...)`, and `DownloadService.loadJSON` handles both forms. Required elements:

```json
{
  "updateCenterVersion": "1",
  "id": "northwind-plugins",
  "plugins": {
    "git": {
      "name": "git", "title": "Git (Northwind build)", "version": "5.7.0-nw3",
      "url": "https://plugins.northwind.example/download/git/5.7.0-nw3/git.hpi",
      "sha256": "<base64 SHA-256>", "requiredCore": "2.479.1",
      "dependencies": [{"name": "scm-api", "version": "698.v8e3b_c788f0a_6", "optional": false}]
    }
  },
  "warnings": [],
  "signature": {
    "certificates": ["<base64 DER of the registered certificate>"],
    "correct_digest512": "…", "correct_signature512": "…"
  }
}
```

- The signature is verified by `JSONSignatureValidator` with the **registered certificate as the only trust anchor**. A different signer gives `UNTRUSTED_SIGNER`, and the whole metadata is rejected (US4-AS2).
- A plugin without `sha256` (or `sha512`) is listed but cannot be installed: *Skipped — no checksum in site metadata*.
- `warnings` entries are honoured like those from the Jenkins project site.

## 2. Optional `plugin-versions.json` in the same directory as the metadata URL

```json
{
  "plugins": {
    "git": {
      "5.7.0-nw3": {"version": "5.7.0-nw3", "url": "…/5.7.0-nw3/git.hpi", "sha256": "…", "requiredCore": "2.479.1", "dependencies": [ … ]},
      "5.7.1-nw1": {"version": "5.7.1-nw1", "url": "…/5.7.1-nw1/git.hpi", "sha256": "…", "requiredCore": "2.479.1", "dependencies": [ … ]}
    }
  },
  "signature": { "…": "same structure as above, same registered certificate" }
}
```

- For private sites this file is used **only if signed** by the registered certificate. Otherwise only the versions in `update-center.json` can be resolved.
- It enables *Latest patch* resolution across several releases, pinned older versions, and rollback to a listed version.

## 3. Token transport

- If a token is configured, the controller adds `?<tokenParameter>=<token>` (or `&…`) to requests whose scheme, host and port equal those of the registered metadata URL. This covers metadata, the version index, and downloads on the same origin.
- Redirects are followed manually (at most 5). The token is **not** sent on any hop to a different origin. Downloads hosted elsewhere (for example a CDN) must be accessible without the token, for example through pre-signed URLs.
- The token never appears in anything the controller displays or logs.

## 4. Test connection result (FR-009)

`POST /pluginCatalog/sites/{id}/testConnection` returns:

```json
{"pluginCount": 12, "signature": "VALID", "message": "12 plugins found; signature valid (CN=Northwind Plugin Signing)"}
```

`signature` is one of `VALID`, `INVALID` (bad digest or signature), `UNTRUSTED_SIGNER` (signed, but not by the registered certificate), `NOT_SIGNED` or `CHECK_DISABLED`. `message` never contains the token or a tokenised URL.
