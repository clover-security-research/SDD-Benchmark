# Interface contracts

## Bundle v1

A `.jbundle` is a ZIP with `manifest.json`, `items/<relative-path>/config.xml` for every declared item and optional `secrets.bin`. The manifest contains `version`, `sourceUrl`, `sourceFingerprint`, `exporter`, `exportedAt`, an ordered `items` array with path, descriptor ID, XML digest, plugin/version requirements, credential references and omitted-field IDs, and envelope metadata when present. Entries use UTF-8 and slash separators. Reject unknown versions, duplicate or aliasing paths, unsafe names, symlinks, undeclared entries, external XML resolution and payload integrity failures. Require normal Jenkins item naming rules after decoding. Limit compressed and expanded bytes independently to the configured maximum and enforce entry and per-document limits. Default maximum bundle age is seven days from export, independent of staging retention and request expiry. A pending upload validated at intake uses its request deadline.

File envelopes use AES-GCM with salted PBKDF2-HMAC-SHA256 key derivation. Linked envelopes wrap the data key for the verified recipient. Authenticate the versioned envelope metadata and canonical manifest digest. Publish serialization, cryptographic parameters and deterministic interoperability fixtures with the format guide. Metadata-only offline inspection lists manifest information. Explicit authorized secret inspection prompts locally and displays decoded fields only in the requested terminal/output stream.

## User and automation surfaces

All routes are relative to item or destination URLs unless specified. Subjects and destinations come from the authenticated Jenkins context. Interactive POSTs retain normal crumbs. API token automation uses existing Jenkins authentication and crumb behavior. Root import additionally requires Overall/Administer.

| Intent | UI and remote operation | Server CLI |
|---|---|---|
| Export | Item **Export bundle**, POST `promotion/export` with explicit secret option and protected passphrase field | `export-job-bundle ITEM [--include-secrets]` streams archive to stdout |
| Preview upload or immediate apply | **Import bundle**, POST multipart `promotion/import` with bundle, optional passphrase and mode `preview` or `apply` | `import-job-bundle DESTINATION [--apply]` reads ZIP on stdin |
| Apply reviewed preview | POST `promotion/previews/{id}/apply` | `apply-job-bundle DESTINATION PREVIEW_ID` |
| Manage sources and pull | Folder source configuration plus **Promote from…**. POST discovery, source changes, authorized browse and pull under `promotion/sources` | Uploaded and linked previews share apply and review commands |
| Start handoff | **Promote to…** posts selection on source. Target landing GET requires session and destination access. POST confirmation loads preview | Browser handoff |
| Review | Request list/detail, POST `promotion/requests/{id}/approve` and `promotion/requests/{id}/refresh` | `list-promotion-requests`, `approve-promotion-request`, `refresh-promotion-request` scoped to destination |
| Inspect | Local `java -jar jenkins-cli.jar bundle-inspect FILE [--show-secrets]` | Client-only operation, requires no URL or network |
| History and metrics | Item history action and administrator-only JSON aggregates | Standard Jenkins remote authentication |

Passphrases travel in protected POST bodies, local interactive prompts or protected file inputs supported by the client. CLI secret export/import uses a separate protected passphrase input channel from binary bundle stdin/stdout. Keep diagnostics on stderr. Preview returns HTTP 200 and a preview ID, redacted item actions, differences and warnings. Successful apply returns HTTP 200 with operation ID and changed items. Protected apply intent returns HTTP 202 with request ID and review state. Use 400 for invalid input, 403 for denied operations, 404 for inaccessible resource IDs, 409 for stale or conflicting state and 413 for size limits. CLI emits corresponding structured statuses on success and exits nonzero for errors. Unchanged items produce no history entries.

## Peer operations

Versioned controller-root promotion endpoint exposes identity discovery, registration/acceptance status, scoped browse, bundle pull and handoff resolution. Trust provisioning requires explicit target verification and source administrator acceptance. Require HTTPS with normal certificate verification, approved addresses and redirect revalidation. Bind signed requests to both peers, link, method, operation, selection/body digest, time and nonce. Validate audience, freshness, nonce uniqueness and active grant before reading scoped data. Scoped responses include only permitted paths and use redacted payloads absent explicit secret-transfer authorization. Authenticate bundle integrity and recipient before accepting it. Peer authentication applies only to dedicated service routes and confers no browser session or general Jenkins privileges.
