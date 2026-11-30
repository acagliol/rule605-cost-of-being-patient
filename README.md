# The Cost of Being Patient

Execution quality and non-execution risk under the revised SEC Rule 605.  
Individual research essay — Bocconi course **21048**, Professor Barbara Rindi, AY 2026–2027.  
**Deadline: 16 December 2026.**

## Hand in this file

**`paper/essay.pdf`** (source: `paper/essay.tex`)

Compile from `paper/`:

```bash
pdflatex -interaction=nonstopmode essay.tex
pdflatex -interaction=nonstopmode essay.tex
```

## Project layout

| Path | Role |
|---|---|
| `paper/essay.pdf` | **Submission** |
| `paper/essay.tex` | LaTeX source |
| `paper/appendix_derivations.md` | Algebra notes (also in PDF appendix) |
| `RESEARCH_PLAN.md` | Approved question and design |
| `AGENTS.md` | Hard constraints for later sessions |
| `docs/` | Audits, research log, library email draft |
| `results/tables/` | CSV outputs |
| `results/figures/` | Figures embedded in the PDF |
| `src/` | Download, clean, estimate, robustness |
| `data/raw/` | Public Rule 605 zips (**gitignored**) |
| `data/processed/` | Clean panel (**gitignored**) |
| `data/wrds/` | WRDS extracts (**gitignored**) |
| `reading/` | Reading pack (paper copies + index) |
| `queries/` | WRDS SQL templates |

Course PDFs stay **outside** this folder (`../` and `../reading_course_sets/`).

## Sample (do not change without logging)

- IEX + NYSE + **Arca** detailed Rule 605, **August–September 2026**
- Exclude July (legacy) and the misposted “October” IEX zip
- EDGA revised files unavailable
- \(C_n\) stated (no 2026 TAQ on Bocconi WRDS)
- Lagged CRSP as of 2025-12-31 for robustness only

## Reproduce (public files)

```bash
python -m pip install -r requirements.txt
python -m src.download_iex             # or place Aug/Sep zips under data/raw/
python -m src.preprocess
python -m src.empirical
python -m src.decision_by_quintile
python -m src.cross_exchange
python -m src.arca_breakeven
python -m src.crsp_robustness          # needs data/wrds/ from WRDS pull
python -m src.v3_polish
python -m src.v4_polish
python -m src.v5_polish                # field recon, critical Cn, frac-logit
python -m pytest tests/test_execution_model.py -q
```

Exact reconciliation integers: `results/tables/field_reconciliation_nmlo.csv`.  
WRDS credentials and extracts never go in git. Library request draft: `docs/library_email_draft.md`.
