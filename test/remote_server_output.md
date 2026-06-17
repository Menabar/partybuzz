# Remote-Server — API & DRM Test Report

**Date:** 2026-06-10 17:44:43
**Elapsed:** 9.72s

---

## Layer 1

### Game registry loads manifests [PASS]

Loaded 8 games, lookup works

### Game packager creates valid ZIP [PASS]

ZIP has 17 files, manifest present, screens=True

### Auth: password hashing & tokens [PASS]

Hash/verify and token encode/decode work

## Layer 2

### User registration [PASS]

Register returns token, duplicate email rejected (400)

### User login [PASS]

Valid login returns token, bad password and unknown user both 401

### GET /users/me [PASS]

Returns user profile, 401 without token

### POST /users/refresh [PASS]

Returns fresh token for same user, 401 without token

### Game catalog (public) [PASS]

8 games listed, detail works, 404 for unknown

### Purchase flow [PASS]

Purchase works, duplicate rejected (400), nonexistent (404), /me/games correct

### Game download (auth + ownership) [PASS]

403 without purchase, 200 after purchase, valid ZIP, 401 without auth

## Layer 3

### Acquire and release session lease [PASS]

Session d6ace241... acquired and released

### Concurrent session limit [PASS]

Second session rejected (409), works again after release

### Session requires ownership [PASS]

403 when game not purchased

### Heartbeat extends session [PASS]

Heartbeat returns ok, unknown session_id returns 404

### Stale session auto-cleanup [PASS]

Stale session (10min no heartbeat) cleaned up, new session allowed

### Different users can have concurrent sessions [PASS]

Two different users each have active sessions simultaneously

---

## Summary

| Layer | Test | Status | Notes |
|-------|------|--------|-------|
| Layer 1 | Game registry loads manifests | PASS | Loaded 8 games, lookup works |
| Layer 1 | Game packager creates valid ZIP | PASS | ZIP has 17 files, manifest present, screens=True |
| Layer 1 | Auth: password hashing & tokens | PASS | Hash/verify and token encode/decode work |
| Layer 2 | User registration | PASS | Register returns token, duplicate email rejected (400) |
| Layer 2 | User login | PASS | Valid login returns token, bad password and unknown user both 401 |
| Layer 2 | GET /users/me | PASS | Returns user profile, 401 without token |
| Layer 2 | POST /users/refresh | PASS | Returns fresh token for same user, 401 without token |
| Layer 2 | Game catalog (public) | PASS | 8 games listed, detail works, 404 for unknown |
| Layer 2 | Purchase flow | PASS | Purchase works, duplicate rejected (400), nonexistent (404), /me/games correct |
| Layer 2 | Game download (auth + ownership) | PASS | 403 without purchase, 200 after purchase, valid ZIP, 401 without auth |
| Layer 3 | Acquire and release session lease | PASS | Session d6ace241... acquired and released |
| Layer 3 | Concurrent session limit | PASS | Second session rejected (409), works again after release |
| Layer 3 | Session requires ownership | PASS | 403 when game not purchased |
| Layer 3 | Heartbeat extends session | PASS | Heartbeat returns ok, unknown session_id returns 404 |
| Layer 3 | Stale session auto-cleanup | PASS | Stale session (10min no heartbeat) cleaned up, new session allowed |
| Layer 3 | Different users can have concurrent sessions | PASS | Two different users each have active sessions simultaneously |

**Totals:** 16 passed, 0 failed