# Compliance audit validation

This is a development build. The feature stays off by default. An unchecked task means some part of its implementation or validation remains open.

| Gate | Observations | Remaining evidence |
| --- | --- | --- |
| SC-001 | The SQLite transaction test rolled back a failed allocation. The HTTP integration test observed 404 while off, 503 with no witness and successful reads with authenticated TLS. | Full privileged-operation reconciliation, including external publication, denial and rollback across all actors, remains open. |
| SC-002 | Masked canaries, scope-bound cursor rejection, TLS certificate rejection, empty HEAD, POST authentication, 307 refusal and 429 retry passed focused tests. | No complete review of every diagnostic, receiver, retry and legacy surface. |
| SC-003 | One SQLite benchmark exported 100,000 seeded rows in 500-row pages with intersecting filters and tied times in 50.513 seconds. | This measures automated query and projection only. No human investigators were available. |
| SC-004 | A local TLS receiver accepted 10,000 distinct seeded IDs in 4.839 seconds in one benchmark run. This excludes seeding, witness and background scheduling costs. Expired lease and retry tests preserved IDs. | The live two-destination outage and recovery gate has not been demonstrated. |
| SC-005 | A controlled clock advanced two years. Two cleanup passes preserved held records, then produced authorized expiry after confirmed release. Modified payload and truncated state were flagged. | Full concurrency and tamper matrix remains open. |

The route test ran against SQLite, PostgreSQL 17 with MinIO and MySQL 8.4 with native AIO disabled and the database issue indexer. SQL Server and upgrade coverage remain open. The route checks do not establish full migration portability.

Disabled navigation passed in Chromium, Firefox and WebKit. With a disposable HTTPS witness, all six investigation and preservation scenarios passed across Chromium, Firefox and WebKit in 21.4 seconds. The expanded SQLite route test also checked owner access, denial and isolation across org3 and org17. A controlled TLS syslog receiver confirmed matching receipts, retried mismatches and left ordinary writes unconfirmed.

## Reproduction

Run the commands in quickstart.md. For the synthetic workloads use the following from the repository root.

```sh
go test -run '^$' -bench '^BenchmarkCompliance(Snapshot|Delivery)$' -benchtime=1x ./services/audit/
```

The final build, Go lint and audit unit tests passed. The SQLite route test exercised a destination update, probe, disable and restore, including credential masking in the response, history and health. A busy worker now probes before leasing another batch. The capture test distinguishes a credential ID from its owner's ID for holds.

The full SQLite run reported failures in TestAPIGetRawFileOrLFS, TestGitGeneral and TestGitLFSSSH before Git LFS was available on its path. TestGPGGit also failed importing the test key with exit status 2. This run does not establish a passing integration suite.
