# Proposed promotion interfaces

## Target and source actions

Relative to Jenkins root under /promotion/. Use ordinary Jenkins authentication and CSRF protection for browser POSTs. API clients use named users and API tokens over HTTPS. GET is read-only. Hide unavailable actions and enforce the same checks server-side. JSON inputs unless multipart is indicated.

| Method and path | Input and result |
|---|---|
| POST export | item full names and passphrase → streamed application/zip attachment per [bundle contract](bundle.md) |
| POST import | multipart bundle, passphrase, destination full name (empty for root), apply=false → preview, applied summary or open request |
| POST browse | destination, link, optional parent → eligible names and types |
| POST pull | destination, link, selection, apply=false → same results as import |
| POST confirm | previewId, revision, explicit confirmation → applied summary or open request |
| GET requests | visible requests filtered by destination and state |
| POST requests/{id}/refresh | revision → revised linked preview |
| POST requests/{id}/approve | revision and acknowledgement of latest-content scope → applied summary or review conflict |
| GET handoff | registered source identifier and selection → target login if needed, then authorized preview workflow only |
| POST links/test, links/save, protection | folder and link details or protection flag → identity information or policy revision |
| POST trust/accept, trust/revoke | target URL and fingerprint → verified trust record or revocation |

Require Create at submission, browse and pull, plus Administer at root. At application require Create at each affected parent, descriptor-specific rights and Configure for updates. Protected proposals may use Create alone. A different approver must also hold Configure on every protected folder involved. Only folder configurators manage links and protection. Only administrators manage Trusted controllers and settings. Require Item/Read for item history. Scope request visibility to requester and eligible reviewers.

Return 200 with preview ID, revision, rows, totals and warnings or operation ID and applied counts. Return 202 with request ID, state and deadline for protected submission. Return safe code and remediation with 400 invalid input, 401/403 authentication or authorization, 409 stale/conflict, 410 expired, 413 size, 422 load failure or 502 remote failure. Never echo secret inputs. Only verified API-token calls may combine preview and apply. Interactive confirmation binds a server-held preview to its owner and revision.

Jelly actions expose Export bundle, Import bundle, Promote from…, Promote to…, Promotion history and review pages. Show masked side-by-side changes, warning counts, stale state and explicit confirmation. Explain that approval includes later value and secret changes for the same paths and types. Browser handoff carries no token or apply flag. Re-resolve selection on target and use a target-local preview POST.

## Controller channel

Test /instance-identity/ over HTTPS through configured proxy with at most five allowed redirects. Verify the final origin and pin before signed operations. Show both fingerprints and sanitized HTTP status plus at most 2048 bytes of escaped, redacted text for invalid pages. Drop unsafe content. Acceptance verifies the full target key against the administrator's fingerprint.

Expose only POST /promotion/controller/browse and /promotion/controller/pull to controller authentication. Isolate any crumb exemption to these exact verified requests. Sign UTF-8 newline-separated version, method, canonical endpoint path, source and target key fingerprints, UTC epoch seconds, random nonce and SHA-256 hex of exact JSON body using SHA256withRSA. Body includes selection or browse parent. Reject missing signatures, unaccepted keys, skew over 300 seconds, replayed nonces and redirects. Cache nonces across restart through the validity window. Verify source-signed response digest bound to request nonce and status before use. Return JSON names/types or target-wrapped ZIP. Never create a general Jenkins session.

## CLI and audit

Use standard Jenkins CLI authentication and exit conventions. Read passphrases from a protected file or console, never argv values. Stream archive bytes separately from diagnostics.

```text
export-bundle ITEM -passphrase-file FILE > archive.jbundle
import-bundle DEST -passphrase-file FILE [-apply] < archive.jbundle
inspect-bundle ARCHIVE -passphrase-file FILE [-compare OTHER]
list-promotion-requests [-destination DEST]
approve-promotion ID -revision N -accept-latest
```

File arguments refer to client data streamed by CLI transport. For remote CLI use stdin framing or client-side argument handling in cli/src/main/java/hudson/cli/CLI.java, never open client paths on the controller. Immediate application requires verified API-token identity, otherwise use browser confirmation. Inspection requires no item mutation. Provide JSON summaries on stdout and safe errors on stderr. Audit listeners receive operation ID, origin, participants, commit time, counts and masked per-item outcomes.
