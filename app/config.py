from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / 'candidates.db'
BOT_TOKEN = os.getenv('BOT_TOKEN', '')
APP_HOST = os.getenv('APP_HOST', '127.0.0.1')
APP_PORT = int(os.getenv('APP_PORT', '8000'))

SCORING_EXCLUDED_FIELDS = [
    'full_name',
    'email',
    'phone',
    'preferred_language',
    'country',
    'country_code',
    'city',
    'city_code',
]

SCORING_INCLUDED_FIELDS = [
    'skills_text',
    'experience_text',
    'tests_text',
    'essay_text',
    'essay_file_name',
    'gallup_answers',
]

ALLOWED_FIELDS_NOTE = (
    'Stage 1 fields such as name, email, phone, country, and city are stored for contact and review only. '
    'They are excluded from scoring. The score uses skills, experience, submitted tests, motivation quality, '
    'AI-risk flags for the motivation letter, and Gallup-style personality answers. Final decisions remain with the admissions committee.'
)
