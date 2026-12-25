; The Kilnmark edition's words for the setup wizard, then the hooks
; every edition shares.
;
; tauri.kilnmark.conf.json names this file as its installerHooks, so
; installer.nsi includes it near its top. hooks.nsh gives each
; PEB_EDITION_* name the default edition's value when nothing has
; defined it; define here every such name whose default would name
; another product. See docs/EDITIONS.md.
;
; ${__FILEDIR__}, not a bare name: !include resolves against the
; COMPILED script, which Tauri copies into its target tree, and
; hooks.nsh is not copied with it.
;
; ASCII only - NSIS reads this in the system codepage.

; Where the Kilnmark Content Editor's Questions button looks for a bank
; (its api/edition.py, exam_bank_key).
!define PEB_EDITION_REGKEY "SOFTWARE\Kilnmark\ExamBank"
!define PEB_EDITION_REGROOT "SOFTWARE\Kilnmark"

; This edition installs for one person or for everyone (installMode
; "both"), so the key goes in the hive of the install that was chosen:
; SHCTX is HKCU for a per-user install and HKLM for an all-users one.
; A per-user install cannot write HKLM, and the editor reads both.
!define PEB_EDITION_HIVE SHCTX

!define PEB_EDITION_ID "com.kilnmark.exam-bank"

; No search for a Content Manager checkout. This edition's courses are
; not kept in the manager's own folder; its editor says where they are
; when it opens the bank, and Settings has the field.
!define PEB_EDITION_NO_COURSE_SEARCH

!include "${__FILEDIR__}\hooks.nsh"
