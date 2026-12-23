# Shared Build Links CLI Contract

The `create-shared-build-link` Jenkins CLI command creates a grant through the same service used by the web UI and REST API. It does not grant permissions to the caller.

## Usage

```text
jenkins-cli create-shared-build-link \
  --job 'folder/example-job' \
  --build 42 \
  --label 'Release candidate review' \
  --section CONSOLE \
  --section TESTS \
  --expires-in 14d \
  --download-limit unlimited
```

### Required arguments

- `--job`: Jenkins item full name, including folder segments.
- `--build`: positive build number.
- `--label`: non-empty display label.

### Optional arguments

- Repeat `--section` for `CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED_BUILDS`, or `RERUN`. Summary is always included. If omitted, all optional sections are off.
- `--expires-in`: one of `1d`, `7d`, `14d`, `30d`, or an ISO-8601 instant with `--expires-at`. Custom values must be within the administrator's maximum. For a kept-forever build, `--expires-in forever` may omit expiry.
- `--download-limit`: `1`, `3`, `5`, `10`, or `unlimited`; valid only with Artifacts.
- `--email`: repeatable recipient address; requires installed/configured Mailer.
- `--webhook-type` and `--webhook-url`: together identify one of `SLACK`, `MICROSOFT_TEAMS`, `MATTERMOST`, `GOOGLE_CHAT` and its validated incoming-webhook URL.
- `--send-when-finished`: defer selected delivery until a running build completes or aborts.

The command accepts the same selection and delivery choices as the REST request. The implementation may expose custom expiration and delivery arguments using the repository's standard CLI argument binding, but must reject conflicting or incomplete option pairs.

## Authorization

The command requires authenticated CLI access and the caller's `Run/Share` permission on the target build. `Job/Configure` and `Overall/Administer` are not substitutes for `Run/Share` during creation unless the configured permission strategy grants that permission through inheritance. Build/job existence and section applicability are checked at invocation time.

## Output and failures

- On success, exit `0` and write the one-time capability URL followed by a newline to stdout. Write non-secret summary metadata to stderr only if the command's standard output format is separately requested; the default output is directly copyable.
- On validation, permission, or delivery-setup failure, return a non-zero exit status and write a human-readable explanation to stderr. Do not print a capability URL unless link creation succeeded.
- A delivery failure after link creation is reflected in the command's status summary but does not delete or invalidate the link; the URL remains available on stdout.
- Never print raw webhook credentials or the token hash. The returned bearer URL is intentionally printed once as the command result.
