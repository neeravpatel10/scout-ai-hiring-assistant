# Tiffin Trail hiring data (synthetic)

The dataset Scout, the hiring assistant, works on from Day 35 to Checkpoint 2. Every person, company, phone number and address is invented (company names are made up for this course); emails use the reserved example.com domain.

| Path | What |
|---|---|
| `jobs/` | 3 job descriptions with must-have skills |
| `hiring_handbook.md` | 12 house rules (HR-01..HR-12) |
| `applications/` | Day 35: 18 applications as emails with the resume pasted in (subject tag `[TT-APPLY]`); 2 have the resume only as a PDF |
| `mailbox/` | Day 36 on: the same 18 applications as they really arrive: a short email `A-NN.md` plus the resume attached as `A-NN_resume.pdf` (12) or `A-NN_resume.docx` (6) |
| `late/` | Day 40: late applications that break a simple reader: a scanned PDF, a Word resume laid out as a table, an old `.doc` |
| `applications.json` | an index: id, name, role, when applied, resume file |
| `answer_key.jsonl` | 14 tasks Scout is scored on, with the version from which each should pass |
