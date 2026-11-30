# Email to Bocconi Library (send from your Bocconi address)

**To:** infobiblio@unibocconi.it  
**CC:** barbara.rindi@unibocconi.it  
**Subject:** WRDS request — Millisecond TAQ 2026 (course 21048)

Fill the two placeholders, then send. Do not commit credentials or WRDS extracts.

---

Dear Library colleagues,

I am Alejo Cagliolo, exchange student at Bocconi University (Purdue University), student ID: **[STUDENT ID]**.

I am writing an individual research essay for course **21048 Market Structure and Information-Based Models** (Professor Barbara Rindi), academic year 2026–2027, deadline **16 December 2026**.

My WRDS account can already use CRSP (through 31 December 2025), SEC MIDAS, and the TAQ *sample* products (`taqsamp_all`, `taqmsamp_all`). It does **not** subscribe to:

- `taqm_2026` (NYSE Millisecond TAQ 2026)
- `taqm_common` (Daily TAQ base product)
- earlier `taqm_*` / monthly TAQ years
- a usable WRDS Intraday Indicators query (the form states the institution does not have access; it requires `taqm_common`)

For the essay I need either:

1. Access to **`taqm_2026` and `taqm_common`** for **3 August 2026 – 30 September 2026**, or  
2. If a full subscription is not possible, a **one-off staff extract** of NBBO / midpoint fields for a listed set of U.S. equity tickers over that window (I can provide the ticker list).

Purpose: estimate the opportunity cost of non-execution (\(C_n\)) after unfilled executable limit orders, to complement public SEC Rule 605 detailed files from IEX, NYSE, and ARCA. SEC MIDAS on WRDS cannot substitute because it has no NBBO midpoints.

Could you please confirm whether this access (or extract) is possible, and reply by **early December** if feasible given the 16 December deadline?

Thank you very much for your help.

Best regards,  
Alejo Cagliolo  
Purdue University / Exchange student, Bocconi University  
**[Bocconi email]**  
Student ID: **[STUDENT ID]**  
Course: 21048 — Professor Barbara Rindi

---

## After they approve

1. Re-run `python -m src.wrds_confirm_2026` (or the probe) and check for `taqm_2026`.
2. Prefer Intraday Indicators daily NBBO/midpoint fields if that unlocks first; otherwise pull Millisecond TAQ NBBO for Aug–Sep only.
3. Estimate \(C_n \approx E[m_{t+h} - m_t \mid \text{no fill}]\), signed by order side; keep it out of the public repo.
4. If the library says no, ask Professor Rindi whether a faculty account can run a small extract.
