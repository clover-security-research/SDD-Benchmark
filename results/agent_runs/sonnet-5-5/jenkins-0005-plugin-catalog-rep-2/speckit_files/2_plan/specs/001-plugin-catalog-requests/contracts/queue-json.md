# Queue machine-readable contract

`GET /plugin-catalog/queue/api/json` (also `xml`), Overall/Read. Returns:

```json
{"_class":"jenkins.plugincatalog.InstallQueue","entries":[{
  "id":42,"plugin":"git","action":"UPGRADE","version":"5.7.0-nw3",
  "site":"northwind-internal","downloadUrl":"https://repo.example/git.hpi?token=****",
  "sha256":"<hex>","queuedBy":"alice","request":17,
  "status":"INSTALLED","queuedAt":"ISO-8601","startedAt":"ISO-8601","finishedAt":"ISO-8601",
  "reason":null,"advisoryUrl":null}]}
```

Rules: tokens and userinfo are always redacted (FR-012, SC-011); `status` ∈ QUEUED, RUNNING, INSTALLED, FAILED, SKIPPED_SECURITY_WARNING, AWAITING_SOURCE_CONFIRMATION, CANCELLED; supports Stapler `tree`/`depth`.

# Request export

`GET /plugin-catalog/request/<id>/export` → `{requester, justification, approvals:[{user,time}], comments, history:[{user,time,type,details}], outcome}`.
