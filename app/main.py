import os
from dotenv import load_dotenv

load_dotenv()

print(f"OPENROUTER_API_KEY: {os.getenv('OPENROUTER_API_KEY')}")


import csv
import io
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Form, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, EmailStr, Field

from .config import ALLOWED_FIELDS_NOTE
from .database import clear_candidates, get_candidate, init_db, insert_candidate, list_candidates, update_review, update_scoring
from .sample_data import SAMPLE_CANDIDATES
from .scoring import score_candidate
from .validation import run_validation
from .llm_client import generate_candidate_ai_insights

app = FastAPI(title='inVision U Candidate Screening Prototype')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / 'templates'))
app.mount('/static', StaticFiles(directory=str(BASE_DIR / 'static')), name='static')


class CandidateIn(BaseModel):
    full_name: str = Field(..., min_length=2)
    email: Optional[EmailStr] = None
    phone: Optional[str] = ''
    country: Optional[str] = ''
    country_code: Optional[str] = ''
    city: Optional[str] = ''
    consent: bool = True
    preferred_language: Optional[str] = 'en'
    school_type: Optional[str] = ''
    institution_name: Optional[str] = ''
    study_level: Optional[str] = ''
    skills_text: Optional[str] = ''
    experience_text: Optional[str] = ''
    tests_text: Optional[str] = ''
    achievements_text: Optional[str] = ''
    courses_text: Optional[str] = ''
    essay_text: Optional[str] = ''
    essay_file_id: Optional[str] = ''
    essay_file_name: Optional[str] = ''
    gallup_answers: Optional[List[str]] = []


@app.on_event('startup')
def startup() -> None:
    init_db()


def _final_human_decision(candidate: Dict[str, Any]) -> str:
    override = (candidate.get('manual_override') or '').strip()
    if override:
        return override
    status = (candidate.get('reviewer_status') or '').strip()
    if status and status != 'Pending committee review':
        return status
    return 'Pending committee review'


def _normalize_for_display(candidate: Dict[str, Any]) -> Dict[str, Any]:
    c = dict(candidate)
    c['final_human_decision'] = _final_human_decision(candidate)
    c['masked_name'] = c.get('committee_profile', {}).get('full_name') or c.get('full_name', '')
    c['masked_email'] = c.get('committee_profile', {}).get('email') or c.get('email', '')
    c['masked_phone'] = c.get('committee_profile', {}).get('phone') or c.get('phone', '')
    c.setdefault('dimension_scores', {})
    c.setdefault('explanation', {})
    return c


def _matches_search(candidate: Dict[str, Any], q: str) -> bool:
    haystacks = [
        candidate.get('full_name', ''),
        candidate.get('country', ''),
        candidate.get('city', ''),
        candidate.get('recommendation', ''),
        candidate.get('reviewer_status', ''),
        candidate.get('manual_override', ''),
        candidate.get('institution_name', ''),
        candidate.get('skills_text', ''),
        candidate.get('experience_text', ''),
    ]
    blob = ' '.join(str(x) for x in haystacks).lower()
    return q.lower() in blob


def _apply_candidate_filters(
    candidates: List[Dict[str, Any]],
    search: str = '',
    sort_by: str = 'score_desc',
    recommendation_filter: str = '',
    reviewer_filter: str = '',
    risk_filter: str = '',
) -> List[Dict[str, Any]]:
    rows = [_normalize_for_display(c) for c in candidates]
    if search:
        rows = [c for c in rows if _matches_search(c, search)]
    if recommendation_filter:
        rows = [c for c in rows if c.get('recommendation') == recommendation_filter]
    if reviewer_filter:
        rows = [c for c in rows if c.get('final_human_decision') == reviewer_filter or c.get('reviewer_status') == reviewer_filter]
    if risk_filter == 'high':
        rows = [c for c in rows if float(c.get('ai_risk', 0)) >= 50]
    elif risk_filter == 'medium':
        rows = [c for c in rows if 20 <= float(c.get('ai_risk', 0)) < 50]
    elif risk_filter == 'low':
        rows = [c for c in rows if float(c.get('ai_risk', 0)) < 20]

    sort_map = {
        'score_desc': lambda c: (-float(c.get('score_total', 0)), float(c.get('ai_risk', 0))),
        'score_asc': lambda c: (float(c.get('score_total', 0)),),
        'risk_desc': lambda c: (-float(c.get('ai_risk', 0)), -float(c.get('score_total', 0))),
        'risk_asc': lambda c: (float(c.get('ai_risk', 0)), -float(c.get('score_total', 0))),
        'baseline_desc': lambda c: (-float(c.get('baseline_score', 0)),),
        'name_asc': lambda c: (str(c.get('masked_name', '')).lower(),),
        'created_desc': lambda c: (str(c.get('created_at', '')),),
    }
    rows = sorted(rows, key=sort_map.get(sort_by, sort_map['score_desc']))
    if sort_by == 'created_desc':
        rows.reverse()
    return rows


@app.get('/health')
def health() -> Dict[str, str]:
    return {'status': 'ok'}


@app.get('/api/candidates')
def api_list_candidates() -> List[Dict[str, Any]]:
    return list_candidates()


@app.get('/api/candidates/{candidate_id}')
def api_get_candidate(candidate_id: int) -> Dict[str, Any]:
    candidate = get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail='Candidate not found')
    return _normalize_for_display(candidate)


@app.post('/api/candidates')
def api_create_candidate(candidate: CandidateIn) -> Dict[str, Any]:
    candidate_dict = candidate.model_dump()
    if not candidate_dict.get('consent'):
        raise HTTPException(status_code=400, detail='Consent is required before storing or scoring candidate data.')
    result = score_candidate(candidate_dict)
    payload = {**candidate_dict, **result}
    candidate_id = insert_candidate(payload)
    return {'candidate_id': candidate_id, 'candidate': _normalize_for_display(get_candidate(candidate_id))}


@app.post('/api/candidates/{candidate_id}/rescore')
def api_rescore_candidate(candidate_id: int) -> Dict[str, Any]:
    candidate = get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail='Candidate not found')
    result = score_candidate(candidate)
    update_scoring(candidate_id, result)
    return {'candidate_id': candidate_id, 'candidate': _normalize_for_display(get_candidate(candidate_id))}


@app.get('/api/validation')
def api_validation() -> Dict[str, Any]:
    return run_validation()


@app.get('/demo/load-sample')
def load_sample_data() -> Dict[str, Any]:
    inserted = []
    for item in SAMPLE_CANDIDATES:
        result = score_candidate(item)
        candidate_id = insert_candidate({**item, **result})
        inserted.append(candidate_id)
    return {'inserted_ids': inserted}


@app.get('/demo/reset')
def reset_demo_data() -> Dict[str, str]:
    clear_candidates()
    return {'status': 'cleared'}


@app.get('/export/shortlist')
def export_shortlist() -> StreamingResponse:
    candidates = [c for c in list_candidates() if c['score_total'] >= 60 or c.get('manual_override') == 'Shortlist']
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['id', 'masked_name', 'score_total', 'baseline_score', 'ai_risk', 'ai_recommendation', 'reviewer_status', 'final_human_decision'])
    for candidate in candidates:
        row = _normalize_for_display(candidate)
        writer.writerow([
            row['id'],
            row['masked_name'],
            row['score_total'],
            row.get('baseline_score', 0),
            row['ai_risk'],
            row['recommendation'],
            row.get('reviewer_status', ''),
            row.get('final_human_decision', ''),
        ])
    output.seek(0)
    return StreamingResponse(iter([output.getvalue()]), media_type='text/csv', headers={'Content-Disposition': 'attachment; filename=shortlist.csv'})


@app.get('/', response_class=HTMLResponse)
def index(
    request: Request,
    search: str = Query('', alias='q'),
    sort_by: str = Query('score_desc'),
    recommendation_filter: str = Query(''),
    reviewer_filter: str = Query(''),
    risk_filter: str = Query(''),
):
    raw_candidates = list_candidates()
    candidates = _apply_candidate_filters(raw_candidates, search, sort_by, recommendation_filter, reviewer_filter, risk_filter)
    validation = run_validation()
    shortlist_count = len([c for c in raw_candidates if c['score_total'] >= 60 or c.get('manual_override') == 'Shortlist'])
    pending_count = len([c for c in raw_candidates if _final_human_decision(c) == 'Pending committee review'])
    return templates.TemplateResponse(
        'index.html',
        {
            'request': request,
            'candidates': candidates,
            'count': len(raw_candidates),
            'visible_count': len(candidates),
            'shortlist_count': shortlist_count,
            'pending_count': pending_count,
            'validation': validation,
            'allowed_fields_note': ALLOWED_FIELDS_NOTE,
            'search': search,
            'sort_by': sort_by,
            'recommendation_filter': recommendation_filter,
            'reviewer_filter': reviewer_filter,
            'risk_filter': risk_filter,
            'recommendation_options': sorted({c.get('recommendation', '') for c in raw_candidates if c.get('recommendation')}),
            'reviewer_options': ['Pending committee review', 'Shortlist', 'Interview', 'Hold', 'Reject for now', 'Interview recommended', 'Shortlisted by reviewer', 'Need more evidence', 'Rejected for now'],
        },
    )


@app.get('/candidate/{candidate_id}', response_class=HTMLResponse)
def candidate_page(request: Request, candidate_id: int, ai: int = Query(0)):
    candidate = get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail='Candidate not found')
    normalized = _normalize_for_display(candidate)
    ai_insights = generate_candidate_ai_insights(normalized) if ai else None
    return templates.TemplateResponse('candidate.html', {'request': request, 'candidate': normalized, 'ai_insights': ai_insights})


@app.get('/api/candidates/{candidate_id}/ai-insights')
def candidate_ai_insights(candidate_id: int) -> Dict[str, Any]:
    candidate = get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail='Candidate not found')
    return generate_candidate_ai_insights(_normalize_for_display(candidate))


@app.post('/candidate/{candidate_id}/review', response_class=HTMLResponse)
def update_candidate_review(
    candidate_id: int,
    reviewer_status: str = Form(...),
    reviewer_note: str = Form(''),
    manual_override: str = Form(''),
    manual_override_reason: str = Form(''),
):
    candidate = get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail='Candidate not found')
    update_review(candidate_id, reviewer_status, reviewer_note, manual_override, manual_override_reason)
    return RedirectResponse(url=f'/candidate/{candidate_id}', status_code=303)


@app.get('/validation', response_class=HTMLResponse)
def validation_page(request: Request):
    return templates.TemplateResponse('validation.html', {'request': request, 'validation': run_validation()})


@app.get('/compare', response_class=HTMLResponse)
def compare_candidates(request: Request, a: int = Query(...), b: int = Query(...)):
    candidate_a = get_candidate(a)
    candidate_b = get_candidate(b)
    if not candidate_a or not candidate_b:
        raise HTTPException(status_code=404, detail='One or both candidates not found')
    return templates.TemplateResponse(
        'compare.html',
        {'request': request, 'candidate_a': _normalize_for_display(candidate_a), 'candidate_b': _normalize_for_display(candidate_b)},
    )
