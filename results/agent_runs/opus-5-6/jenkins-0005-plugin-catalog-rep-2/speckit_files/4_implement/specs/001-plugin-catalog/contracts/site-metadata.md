# Contract: Private update-site metadata

A private repository serves two files from the same directory. Nothing changes for existing sites.

## `update-center.json` (required)

The current Jenkins update-site format, at the registered address:

- `updateCenterVersion` is `1`.
- Each plugin has `name`, `version`, `url`, `requiredCore`, `dependencies` and at least one of `sha512`, `sha256` or `sha1` (Base64).
- `signature` contains `certificates` and `correct_digest512`/`correct_signature512`. The SHA-1 pair is accepted as it is today.
- The first certificate must be exactly the certificate registered with the site.
- `warnings` may add warnings for plugins this site supplies. `core`, `connectionCheckUrl` and tool-installer data are ignored.

## `plugin-versions.json` (optional)

The format published at `https://updates.jenkins.io/plugin-versions.json`, signed with the same kind of `signature`. The signature may cover either the canonical form, as for `update-center.json`, or the exact text of the file without its `signature` member, as the Jenkins project publishes it:

```json
{
  "updateCenterVersion": 1,
  "plugins": {
    "git": {
      "5.7.0-nw3": {
        "name": "git",
        "version": "5.7.0-nw3",
        "url": "https://repo.example.com/git/5.7.0-nw3/git.hpi",
        "requiredCore": "2.504.3",
        "sha256": "…",
        "dependencies": [{"name": "git-client", "version": "6.1.0", "optional": false}]
      }
    }
  },
  "signature": {}
}
```

Without this file, only the version in `update-center.json` is offered. *Latest patch* can then miss a fix once a newer minor version is published, and rollback depends on the kept version. The Artifactory and Nexus setup pages should recommend publishing it.

If both files list a version with different checksums, `update-center.json` applies.

## Requests Jenkins makes

- `GET` with the token as a query parameter, only to the registered scheme, host and port, and only over HTTPS.
- Up to 5 redirects. The token isn't sent to another host.
- Standard Jenkins proxy settings; a proxied host must be allowed by an administrator.
- Up to 100 MB per metadata file.
