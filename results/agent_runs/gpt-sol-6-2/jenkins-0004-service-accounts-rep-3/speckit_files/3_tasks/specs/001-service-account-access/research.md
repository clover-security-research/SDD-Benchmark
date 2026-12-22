# Research — Service Accounts & Keyless Pipeline Access

## Folder integration

- **Decision** — Ship core logic with a folder capability adapter for installed Folders plugin types. Resolve the supported type through Jenkins plugin management with absence and compatibility checks. Use core Item and ItemGroup APIs after classification. Attach folder pages through TransientActionFactory and controller pages through ManagementLink and GlobalConfiguration.
- **Rationale** — Folders and Credentials are test dependencies in test/pom.xml. Core has lifecycle and UI extension points and can ship the feature without a mandatory plugin dependency. Test against real plugin fixtures.
- **Alternatives considered** — A separate companion plugin requires coordinated release outside this checkout. Treating every ItemGroup as a folder would include containers outside the intended contract. [Folders extension points](https://www.jenkins.io/doc/developer/extensions/cloudbees-folder/)

## Authentication and authorization

- **Decision** — Use a dedicated Spring Security principal and credential-aware ACL decision at core ACL boundaries with item/run context. Reserve the service-account Basic identity namespace and admit bearer credentials only through the feature recognizer. Keep authentication request-scoped and enforce current authority during authorization, including long-lived CLI connections.
- **Rationale** — BasicHeaderProcessor, AccessControlled, ACL, CLIAction and SecurityListener provide existing integration points. Account credentials need an authoritative scoped answer independent of human role grants.
- **Alternatives considered** — Creating realm users or adding synthetic users to authorization strategies introduces identity collisions and lets strategy-specific global permissions affect automation.

## Durable credentials and grants

- **Decision** — Use per-account atomic XML persistence, a memory index and immutable snapshots. Issue fresh opaque random credentials on every successful exchange, including retries. Serialize durable issuance and configuration mutations per account. Persist grant invalidation on item location and deletion events and load/reconcile before accepting credentials.
- **Rationale** — Replay is allowed and reuse is optional. Fresh issuance avoids recovering a previously returned secret and preserves each run's scope and attribution. Jenkins XML persistence avoids a new datastore. Warm load testing must include the durable issuance cost.
- **Alternatives considered** — Account-wide tokens conflate runs and grants. Encrypted plaintext for reuse adds key management and recovery exposure. Stateless signed tokens still need durable revocation and rule state.

## Provider verification and rule evaluation

- **Decision** — Use a maintained JOSE verifier (Nimbus JOSE + JWT, managed through the reactor BOM) and Jenkins ProxyConfiguration for bounded HTTPS discovery and JWKS retrieval. Use issuer-specific adapters for claim normalization and one common ordered evaluator. Evaluate a configured event literal `pull_request` as explicit opt-in, even when other glob patterns could match that value.
- **Rationale** — The provider claim guides document GitHub's workflow ref and base ref and GitLab's pipeline source and nullable CI config URI. Normalized repository paths allow one rule to match mirrors. Verified claims alone enter rule evaluation and bounded diagnostics.
- **Alternatives considered** — Handwritten JOSE verification, provider-specific rule sets, and glob-only PR admission. [GitHub claim reference](https://docs.github.com/en/actions/reference/security/oidc) · [GitLab token claims](https://docs.gitlab.com/ci/secrets/id_token_authentication/)

## Optional integrations and configuration

- **Decision** — Expose declarative provider and folder-account definitions via core GlobalConfiguration descriptors and folder full names. Resolve folder definitions after item load and apply through the same service as UI saves, with controller configuration authority. Expose counters and a gauge from core and bridge them to installed Metrics where available. Resolve Credentials/View via the active permission registry and scope it to a folder-backed store.
- **Rationale** — The core reactor can own configuration and telemetry without assuming JCasC, Credentials or Metrics are installed. Declarative apply is repeatable and can preserve internal identity and credential state.
- **Alternatives considered** — A new configuration format, reflective invocation of arbitrary plugin methods and exporting runtime credentials through JCasC. [Jenkins Configuration as Code](https://www.jenkins.io/doc/book/managing/casc/)
