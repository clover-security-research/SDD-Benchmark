# Contract: CLI Commands and Extension Points

## CLI

| Command | Arguments | Input | Output |
|---|---|---|---|
| `export-bundle` | `ITEM [-passphrase-stdin]` | Passphrase line | Bundle on standard output; omissions on standard error |
| `import-bundle` | `FOLDER [-passphrase-stdin] [-apply]` | Passphrase line, then the bundle | Preview summary and address, or the result |
| `bundle-inspect` | `[-json]` | Bundle | Manifest and items; secrets shown as `••••` |
| `list-promotion-requests` | `[FOLDER] [-json]` | – | ID, folder, requester, state, expiry, digest |
| `approve-promotion-request` | `ID -digest DIGEST` | – | Result |

- `FOLDER` is `/` for the controller root.
- With `-passphrase-stdin`, the first line of input, up to `\n`, is the passphrase. No option accepts the passphrase itself.
- `bundle-inspect` needs only Overall/Read. It applies every size and structure check but never decrypts.
- `-digest` is the value the approver saw in the preview, so an approval cannot land content nobody reviewed.
- Commands wait for the apply to finish.

Exit codes follow `CLICommand`: `0` success (including a request created), `3` unknown item, `5` refused bundle, blocked preview or failed apply, `6` missing permission.

## Extension points (`@Restricted(Beta.class)`)

| Type | Purpose |
|---|---|
| `PromotionListener` | Notified of exports, pulls, imports, requests (opened, refreshed, returned, expired), approvals, refusals and protection changes. Events carry users, paths and origin, never secret values or passphrases. Exceptions are logged and do not affect the operation |
| `BundleContentFilter` | Names configuration classes that must not travel in bundles |
| `CredentialReferenceChecker` | Reports credential IDs that do not exist on this controller |
| `PromotionContext.isApplying()` | True while an import loads items on the current thread |

## Change to existing API

`hudson.util.Secret.fromPlainText(String)`, `@Restricted(NoExternalUse.class)`: creates a `Secret` without trying to decrypt the input.
