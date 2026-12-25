# Contract: Device pairing

`POST /ocs/v2.php/apps/service_accounts/api/v1/pair` — no session, `OCS-APIRequest: true`.

Request: `{ "account": "warehouse-scanners", "code": "123456", "deviceName": "Copier 3rd floor" }`

Success 200: `{ "token": "<secret>", "loginName": "warehouse-scanners", "tokenId": 42, "expires": 1790000000 }`

Failure: always the same body and status (`403`, `"Pairing failed"`) for unknown account, wrong/used-up/expired code. `429` once the per-account limit (30 / 10 min) is exceeded. Wrong guesses increment the code's counter; the fifth uses the code up and notifies managers. Not throttled by client IP. Requirements: FR-016 to FR-020, US3.
