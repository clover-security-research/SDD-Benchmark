# Research decisions

## Document configuration and publication

**Decision.** Store only versioned config in a shared block. Resolve results on the server using the actual document or revision and validated binding. Add a versioned Outline Markdown marker paired with the static table and consume the pair as one node during supported re-import.

**Rationale.** Document and Yjs history already carry block attributes. The same renderer can consume a context-specific static projection for exports without persisting fetched data in a collaborative transaction. Bindings preserve same-workspace copies and distinguish portable references from credential authority.

**Alternatives considered.** Inline result rows increase document churn and can leak personalized data. A separate editable definition loses historical configurations.

## Fetching and reuse

**Decision.** Use GET-only source adapters with one shared deadline. Prefer HTTP Link rel=next, then JSON next, then links.next. Resolve against the last validated URL. Reject repeated destinations and unsafe continuations as explicit failures. Use the existing CSV dependency and a literal JSON key path. Cache the bounded parsed rows by canonical request, parser/row selector, workspace and access generation. Apply display projections separately, so equivalent reads with different display columns can share a fetch.

**Rationale.** PostgreSQL preserves saved success across worker restarts and source failures. A bounded Redis lease and fenced database publication coordinate web and worker processes, while validated results remain available in one indexed batch read. Scope freshness to the shortest applicable automatic interval, excluding manual-only bindings from scheduling.

**Alternatives considered.** Redis-only storage loses results on eviction. Per-block polling duplicates source traffic. Combining all audiences under the same URL key risks disclosure.

## Destination and diagnostic policy

**Decision.** Use a feature-scoped outbound policy with a public-only default for editor URLs and explicit operator approval for private connection destinations. Validate each resolved destination and bind the validated address to the connection. Keep the configured origin fixed for authentication and reader forwarding. Stream under the byte cap and disable implicit redirect following. Sanitize structured metadata and synthesize cURL from the sanitized representation. Omit excerpts when data or reflected secrets cannot be proven safe.

**Rationale.** The same validation covers test, preview and refresh without altering unrelated Outline networking. A sanitized diagnostic is sufficient for editors to repair typical source errors.

**Alternatives considered.** A broad private-address override affects unrelated features. Capturing raw upstream requests or bodies would retain secrets.

## Sheets consent and offboarding

**Decision.** Use separate Google OAuth consent with encrypted offline grant storage per workspace/member. Request the read-only Sheets scope and use the fixed Sheets values endpoint with a validated spreadsheet ID and range. First row supplies headers. Record replacement consent per proposed table and config revision before the admin applies it.

**Rationale.** The designated member remains the access principal when another editor edits the range. A grant generation and bound publication state allow immediate credential cutoff and a limited saved-result grace period. [Google Sheets values.get](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets.values/get)

**Alternatives considered.** Login tokens mix authentication and data access. A shared service account removes member-specific access and consent.

## Repository integration

**Decision.** Follow `plugins/linear/server/api/linear.ts` for integration callback structure and `server/models/decorators/Encrypted.ts` for secret storage. Reuse request filtering primitives from `server/utils/requestFilteringAgent` with credential-safe logging. Require equivalent destination enforcement for proxy egress. Add minute dispatch to the self-hosted and cloud cron entry points so the five-minute interval is achievable.

**Rationale.** The generic fetch logger can emit raw URLs and headers. The current cron cadence serves hourly and daily jobs. Both differences call for feature-scoped integration.

**Alternatives considered.** Reusing generic logging or hourly scheduling would break security or freshness requirements.

## Export capability

**Decision.** Resolve static projections centrally and connect HTML, Markdown and PDF-capable rendering to that resolver. Preserve the existing edition gate on PDF.

**Rationale.** The checkout's `documents.export` route raises `IncorrectEditionError` for PDF. PDF end-to-end acceptance requires a PDF-capable edition and its renderer.

**Alternatives considered.** Introducing a new PDF engine would expand scope and change the existing edition boundary.
