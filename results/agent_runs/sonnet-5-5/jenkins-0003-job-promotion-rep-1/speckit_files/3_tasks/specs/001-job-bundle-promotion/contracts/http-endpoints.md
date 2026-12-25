# Contract: HTTP endpoints

All state-changing calls are POST, require the crumb (except where stated) and the stated permission. Passphrases are accepted in the request body only (D7). Dynamic URLs below are relative to an item or folder URL unless they begin with `/`.

## Item/folder UI & API (authenticated user)
| Method & URL | Permission | Purpose |
|---|---|---|
| `GET <item>/exportBundle` | `Item/ExtendedRead` | Export form; states if secrets will be omitted / bundle incomplete |
| `POST <item>/exportBundle/download` (`passphrase`, `confirm`) | `Item/ExtendedRead` (+ Configure per item for secrets) | Streams `.jbundle` (`Content-Disposition`) |
| `GET <folder>/importBundle` | `Item/Create` on folder (admin on root) | Upload form / source chooser |
| `POST <folder>/importBundle/upload` (multipart `file`, `passphrase`) | as above | Validates, stages, redirects to preview |
| `POST <folder>/importBundle/upload?apply=true` | as above + token auth OK | Scripted preview+apply; JSON result `{status: applied|requestCreated|rejected, items:[{path,outcome}], requestId?}`; never applies into protected folders |
| `GET <folder>/promotion/preview/<stagedId>` | owner of staged bundle | Preview rows, diffs, warnings |
| `POST <folder>/promotion/preview/<stagedId>/apply` | Item/Create or Configure per row, crumb required | Applies, or creates a request when protected |
| `POST <folder>/promotion/preview/<stagedId>/discard` | owner | Deletes staging |
| `GET <folder>/promoteFrom` / `GET .../tree?source=<name>&path=` / `POST .../pull` | `Item/Create` | Source chooser, scoped tree, pull→stage→preview |
| `GET/POST <folder>/promotion/sources/*` (add, edit, test, remove) | `Item/Configure` | Source link management (FR-015/016) |
| `POST <folder>/promotion/protect` (`enabled`) | `Item/Configure` | Toggle protected flag |
| `GET <item>/promotion-history` | `Item/Read` | History list and entry view |
| `GET <item>/promoteTo` / `POST <item>/promoteTo/send` | `Item/ExtendedRead` | Source-side form; posts browser to target handoff |

## Requests
| `GET /promotion-requests` | any user (filtered to visible: requester, or Configure on protected folder) | List |
| `GET /promotion-requests/<id>` | requester/approvers | Preview, state, history |
| `POST /promotion-requests/<id>/approve` (`revision`) | `Item/Configure` on protected folder, not requester | Approve+apply |
| `POST /promotion-requests/<id>/refresh` | requester; linked origin only | Re-pull, new revision |
| `POST /promotion-requests/<id>/cancel` | requester or approver | Terminal `FAILED`("cancelled") |

## Handoff (target side)
`POST <folder>/promotion/handoff` — multipart `bundle` (+ optional `origin` text). **Crumb-excluded** (`CrumbExclusion`) because it is cross-site by design. Requires an authenticated session with `Item/Create` on `<folder>`; otherwise stores a holding token and redirects to login. Effects: staging only; response `302` to `preview/<stagedId>`. Never applies. Preview labels it "Browser handoff — origin unverified".

## Source-side pull API (controller-to-controller; no user session)
Defined in [pull-protocol.md](pull-protocol.md): `POST /promotion-pull/tree`, `POST /promotion-pull/bundle`, crumb-excluded, authenticated by signed token only; all failures return an identical generic response.

## Administrator
| `GET/POST /manage/trusted-controllers` | `Jenkins/Administer` | Show this controller's fingerprint, accept (paste fingerprint + public key + scopes), edit scopes, revoke |
| `GET /manage/promotion-metrics` (+ `/api/json`) | `Jenkins/Administer` | Counters |
| System configuration section "Promotion" | `Jenkins/Administer` | Max size, retention, expiry |

Common errors: `400` malformed bundle (message names the check that failed), `403` missing permission (no partial effect), `413` bundle above limit (limit stated), `422` wrong passphrase/missing preview prerequisites.
