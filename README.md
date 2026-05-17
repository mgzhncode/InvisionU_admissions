# InVision Scout AI — AI-Assisted Admissions Review System

InVision Scout AI is a hackathon finalist project built to support admission reviewers during the candidate screening process.

The system combines rule-based scoring with AI-assisted explanations. It does not make final admission decisions automatically. Instead, it helps reviewers analyze candidate profiles, understand strengths and risks, and make more transparent human-reviewed decisions.

## Project Status

Hackathon finalist MVP.

## Problem

Admission teams often need to review many candidate applications in a short time.  
It can be difficult to compare candidates consistently, especially when applications include different levels of detail, motivation, experience, skills, and test results.

## Solution

InVision Scout AI helps reviewers by:

- collecting candidate answers through a Telegram bot
- calculating structured and explainable scores
- showing candidate strengths and possible risks
- providing AI-assisted summaries
- suggesting interview questions
- supporting reviewer decisions through a dashboard

The final decision always stays with a human reviewer.

## Key Features

- Telegram bot for candidate intake
- FastAPI backend
- Web dashboard for reviewers
- Rule-based scoring engine
- Candidate detail page
- Explainable score breakdown
- AI-assisted insights via OpenRouter
- Reviewer workflow: shortlist, interview, hold, reject
- CSV export for shortlisted candidates
- Validation page with fairness-oriented checks
- Candidate comparison page

## Tech Stack

- Python
- FastAPI
- SQLite
- Jinja2
- HTML / CSS / JavaScript
- Telegram Bot API
- OpenRouter API
- Git / GitHub

## Architecture

1. Candidate submits answers through the Telegram bot.
2. Answers are saved in the SQLite database.
3. Rule-based scoring engine calculates candidate scores.
4. Web dashboard displays candidates and explanations.
5. LLM layer generates summaries and interview support.
6. Reviewer makes the final decision manually.

## Scoring Logic

The system uses a rule-based scoring approach.

```text
Total score = skills + experience + tests + motivation + personality - AI penalty
```

Important principles:

- Personal data is excluded from scoring.
- AI does not assign the final score.
- AI does not make the recommendation.
- The final decision belongs to the reviewer.
- Empty, noisy, or meaningless answers do not receive high scores.
- Test results with actual scores are weighted higher than test names without results.

## Data Used for Scoring

Used in scoring:

- skills
- experience
- tests
- motivation essay
- personality answers

Excluded from scoring:

- name
- email
- phone
- country
- city
- preferred language
- school or institution name

## AI Role

AI is used only as an assistant for the reviewer.

It can generate:

- short candidate summary
- strengths
- possible risks
- unclear areas
- manual review notes
- suggested interview questions

AI does not replace the admission committee.

## Main Routes

```text
/                         Dashboard
/candidate/{id}            Candidate detail page
/candidate/{id}?ai=1       Candidate detail page with AI insights
/api/candidates            Candidate list as JSON
/api/candidates/{id}       Candidate profile as JSON
/api/candidates/{id}/ai-insights
/validation                Validation page
/api/validation            Validation data as JSON
/compare?a={id1}&b={id2}   Candidate comparison page
/export/shortlist          Export shortlist to CSV
/demo/load-sample          Load demo candidates
/demo/reset                Reset demo data
```

## How to Run

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/invisionu-ai-admissions-assistant.git
cd invisionu-ai-admissions-assistant
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

### 3. Activate the virtual environment

macOS / Linux:

```bash
source .venv/bin/activate
```

Windows:

```bat
.venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Create `.env` file

Create a `.env` file based on `.env.example`.

```env
BOT_TOKEN=put_your_telegram_bot_token_here
OPENROUTER_API_KEY=put_your_openrouter_key_here
OPENROUTER_MODEL=openai/gpt-4o-mini
APP_HOST=127.0.0.1
APP_PORT=8000
```

### 6. Run the web dashboard

```bash
python3 -m uvicorn app.main:app --reload
```

Open in browser:

```text
http://127.0.0.1:8000
```

### 7. Run the Telegram bot

```bash
python3 -m app.bot
```

Or:

```bash
python3 start_bot.py
```

## Demo Flow

1. Start the web dashboard.
2. Load demo candidates or submit answers through the Telegram bot.
3. Open the main dashboard.
4. Review candidate scores and recommendations.
5. Open a candidate detail page.
6. Check explainability, strengths, risks, and reviewer workflow.
7. Generate AI insights.
8. Open the validation page.
9. Compare two candidates.
10. Export the shortlist to CSV.

## Security Notice

Sensitive files are not included in the repository.

The `.env` file must stay local and should never be pushed to GitHub.

Use `.env.example` to show required environment variables without exposing real API keys or tokens.

## Known Limitations

- This is a hackathon MVP, not a production admission platform.
- Validation data is synthetic and used for demonstration.
- AI-risk detection is heuristic and not proof of AI-generated text.
- Rule-based scoring cannot fully understand context like a human reviewer.
- LLM functionality depends on an external API.
- Essay file processing is limited.
- Personality stage is a custom mini-test, not an official psychological assessment.

## What I Learned

During this hackathon project, I learned how to:

- build a working MVP under time pressure
- design a backend with FastAPI
- connect a Telegram bot with a web dashboard
- implement explainable rule-based scoring
- use LLMs as an assistant layer, not as a final decision-maker
- think about fairness, privacy, and human-reviewed AI systems
- present a technical project to reviewers

## Key Message

AI assists. Humans decide.

InVision Scout AI is designed to reduce manual screening work, make candidate evaluation more transparent, and help reviewers make better-informed decisions.