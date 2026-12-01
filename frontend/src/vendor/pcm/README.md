# Vendored from the Pentaho Content Manager

The Accreditation pane draws a course accreditation with the Content Manager's
own code, so a hand-issued one is the same document a learner downloads on
passing.

| File here | Source in Pentaho-Content-Manager | Copy |
|---|---|---|
| `components/certificate.ts` | `src/components/certificate.ts` | verbatim |
| `components/credential.ts` | `src/components/credential.ts` | verbatim |
| `content/types.ts` | `src/content/types.ts` | the three types certificate.ts imports, hand-kept |

Vendored rather than imported across repositories: the installer and CI
build this front end without a Content Manager checkout beside it.

**Drift is a test failure.** `src/vendorDrift.test.ts` compares the two
verbatim files with the Content Manager checkout (`PCM_REPO`, else the sibling
`../Pentaho-Content-Manager`) and fails when they differ. Without a checkout it
skips. To refresh, copy the two files across from the Content Manager's
`main`, then run the tests:

```powershell
git -C ..\Pentaho-Content-Manager show origin/main:src/components/certificate.ts > frontend\src\vendor\pcm\components\certificate.ts
```

(and the same for `credential.ts`). If certificate.ts starts importing more of
`types.ts`, add those types to `content/types.ts`; `tsc` says which.
