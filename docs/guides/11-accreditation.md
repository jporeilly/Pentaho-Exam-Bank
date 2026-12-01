# Accreditation: Issuing One by Hand

Every course awards a **course accreditation**. The Content Manager issues the
PDF to a learner the moment they pass the exam. The **Accreditation** screen
(under *Learners*) issues the same document by hand, for someone who completed
a course outside the app.

## Issuing one

1. Pick the **Course**. The list holds every course whose `course.json` has a
   `completionCertificate` block, shown by the title the accreditation prints.
2. Enter the **Recipient name** exactly as it should be printed.
3. Optionally enter an **Organisation**; it is printed under the name.
4. Set the **Issue date**. The expiry is worked out from the course's
   `validYears` (two years when the course does not say).
5. Check the preview, then press **Download PDF**.

## What is printed

The wording, the topic list, the capstone line, the watermark and the signatory
all come from the course's `course.json` as it stands when you issue. Change the
signatory in the Content Manager and the next accreditation issued here carries
the new name.

No email and no score are printed. The reference at the foot starts with `M-`,
which marks it as issued by hand: it will not be found in the results sheet. The
same recipient, course and date always give the same reference.

## Why it matches the learner's PDF

The preview and the PDF are drawn by the Content Manager's own accreditation
code, copied into this app unchanged (`frontend/src/vendor/pcm`). A test fails if
the copy and the Content Manager's code ever differ.
