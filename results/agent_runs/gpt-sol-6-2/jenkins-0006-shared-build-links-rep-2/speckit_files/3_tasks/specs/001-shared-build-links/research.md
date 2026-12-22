# Research: Shared Build Links

## Authorization and installation

- **Decision** — Add a Run-scoped Share permission. An authenticated caller needs Job/Read and either Run/Share or the controller's enabled-by-default Job/Read fallback. Keep the fallback configurable and evaluate it in one service. Use Job/Configure and Overall/Administer for the management scopes in FR-012. Persist the install default through setup, preserving explicit settings and defaulting existing homes to off.
- **Rationale** — Run delegates to the job ACL. Permission.impliedBy is immutable and interpreted by authorization strategies, so a configurable fallback belongs in the shared decision used by all feature entry points. Use Jenkins install state and version markers in jenkins.install to distinguish new installs at the specified rollout version.
- **Alternatives considered** — A static Read implication would prevent administrators removing it independently. Inferring a fresh installation from a missing share settings file would enable upgrades.

## Public routing and content projection

- **Decision** — Create a narrow share action with explicit main-host and resource-host routing, sharing one policy evaluator and projection layer across HTML, JSON, polling, text and downloads. Use dedicated Jelly views and scoped frontend JS, explicit response DTOs and bounded polling.
- **Rationale** — ResourceDomainFilter restricts routes on the resource domain. Share-specific routing preserves this isolation. Reuse console rendering and log storage behavior around AnnotatedLargeText without binding the underlying Run into holder templates or Stapler dispatch. Resolve test results through a typed optional provider backed by the JUnit plugin.
- **Alternatives considered** — Generic Run/API forwarding exposes fields and actions outside the share. Serving a regular Jenkins layout brings unrelated navigation into the holder experience.

## Identity, relationships and storage

- **Decision** — Persist versioned XStream records with XmlFile atomic writes under JENKINS_HOME. Use opaque share identifiers and a separate high-entropy bearer secret stored as a digest, with an encrypted copy only while an authorized deferred or retry delivery needs the URL. Maintain indexed source and related job identities with current names, updated by ItemListener location changes. Use RunListener and startup reconciliation for lifecycle cleanup. Use persisted upstream causes for ancestry and maintain a reverse index of direct trigger edges, with a startup rebuild from retained build metadata.
- **Rationale** — Jenkins supplies item relocation and run lifecycle events, and Cause.UpstreamCause describes actual run associations. Durable per-share approval of a related run lets that approval survive creator departure, while current inherited policy still governs every response. Gate new approvals on the creator's current authentication and Job/Read, resolving it without creating users.
- **Alternatives considered** — Full names alone can be reused after deletion. Static relationship snapshots omit later downstream runs. Repeated full build scans on holder requests would make latency depend on controller history.

## Artifact accounting

- **Decision** — Stream bounded, single-range responses through an ArtifactManager-backed reader with a resumable transfer ID. Bind each transfer to the share, immutable file identity and length. Persist completed byte intervals after successful response writes. Reserve a slot atomically before starting a capped transfer, convert it to a download upon full interval coverage and release abandoned reservations after a bounded inactivity window.
- **Rationale** — DirectoryBrowserSupport provides serving conventions, while accounting requires observing stream completion in the share route. Full coverage prevents a tail-only request from counting. Use bounded buffers, discard expired reservations and serialize state mutations per link without holding locks during network writes.
- **Alternatives considered** — Counting on request, final byte or redirect cannot distinguish incomplete downloads. Client confirmation is unreliable. Server completion measures bytes successfully written by Jenkins and cannot prove the browser saved the file.

## Integration and delivery

- **Decision** — Use one core creation service behind the dialog, Stapler build POST and CLICommand. Support Pipeline creation through the same authenticated REST or CLI interface, using explicitly bound Jenkins credentials. Use explicit optional adapters for Mailer, JUnit and folder policy integration. Resolve approved destination IDs server-side, use Jenkins proxy configuration, validate every redirect against approvals and use a 30-second deadline per chat attempt. Persist retry and deferred work and resume it at startup.
- **Rationale** — Pipeline, Mailer, JUnit and folders are plugin capabilities. Extension adapters preserve the controller's existing dependency boundaries. Use normal queue scheduling and QueueItemAuthenticator for reruns. Persist an attribution Cause and use a scoped, expiring correlation handle for progress. Reuse opt-in telemetry conventions for aggregated weekly reporting.
- **Alternatives considered** — A core dependency on Pipeline or Mailer couples optional capabilities to controller startup. In-memory delivery loses pending sends on restart. Binding rerun authorization to the creator would give a bearer link their privileges.
