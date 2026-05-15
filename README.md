# SHeLL Health Literacy Editor (v1 prototype)

A re-implementation of the assessments described in Ayre et al. (2023) for the SHeLL Health Literacy Editor. It gives writers of consumer health information real-time, objective feedback on four assessment areas:

1. Readability (SMOG grade reading score)
2. Complex language (thesaurus matches, uncommon words, acronyms)
3. Passive voice
4. Text structure (long paragraphs, complex questions)

This is a prototype intended for evaluation and extension. It is not a medical device and does not replace consumer testing of health information.

## Architecture

- `backend/`: FastAPI service that uses spaCy for tokenisation, part of speech tagging, dependency parsing, and named entity recognition. The four analysers are independent modules under `backend/analyzers/`.
- `frontend/`: Next.js 14 app that calls the backend, renders the editor with overlay highlights, shows scores, lets users toggle assessments, exclude up to 5 words from the complex language check, and export the text and summary.
- `backend/data/`: Starter thesaurus (adapted from the CDC Everyday Words for Public Health Communication and common health literacy guidance) and a starter common English word list. Both are intended to be extended.

## Run locally

You need Python 3.11+ and Node 20+ installed.

### Backend

```
cd backend
pip install -r requirements.txt
python -m spacy download en_core_web_sm
uvicorn main:app --reload --port 8000
```

### Frontend

In a separate terminal:

```
cd frontend
npm install
npm run dev
```

Open http://localhost:3000 in a browser.

### Docker Compose

```
docker compose up --build
```

The frontend will be on http://localhost:3000 and the API on http://localhost:8000.

## API

`POST /analyze`

Body:

```json
{ "text": "string", "excluded_words": ["up to 5 words"] }
```

Returns the four assessment objects with character-level spans for each flag. See `backend/main.py` for the response shape.

## What this prototype covers

- SMOG readability with Pyphen-based syllable counting, polysyllabic word and long sentence flags. Target is grade 8 or lower.
- Complex language as the share of words that match a thesaurus entry, are uncommon in English, or look like an acronym. Named entities are excluded so place names and dates are not flagged.
- Passive voice through the spaCy `auxpass` dependency relation.
- Text structure: paragraphs over 8 sentences or 150 words, and questions over 12 words with more than two coordinating conjunctions (a proxy for double-barrelled or convoluted questions).

## What is intentionally out of scope of v1

- Lexical density and diversity (the paper includes these; the user scoped this build to the core four).
- Person-centered language flags.
- Word and PDF export. The current export is a plain text file containing the revised text and an analysis summary. A `.docx` or PDF exporter could be added with a dedicated library.
- A richer thesaurus and frequency list. The starter data shows the structure; both files are designed to be extended without code changes.

## Accessibility

- Visible focus outline on all interactive elements.
- Skip link to main content.
- Highlights also expose their label as text via `data-label` and `title`, so they are not signalled by colour alone.
- The status line uses `aria-live="polite"` so screen reader users hear analysis updates.
- Colour palette uses a darker bottom-border on each highlight for users with colour vision differences.

These choices target WCAG 2.1 AA. The build has not been formally audited; running an axe or Lighthouse pass before deployment is recommended.

## Limitations to be aware of when interpreting scores

- SMOG was designed for texts of at least 30 sentences. The score is shown for shorter texts too but is less reliable in that range. This matches the original SHeLL Editor behaviour.
- "Uncommon word" depends on the common word list. The starter list is small. Expect false positives until the list is extended.
- The passive voice check relies on the spaCy parser. It catches most "to be + past participle" patterns but does not catch all stylistic passives.
- The thesaurus does only string and lemma matching, not semantic matching. It will not pick up synonyms it does not know.

## Source

The assessments and rationale are based on:

Ayre J, Bonner C, Muscat DM, Dunn AG, Harrison E, Dalmazzo J, Mouwad D, Aslani P, Shepherd HL, McCaffery KJ. Multiple Automated Health Literacy Assessments of Written Health Information: Development of the SHeLL (Sydney Health Literacy Lab) Health Literacy Editor v1. JMIR Form Res. 2023.
