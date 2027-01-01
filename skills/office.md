# Office Automation Skill (Excel, Word, PowerPoint, PDF, CSV)
- Use `read_excel` / `write_excel` for `.xlsx`, `read_word` / `write_word` for `.docx`, `read_pptx` / `write_pptx` for `.pptx`, `read_pdf` / `write_pdf` for `.pdf`, and `read_csv` / `write_csv` for `.csv`.
- For Uzbek business documents (shartnoma, hisobot, ariza, jadval), use proper Uzbek formal terminology, clean headings (`#`, `##`), and structured tables.
- When editing an existing Office file, read it first so you don't accidentally overwrite important sheets/paragraphs.
- For Excel, support formulas (e.g. `=SUM(B2:B10)`) via `cells` or `rows` and clear column headers.
