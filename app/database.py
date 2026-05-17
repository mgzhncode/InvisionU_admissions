import json
import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, List, Optional

from .config import DB_PATH


def dict_factory(cursor, row):
    fields = [col[0] for col in cursor.description]
    return {fields[i]: row[i] for i in range(len(fields))}


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = dict_factory
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


NEW_COLUMNS = {
    'phone': "TEXT DEFAULT ''",
    'preferred_language': "TEXT DEFAULT 'en'",
    'country': "TEXT DEFAULT ''",
    'country_code': "TEXT DEFAULT ''",
    'school_type': "TEXT DEFAULT ''",
    'institution_name': "TEXT DEFAULT ''",
    'study_level': "TEXT DEFAULT ''",
    'skills_text': "TEXT DEFAULT ''",
    'experience_text': "TEXT DEFAULT ''",
    'tests_text': "TEXT DEFAULT ''",
    'achievements_text': "TEXT DEFAULT ''",
    'courses_text': "TEXT DEFAULT ''",
    'essay_file_id': "TEXT DEFAULT ''",
    'essay_file_name': "TEXT DEFAULT ''",
    'gallup_answers': "TEXT DEFAULT '[]'",
    'personality_raw_score': 'REAL DEFAULT 0',
    'data_completeness': 'REAL DEFAULT 0',
    'baseline_score': 'REAL DEFAULT 0',
    'reviewer_status': "TEXT DEFAULT 'Pending committee review'",
    'reviewer_note': "TEXT DEFAULT ''",
    'manual_override': "TEXT DEFAULT ''",
    'manual_override_reason': "TEXT DEFAULT ''",
}

SERIALIZED_FIELDS = {'dimension_scores', 'explanation', 'gallup_answers'}


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            '''
            CREATE TABLE IF NOT EXISTS candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT,
                phone TEXT DEFAULT '',
                country TEXT,
                country_code TEXT,
                school_type TEXT DEFAULT '',
                institution_name TEXT DEFAULT '',
                study_level TEXT DEFAULT '',
                city TEXT,
                consent INTEGER NOT NULL DEFAULT 0,
                preferred_language TEXT DEFAULT 'en',
                skills_text TEXT DEFAULT '',
                experience_text TEXT DEFAULT '',
                tests_text TEXT DEFAULT '',
                achievements_text TEXT DEFAULT '',
                courses_text TEXT DEFAULT '',
                essay_text TEXT DEFAULT '',
                essay_file_id TEXT DEFAULT '',
                essay_file_name TEXT DEFAULT '',
                gallup_answers TEXT DEFAULT '[]',
                personality_raw_score REAL DEFAULT 0,
                score_total REAL DEFAULT 0,
                baseline_score REAL DEFAULT 0,
                data_completeness REAL DEFAULT 0,
                ai_risk REAL DEFAULT 0,
                recommendation TEXT DEFAULT '',
                reviewer_status TEXT DEFAULT 'Pending committee review',
                reviewer_note TEXT DEFAULT '',
                manual_override TEXT DEFAULT '',
                manual_override_reason TEXT DEFAULT '',
                dimension_scores TEXT DEFAULT '{}',
                explanation TEXT DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            '''
        )
        existing = {row['name'] for row in conn.execute("PRAGMA table_info(candidates)").fetchall()}
        for column, ddl in NEW_COLUMNS.items():
            if column not in existing:
                conn.execute(f'ALTER TABLE candidates ADD COLUMN {column} {ddl}')


def insert_candidate(candidate: Dict[str, Any]) -> int:
    with get_conn() as conn:
        cursor = conn.execute(
            '''
            INSERT INTO candidates (
                full_name, email, phone, country, country_code, school_type, institution_name, study_level, city, consent, preferred_language,
                skills_text, experience_text, tests_text, achievements_text, courses_text, essay_text, essay_file_id, essay_file_name,
                gallup_answers, personality_raw_score, score_total, baseline_score, data_completeness,
                ai_risk, recommendation, reviewer_status, reviewer_note, manual_override,
                manual_override_reason, dimension_scores, explanation
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''',
            (
                candidate.get('full_name', ''),
                candidate.get('email', ''),
                candidate.get('phone', ''),
                candidate.get('country', ''),
                candidate.get('country_code', ''),
                candidate.get('school_type', ''),
                candidate.get('institution_name', ''),
                candidate.get('study_level', ''),
                candidate.get('city', ''),
                1 if candidate.get('consent') else 0,
                candidate.get('preferred_language', 'en'),
                candidate.get('skills_text', candidate.get('skills_tags', '')),
                candidate.get('experience_text', ''),
                candidate.get('tests_text', ''),
                candidate.get('achievements_text', ''),
                candidate.get('courses_text', ''),
                candidate.get('essay_text', ''),
                candidate.get('essay_file_id', ''),
                candidate.get('essay_file_name', ''),
                json.dumps(candidate.get('gallup_answers', []), ensure_ascii=False),
                candidate.get('personality_raw_score', 0),
                candidate.get('score_total', 0),
                candidate.get('baseline_score', 0),
                candidate.get('data_completeness', 0),
                candidate.get('ai_risk', 0),
                candidate.get('recommendation', ''),
                candidate.get('reviewer_status', 'Pending committee review'),
                candidate.get('reviewer_note', ''),
                candidate.get('manual_override', ''),
                candidate.get('manual_override_reason', ''),
                json.dumps(candidate.get('dimension_scores', {}), ensure_ascii=False),
                json.dumps(candidate.get('explanation', {}), ensure_ascii=False),
            ),
        )
        return int(cursor.lastrowid)


def update_scoring(candidate_id: int, payload: Dict[str, Any]) -> None:
    with get_conn() as conn:
        conn.execute(
            '''
            UPDATE candidates
            SET score_total = ?,
                baseline_score = ?,
                data_completeness = ?,
                ai_risk = ?,
                recommendation = ?,
                personality_raw_score = ?,
                dimension_scores = ?,
                explanation = ?
            WHERE id = ?
            ''',
            (
                payload.get('score_total', 0),
                payload.get('baseline_score', 0),
                payload.get('data_completeness', 0),
                payload.get('ai_risk', 0),
                payload.get('recommendation', ''),
                payload.get('personality_raw_score', 0),
                json.dumps(payload.get('dimension_scores', {}), ensure_ascii=False),
                json.dumps(payload.get('explanation', {}), ensure_ascii=False),
                candidate_id,
            ),
        )


def update_review(candidate_id: int, reviewer_status: str, reviewer_note: str = '', manual_override: str = '', manual_override_reason: str = '') -> None:
    with get_conn() as conn:
        conn.execute(
            '''
            UPDATE candidates
            SET reviewer_status = ?,
                reviewer_note = ?,
                manual_override = ?,
                manual_override_reason = ?
            WHERE id = ?
            ''',
            (reviewer_status, reviewer_note, manual_override, manual_override_reason, candidate_id),
        )


def get_candidate(candidate_id: int) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute('SELECT * FROM candidates WHERE id = ?', (candidate_id,)).fetchone()
    return _deserialize(row)


def list_candidates() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute('SELECT * FROM candidates ORDER BY score_total DESC, created_at DESC').fetchall()
    return [_deserialize(r) for r in rows]


def clear_candidates() -> None:
    with get_conn() as conn:
        conn.execute('DELETE FROM candidates')


def _deserialize(row: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not row:
        return None
    row = dict(row)
    for key in SERIALIZED_FIELDS:
        value = row.get(key)
        if isinstance(value, str):
            try:
                row[key] = json.loads(value)
            except json.JSONDecodeError:
                row[key] = [] if key == 'gallup_answers' else {}
    row['consent'] = bool(row.get('consent'))
    row['committee_profile'] = anonymize_candidate(row)
    return row


def anonymize_candidate(candidate: Dict[str, Any]) -> Dict[str, Any]:
    masked = dict(candidate)
    email = masked.get('email') or ''
    if email and '@' in email:
        name, domain = email.split('@', 1)
        masked['email'] = f"{name[:1]}***@{domain}"
    phone = masked.get('phone') or ''
    if phone:
        masked['phone'] = f"***{phone[-4:]}" if len(phone) >= 4 else '***'
    masked['full_name'] = _mask_name(masked.get('full_name', ''))
    return masked


def _mask_name(full_name: str) -> str:
    parts = [p for p in full_name.split() if p]
    if not parts:
        return ''
    return ' '.join(f'{p[0]}***' for p in parts)
