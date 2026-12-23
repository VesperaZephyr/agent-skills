# Attribution

The mathtranslation skill is part of a suite for translating and retypesetting
mathematics. Its workflow draws on the public guide:

- MathTranslations, "Guide / 数学翻译指南"
- <https://mathtranslations.org/guide/>
- Accessed 2026-08-22

The repository paraphrases the workflow and adds an original skill structure,
review references, and a deterministic LaTeX audit script. It does not include
a copy of the site's live terminology database.

The MathTranslations template profile was also derived by inspecting the
user-supplied archive `MathTranslations-Template.c9598d4a8d56.zip` on
2026-08-22. Its SHA-256 was
`F74809A3B63F2AE1FD8C7554EF3B43D8AD8C7240969838DB928BD3CF529BF2EF`.
The archive contained `MathTranslations-Template.tex`,
`MathTranslations-Template.pdf`, and `logo.pdf`.

The MathTranslations founder and copyright holder authorized
`MathTranslations-Template.tex` and `logo.pdf` for inclusion and distribution
in this repository under the MIT License. The compiled example PDF is not
included because it is not required by the skill.

The official archive was renamed to `mathtranslations-translation-template.zip`
and re-inspected on 2026-08-23 (SHA-256
`4C2E5AD1C81646B4E8AD53F4B5FD5BAA7D477C749915E32CF52B5EE71F85F12E`). The
updated `assets/mathtranslations-translation-template.tex` derives from that
authorized archive under the same MIT-License authorization, and the earlier
`MathTranslations-Template.*` name refers to previous releases of the same
template.

MathTranslations and its website are not affiliated with or responsible for
this repository.

## Book starter and glossary

`assets/template-v3.3/` contains a MathTranslations (数译) book starter.
The bundled `mathtranslation.cls` identifies itself as version 3.3 dated
2026-11-04. The directory includes the example project, bibliography, graphics
and build script. The archive hashes and permission statement above document
the earlier single-file template and logo only.

The Markdown and JSON files named `math_terminology_glossary_20261223` in
`references/` are a dated Math Translations English–Chinese glossary snapshot
(with matching `references/bibliography_complete_20261223.md`).
The Markdown preface credits `math-translations-terms-full_20261223_working.md`
and documents deduplication, sense disambiguation, 100% foreign-source
completion and published original Chinese textbook references. The 3,064 senses
retain their IDs and source fields in the structured data. Consult the original
publications for quoted passages. The project decisions and exceptions are
separate from this snapshot.

## Shared maintenance

The shared build, project, figure and source-intake utilities are maintained in
mathtranslation. The latex-book-retypeset package carries standalone copies.
The diagram source guide is maintained in latex-array-diagram-audit. These
maintenance assignments do not change the template attribution above.
