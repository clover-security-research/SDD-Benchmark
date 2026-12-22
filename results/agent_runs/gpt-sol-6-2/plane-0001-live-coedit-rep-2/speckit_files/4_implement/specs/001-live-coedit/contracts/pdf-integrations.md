# Scoped PDF adapters

Post to `/live/pdf-export/` with `coedit: true`, `workspaceSlug`, `projectId` and `pageId`. A successful response is `application/pdf` with the pinned revision in `X-Plane-Revision`. The server derives content and asset access from the verified audience.

- Web uses the requesting user’s session. The optional `layoutId` selects a layout configured for the page’s workspace and enabled by its entitlement.
- Portal passes the verified page publication anchor as `publication`. The API checks the page, active project link and publication record on each request.
- Vault supplies its job token in `X-Coedit-Archive-Token`. Configure `COEDIT_ARCHIVE_JOBS` as an object keyed by the SHA-256 hex digest of each token. Each job has `workspace`, `project`, `pages` and a Unix `expires` time. The optional `issues` list scopes archived issue references. Archive reference targets use neutral placeholders when outside the job’s authority.

An unavailable layout returns a 400. Retry without `layoutId` for the default layout. Configure the same live service secret in both services and allowlist storage origins in live with `COEDIT_ASSET_ORIGINS`. Asset redirects and assets outside the allowlist are unavailable.
