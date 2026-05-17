# TЗ Compliance Checklist — inVision U Screening Prototype

## Core mandatory requirements

### 1) Telegram bot for initial candidate contact
Status: **Done**
- `app/bot.py`
- Multilingual flow (RU/EN/KK)
- Consent before collection
- Structured + text intake
- Strong field validation

### 2) Web interface / dashboard for committee
Status: **Done**
- `app/main.py`
- `app/templates/index.html`
- `app/templates/candidate.html`
- `app/templates/validation.html`

### 3) Scoring / ranking engine
Status: **Done**
- `app/scoring.py`
- Produces score, recommendation, explanation, baseline comparison

### 4) Explainability
Status: **Done**
- Dimension scores
- Top strengths
- Cautions
- Baseline vs hybrid delta
- AI-risk reasons
- Fairness/excluded-feature note

### 5) Human-in-the-loop
Status: **Done**
- Final decision remains with committee
- Reviewer controls in candidate page
- Manual override supported

### 6) Reduction of mechanical manual work
Status: **Done**
- Bot intake
- Auto scoring
- Ranking
- Shortlist CSV export
- Validation page

## Hard restrictions / notes from TЗ

### A) No autonomous admission decisions
Status: **Compliant**
- Recommendation only
- Manual override + reviewer workflow
- README and UI explicitly state committee keeps final decision

### B) No demographic / racial / socioeconomic scoring
Status: **Compliant**
Excluded from scoring:
- full_name
- email
- preferred_language
- country
- country_code
- city
- city_code
- school
- school_type
- age

### C) No invasive scraping / social media monitoring
Status: **Compliant**
- Not implemented

### D) Consent required
Status: **Compliant**
- Telegram bot asks consent before continuing
- API / form reject candidate storage without consent

## Judging-criteria support

### Problem/value
Status: **Covered**
- README positioning
- Human-in-the-loop dashboard flow

### Data & candidate profile
Status: **Covered**
- Structured fields + essays + challenge story + community problem + skills
- Completeness checks

### Baseline and improvements
Status: **Covered**
- Manual baseline implemented
- Validation report compares hybrid vs baseline

### Model and validation
Status: **Covered for MVP / synthetic only**
- `app/validation.py`
- Synthetic cases
- Expected-band checks
- Excluded-field invariance check

### Fairness & explainability
Status: **Covered**
- Explicit excluded features
- Invariance check proves excluded fields do not change score

### Demo & UX
Status: **Covered**
- Bot + dashboard + shortlist export

### Reliability & privacy
Status: **Covered for MVP**
- Masked committee profile in dashboard
- Consent gating
- Note: production security hardening is still future work

### Documentation
Status: **Covered**
- `README.md`
- This checklist file

## Honest limitations (should be stated in presentation)
- AI-risk is heuristic, not proof of ChatGPT usage.
- Validation is synthetic, not based on historical admissions labels.
- Multimodal video/audio inference is not implemented in this MVP.
- Production deployment would still require stronger auth, data retention policy, and fairness audits.
