from __future__ import annotations

import re
from collections import Counter
from typing import Dict, List, Tuple

from .config import SCORING_EXCLUDED_FIELDS, SCORING_INCLUDED_FIELDS

GENERIC_AI_PHRASES = {
    "in today's rapidly changing world",
    'i am passionate about making a difference',
    'i have always dreamed of',
    'this opportunity will help me unlock my potential',
    'through hard work and dedication',
    'i believe i am a perfect fit',
    'from a young age',
    'i am highly motivated',
    'мен қатты ынталымын',
    'я очень мотивирован',
    'я считаю, что эта возможность поможет мне раскрыть потенциал',
    'я всегда мечтал',
    'это моя мечта',
    'this is my dream',
}

TEST_PATTERNS = {
    'IELTS': [r'\bielts\b'],
    'TOEFL': [r'\btoefl\b'],
    'SAT': [r'\bsat\b'],
    'UNT': [r'\bunt\b', r'\bент\b'],
    'NUET': [r'\bnuet\b'],
    'Olympiad': [r'\bolympiad\b', r'олимпиад'],
}

HIGH_VALUE_SKILLS = {
    'python': 3.5,
    'java': 3.0,
    'sql': 2.5,
    'ai': 3.0,
    'ml': 3.0,
    'machine learning': 3.5,
    'data analysis': 3.0,
    'research': 2.5,
    'leadership': 3.0,
    'public speaking': 2.5,
    'english': 2.5,
    'communication': 2.0,
    'entrepreneurship': 3.0,
    'product': 2.0,
    'debate': 1.5,
    'robotics': 2.5,
}

MEDIUM_SKILLS = {
    'teamwork': 1.2,
    'design': 1.2,
    'marketing': 1.2,
    'coding': 1.5,
    'community': 1.0,
    'analytics': 1.5,
    'presentation': 1.2,
    'problem solving': 1.8,
}

EXPERIENCE_ACTIVITY_KEYWORDS = [
    'volunteer', 'volunteering', 'community', 'club', 'project', 'hackathon', 'lab',
    'internship', 'startup', 'debate', 'olympiad', 'competition', 'research',
    'волонтер', 'волонт', 'клуб', 'проект', 'стаж', 'лаборатор', 'дебат',
    'ерікті', 'үйірме', 'жоба', 'зерттеу', 'стартап'
]

EXPERIENCE_ROLE_KEYWORDS = [
    'lead', 'led', 'leader', 'captain', 'mentor', 'organized', 'founded', 'created', 'managed',
    'лидер', 'руковод', 'организ', 'основал', 'капитан', 'ментор',
    'жетек', 'ұйымдастыр', 'құрдым', 'басқар'
]

RESULT_KEYWORDS = [
    'result', 'won', 'placed', 'improved', 'launched', 'built', 'helped', 'grew',
    'побед', 'занял', 'улучш', 'запуст', 'сделал', 'помог',
    'жең', 'орын', 'жақсарт', 'іске қост', 'құрдым'
]

GOAL_KEYWORDS = [
    'invision u', 'learn', 'study', 'grow', 'develop', 'impact', 'community', 'future',
    'goal', 'reason', 'why', 'contribute', 'create', 'leader', 'entrepreneur',
    'университет', 'учиться', 'развиваться', 'цель', 'почему', 'вклад', 'общество', 'будущее',
    'оқу', 'даму', 'мақсат', 'неге', 'қоғам', 'болашақ', 'үлес'
]

RECOMMENDATION_BANDS = [
    (76, 'High priority for committee review'),
    (56, 'Recommend interview / shortlist review'),
    (40, 'Manual review required'),
    (0, 'Low priority for current shortlist'),
]

GALLUP_PROFILES = {
    'A': {
        'talent': 'Influence and initiative',
        'style': 'Strong active leader',
        'strengths': ['decisiveness', 'confidence', 'initiative', 'results orientation'],
    },
    'B': {
        'talent': 'Creativity and vision',
        'style': 'Inspiring creative leader',
        'strengths': ['creativity', 'flexible thinking', 'innovation', 'vision'],
    },
    'C': {
        'talent': 'Relationships and people support',
        'style': 'Mentoring and team-oriented leader',
        'strengths': ['empathy', 'listening', 'teamwork', 'trust building'],
    },
    'D': {
        'talent': 'Analytics and strategy',
        'style': 'Strategic analytical leader',
        'strengths': ['strategic thinking', 'analysis', 'careful judgment', 'system thinking'],
    },
}

GALLUP_MIXED = {
    ('A', 'B'): ('Innovative leader', ['leads people', 'launches ideas quickly', 'inspires action']),
    ('A', 'C'): ('Team leader', ['leads without pressure', 'motivates and unites', 'coordinates well']),
    ('A', 'D'): ('Strategic leader', ['confidence', 'logic', 'strong decisions in difficult situations']),
    ('B', 'C'): ('Creative inspirer', ['creativity', 'understanding people', 'friendly atmosphere']),
    ('B', 'D'): ('Visionary strategist', ['future vision', 'strong ideas', 'thoughtful unconventional solutions']),
    ('C', 'D'): ('Wise coordinator', ['calm leadership', 'understanding people', 'strong organization']),
}


WORD_RE = re.compile(r"[A-Za-zА-Яа-яӘәІіҢңҒғҮүҰұҚқӨөҺһ'-]+")


def normalize_text(text: str) -> str:
    return re.sub(r'\s+', ' ', (text or '').strip().lower())


def tokenize_words(text: str) -> List[str]:
    return [w.lower() for w in WORD_RE.findall(text or '')]


def count_hits(text: str, keywords: List[str]) -> int:
    normalized = normalize_text(text)
    return sum(1 for kw in keywords if kw in normalized)


def split_items(text: str) -> List[str]:
    return [s.strip() for s in re.split(r'[,;\n]+', text or '') if s.strip()]


NOISE_PATTERNS = [
    re.compile(r'(.)\1{4,}'),
    re.compile(r'([a-zа-яәіңғүұқөһ]{2,4})\1{2,}', re.IGNORECASE),
    re.compile(r'^[\W\d_]+$'),
]


def is_noise_text(text: str) -> bool:
    raw = (text or '').strip().lower()
    if not raw:
        return True
    if len(raw) < 3:
        return True
    for pat in NOISE_PATTERNS:
        if pat.search(raw):
            return True
    words = tokenize_words(raw)
    if not words:
        return True
    unique_ratio = len(set(words)) / max(1, len(words))
    if len(words) >= 4 and unique_ratio < 0.3:
        return True
    consonant_runs = re.findall(r'[bcdfghjklmnpqrstvwxyzбвгджзйклмнпрстфхцчшщ]{5,}', raw, re.IGNORECASE)
    if consonant_runs:
        return True
    return False



def text_quality(text: str) -> Dict[str, float]:
    words = tokenize_words(text)
    word_count = len(words)
    unique_ratio = len(set(words)) / max(1, word_count)
    alpha_chars = len(re.findall(r'[A-Za-zА-Яа-яӘәІіҢңҒғҮүҰұҚқӨөҺһ]', text or ''))
    total_chars = len((text or '').strip())
    alpha_ratio = alpha_chars / max(1, total_chars)
    return {
        'word_count': word_count,
        'unique_ratio': unique_ratio,
        'alpha_ratio': alpha_ratio,
    }



def has_context_signal(text: str) -> bool:
    norm = normalize_text(text)
    return bool(re.search(r'\b(i|my|we|our|я|мой|мы|мен|біз)\b', norm)) and (
        bool(re.search(r'\b(in|at|for|with|during|since|through|в|на|с|во|арқылы|үшін|кезінде)\b', norm))
        or bool(re.search(r'\d', norm))
    )



def specificity_score(text: str) -> Tuple[float, List[str]]:
    norm = normalize_text(text)
    if not norm:
        return 0.0, ['No text provided']
    if is_noise_text(norm):
        return 0.0, ['Text looks noisy or nonsensical']
    reasons: List[str] = []
    concrete_tokens = ['project', 'club', 'team', 'community', 'mentor', 'volunteer', 'problem', 'solution', 'goal', 'результат', 'жоба', 'мақсат']
    concrete_hits = sum(1 for token in concrete_tokens if token in norm)
    q = text_quality(norm)
    if concrete_hits:
        reasons.append('Provides concrete examples or activity references')
    if q['unique_ratio'] > 0.5:
        reasons.append('Text has decent vocabulary variety')
    score = min(1.0, concrete_hits * 0.1 + max(0, q['unique_ratio'] - 0.35) + (0.1 if has_context_signal(norm) else 0.0))
    return round(score, 3), reasons



def communication_score(text: str) -> Tuple[float, List[str]]:
    norm = normalize_text(text)
    if not norm or is_noise_text(norm):
        return 0.0, ['No reliable written communication sample']
    words = tokenize_words(norm)
    sentences = [s.strip() for s in re.split(r'[.!?]+', norm) if s.strip()]
    avg_len = len(words) / max(1, len(sentences))
    variety = len(set(words)) / max(1, len(words))
    score = 0.0
    reasons: List[str] = []
    if 7 <= avg_len <= 26:
        score += 0.45
        reasons.append('Sentence length is readable')
    if variety >= 0.45:
        score += 0.35
        reasons.append('Vocabulary variety is decent')
    if len(sentences) >= 2:
        score += 0.2
        reasons.append('Response is structured into multiple ideas')
    return min(1.0, score), reasons



def generic_phrase_penalty(norm: str) -> Tuple[float, List[str]]:
    hits = [phrase for phrase in GENERIC_AI_PHRASES if phrase in norm]
    if not hits:
        return 0.0, []
    return min(0.35, len(hits) * 0.12), ['Contains generic motivational clichés']



def repeated_pattern_penalty(norm: str) -> Tuple[float, List[str]]:
    reasons: List[str] = []
    penalty = 0.0
    if re.search(r'(\b\w+\b)(?:\s+\1){2,}', norm):
        penalty += 0.18
        reasons.append('Repeated word patterns detected')
    words = tokenize_words(norm)
    if words and len(set(words)) / max(1, len(words)) < 0.33 and len(words) >= 12:
        penalty += 0.14
        reasons.append('Very low vocabulary variety detected')
    return min(0.3, penalty), reasons



def nonsense_penalty(text: str) -> Tuple[float, List[str]]:
    if is_noise_text(text):
        return 0.45, ['Text appears nonsensical, repetitive, or noisy']
    q = text_quality(text)
    reasons: List[str] = []
    penalty = 0.0
    if q['alpha_ratio'] < 0.55:
        penalty += 0.12
        reasons.append('Low ratio of meaningful alphabetic text')
    if q['word_count'] and q['word_count'] < 5:
        penalty += 0.12
        reasons.append('Too few meaningful words')
    return min(0.25, penalty), reasons



def ai_risk_score(text: str, has_pdf_only: bool = False) -> Tuple[float, List[str]]:
    if has_pdf_only and not normalize_text(text):
        return 18.0, ['PDF motivation letter submitted; AI-check requires manual review']
    norm = normalize_text(text)
    if not norm:
        return 0.0, ['No motivation text to evaluate']

    risk = 0.0
    reasons: List[str] = []

    p, r = generic_phrase_penalty(norm)
    risk += p
    reasons.extend(r)

    p, r = repeated_pattern_penalty(norm)
    risk += p
    reasons.extend(r)

    p, r = nonsense_penalty(text)
    risk += p
    reasons.extend(r)

    spec, _ = specificity_score(norm)
    if spec < 0.18:
        risk += 0.2
        reasons.append('Low specificity: few concrete reasons or examples')

    if re.search(r'(as an ai|generated by ai|chatgpt)', norm):
        risk += 0.4
        reasons.append('Contains explicit AI-related wording')

    return round(min(1.0, risk) * 100, 2), reasons or ['No strong AI-writing indicators detected']



def recognized_tests(text: str) -> List[str]:
    norm = normalize_text(text)
    found: List[str] = []
    for display, patterns in TEST_PATTERNS.items():
        if any(re.search(p, norm, re.IGNORECASE) for p in patterns):
            found.append(display)
    return found



def parse_test_results(text: str) -> Dict[str, float]:
    norm = normalize_text(text)
    results: Dict[str, float] = {}

    def extract(patterns: List[str], value_pattern: str):
        for p in patterns:
            m = re.search(p + value_pattern, norm, re.IGNORECASE)
            if m:
                return m.group(1)
        return None

    ielts = extract(TEST_PATTERNS['IELTS'], r'[^\d]{0,10}(\d(?:\.\d)?)')
    if ielts:
        results['IELTS'] = float(ielts)

    sat = extract(TEST_PATTERNS['SAT'], r'[^\d]{0,10}(\d{3,4})')
    if sat:
        results['SAT'] = float(sat)

    toefl = extract(TEST_PATTERNS['TOEFL'], r'[^\d]{0,10}(\d{2,3})')
    if toefl:
        results['TOEFL'] = float(toefl)

    unt = extract(TEST_PATTERNS['UNT'], r'[^\d]{0,10}(\d{2,3})')
    if unt:
        results['UNT'] = float(unt)

    nuet = extract(TEST_PATTERNS['NUET'], r'[^\d]{0,10}(\d{2,3})')
    if nuet:
        results['NUET'] = float(nuet)

    return results



def skills_score(candidate: Dict) -> Tuple[float, List[str]]:
    text = candidate.get('skills_text', '')
    norm = normalize_text(text)
    if not norm or is_noise_text(text):
        return 0.0, ['Skills answer is empty or not meaningful']

    items = split_items(text)
    meaningful_items = [i for i in items if len(tokenize_words(i)) >= 1]
    q = text_quality(text)
    if q['word_count'] < 2:
        return 0.0, ['Skills answer is too short to score reliably']
    if q['unique_ratio'] < 0.5 and len(meaningful_items) <= 1:
        return 0.0, ['Skills answer is too repetitive or vague to score reliably']

    score = 0.0
    reasons: List[str] = []

    listed_bonus = min(5.0, len(meaningful_items) * 0.9)
    if listed_bonus:
        score += listed_bonus
        reasons.append(f'Listed {len(meaningful_items)} meaningful skill item(s)')

    weighted_hits = 0.0
    matched_high = []
    for kw, weight in HIGH_VALUE_SKILLS.items():
        if kw in norm:
            weighted_hits += weight
            matched_high.append(kw)

    matched_medium = []
    for kw, weight in MEDIUM_SKILLS.items():
        if kw in norm:
            weighted_hits += weight
            matched_medium.append(kw)

    score += min(12.0, weighted_hits)
    if matched_high:
        reasons.append('Detected strong academic, technical, or leadership skills')
    elif matched_medium:
        reasons.append('Detected some relevant transferable skills')

    if q['word_count'] >= 6 and q['unique_ratio'] >= 0.5:
        score += 2.0
        reasons.append('Skills answer is detailed enough to be reliable')
    elif q['word_count'] <= 3:
        score = min(score, 4.0)
        reasons.append('Very short skills answer was capped')

    return round(min(18.0, score), 2), reasons



def experience_score(candidate: Dict) -> Tuple[float, List[str]]:
    text = candidate.get('experience_text', '')
    norm = normalize_text(text)
    if not norm or is_noise_text(text):
        return 0.0, ['Experience answer is empty or not meaningful']

    q = text_quality(text)
    if q['word_count'] < 3:
        return 0.0, ['Experience answer is too short to score reliably']

    activity_hits = count_hits(norm, EXPERIENCE_ACTIVITY_KEYWORDS)
    role_hits = count_hits(norm, EXPERIENCE_ROLE_KEYWORDS)
    result_hits = count_hits(norm, RESULT_KEYWORDS)
    context_bonus = 1.8 if has_context_signal(text) else 0.0

    score = 0.0
    reasons: List[str] = []
    score += min(4.0, activity_hits * 1.2)
    score += min(3.5, role_hits * 1.5)
    score += min(3.5, result_hits * 1.6)
    score += context_bonus

    if activity_hits:
        reasons.append('Experience includes projects, volunteering, or community activity')
    if role_hits:
        reasons.append('Experience includes leadership or ownership signals')
    if result_hits:
        reasons.append('Experience mentions outcomes or results')
    if context_bonus:
        reasons.append('Experience answer includes useful context or specifics')

    if q['word_count'] >= 12 and q['unique_ratio'] >= 0.45:
        score += 1.5
        reasons.append('Experience answer has meaningful detail')
    elif activity_hits + role_hits + result_hits <= 1:
        score = min(score, 3.0)
        reasons.append('Answer had too little concrete evidence to score highly')

    return round(min(14.0, score), 2), reasons



def tests_score(candidate: Dict) -> Tuple[float, List[str], List[str]]:
    text = candidate.get('tests_text', '')
    norm = normalize_text(text)
    if not norm or is_noise_text(text):
        return 0.0, ['No valid test information detected'], []

    tests = recognized_tests(text)
    results = parse_test_results(text)
    if not tests:
        return 0.0, ['No recognized tests detected'], []

    score = 0.0
    reasons: List[str] = []
    for test in tests:
        score += 1.5  # basic credit for taking/mentioning a recognized test
        if test in results:
            value = results[test]
            if test == 'IELTS':
                score += 1.0 if value < 6 else 2.0 if value < 7 else 3.0
            elif test == 'SAT':
                score += 1.0 if value < 1200 else 2.0 if value < 1350 else 3.0
            elif test in {'TOEFL', 'UNT', 'NUET'}:
                score += 1.0 if value < 80 else 2.0 if value < 100 else 2.8
            elif test == 'Olympiad':
                score += 1.8
        else:
            reasons.append(f'{test} was mentioned without a score/result')

    if results:
        reasons.insert(0, 'Recognized tests include explicit result values')
    else:
        reasons.insert(0, 'Recognized tests detected, but no strong result values found')

    return round(min(10.0, score), 2), reasons[:4], tests



def motivation_score(candidate: Dict) -> Tuple[float, List[str]]:
    text = candidate.get('essay_text', '')
    has_pdf_only = bool(candidate.get('essay_file_name')) and not normalize_text(text)
    if has_pdf_only:
        return 6.0, ['Motivation letter provided as PDF; content requires manual review']

    norm = normalize_text(text)
    if not norm or is_noise_text(text):
        return 0.0, ['Motivation text is empty or not meaningful']

    q = text_quality(text)
    if q['word_count'] < 8:
        return 0.0, ['Motivation text is too short to evaluate meaningfully']

    spec, spec_reasons = specificity_score(text)
    comm, comm_reasons = communication_score(text)
    goal_hits = count_hits(norm, GOAL_KEYWORDS)
    mentions_invision = 'invision u' in norm
    has_reasons = bool(re.search(r'\b(because|why|so that|to learn|to grow|because|потому что|чтобы|неге|мақсатым)\b', norm))

    if goal_hits == 0 and not mentions_invision:
        return 1.5, ['Motivation text lacks clear reasons, goals, or program relevance']

    score = 0.0
    reasons: List[str] = []
    score += min(5.0, spec * 5.0)
    score += min(4.0, comm * 4.0)
    score += min(3.0, goal_hits * 0.6)
    if mentions_invision:
        score += 1.5
        reasons.append('Explains why this program is relevant')
    if has_reasons:
        score += 1.2
        reasons.append('States reasons or goals explicitly')

    reasons.extend(spec_reasons[:2])
    reasons.extend(comm_reasons[:2])
    if goal_hits:
        reasons.append('Mentions goals, learning, contribution, or future impact')

    if q['word_count'] < 20:
        score = min(score, 5.5)
        reasons.append('Short motivation response was capped')

    return round(min(15.0, score), 2), reasons[:6]



def personality_score(candidate: Dict) -> Tuple[float, float, List[str], Dict]:
    answers = candidate.get('gallup_answers') or []
    if not isinstance(answers, list) or not answers:
        return 0.0, 0.0, ['No personality answers submitted'], {
            'counts': {}, 'main_talent': '', 'leadership_style': '', 'strengths': [], 'leadership_level': 'Not assessed'
        }

    normalized_letters = [str(a).strip().upper() for a in answers if str(a).strip().upper() in {'A', 'B', 'C', 'D'}]
    if not normalized_letters:
        return 0.0, 0.0, ['No valid personality answers submitted'], {
            'counts': {}, 'main_talent': '', 'leadership_style': '', 'strengths': [], 'leadership_level': 'Not assessed'
        }

    counts = Counter(normalized_letters)
    total_answers = len(normalized_letters)
    top_two = counts.most_common(2)
    dominant_letter, dominant_count = top_two[0]
    secondary_letter, secondary_count = top_two[1] if len(top_two) > 1 else (dominant_letter, 0)
    mixed_key = tuple(sorted((dominant_letter, secondary_letter)))
    mixed = len(top_two) > 1 and abs(dominant_count - secondary_count) <= 1 and mixed_key in GALLUP_MIXED

    if mixed:
        style, strengths = GALLUP_MIXED[mixed_key]
        main_talent = f"{GALLUP_PROFILES[dominant_letter]['talent']} + {GALLUP_PROFILES[secondary_letter]['talent']}"
    else:
        profile = GALLUP_PROFILES[dominant_letter]
        main_talent = profile['talent']
        style = profile['style']
        strengths = profile['strengths']

    if dominant_letter == 'A' or ('A' in {dominant_letter, secondary_letter} and abs(dominant_count - secondary_count) <= 1):
        leadership_level = 'High leadership potential'
        bonus = 2.0
    else:
        leadership_level = 'Potential leadership in a non-command style'
        bonus = 1.0

    dominance_ratio = dominant_count / max(1, total_answers)
    score = min(10.0, round(3.5 + dominance_ratio * 3.0 + bonus, 2))
    raw = round(dominance_ratio * 10.0, 2)
    reasons = [
        'Gallup-style mini test completed',
        f'Dominant answer pattern: {dominant_letter} ({dominant_count}/{total_answers})',
        f'Leadership interpretation: {leadership_level}',
    ]
    details = {
        'counts': dict(counts),
        'main_talent': main_talent,
        'leadership_style': style,
        'strengths': strengths,
        'leadership_level': leadership_level,
        'dominant_letter': dominant_letter,
    }
    return score, raw, reasons, details



def data_completeness(candidate: Dict) -> Tuple[float, List[str]]:
    required = ['full_name', 'email', 'phone', 'country', 'city', 'skills_text', 'experience_text', 'tests_text']
    missing = []
    present = 0
    total = len(required) + 2
    for field in required:
        value = candidate.get(field)
        if isinstance(value, str):
            if value.strip():
                present += 1
            else:
                missing.append(field)
        elif value is not None:
            present += 1
        else:
            missing.append(field)
    if normalize_text(candidate.get('essay_text', '')) or candidate.get('essay_file_name'):
        present += 1
    else:
        missing.append('essay_or_pdf')
    if candidate.get('gallup_answers'):
        present += 1
    else:
        missing.append('gallup_answers')
    completeness = round((present / total) * 100, 2)
    return completeness, missing



def baseline_score_candidate(candidate: Dict) -> float:
    skill_points = min(14.0, len(split_items(candidate.get('skills_text', ''))) * 1.5)
    experience_points = min(10.0, count_hits(candidate.get('experience_text', ''), EXPERIENCE_ACTIVITY_KEYWORDS) * 1.0)
    test_points = min(8.0, len(recognized_tests(candidate.get('tests_text', ''))) * 2.0)
    return round(min(100.0, skill_points + experience_points + test_points), 2)



def band_recommendation(total: float) -> str:
    for threshold, label in RECOMMENDATION_BANDS:
        if total >= threshold:
            return label
    return RECOMMENDATION_BANDS[-1][1]





def describe_dimension(name: str, value: float, max_value: float) -> str:
    if value <= 0:
        return f"{name.title()} did not add meaningful evidence."
    ratio = value / max_value if max_value else 0
    if ratio >= 0.75:
        return f"{name.title()} is a strong part of this candidate profile."
    if ratio >= 0.4:
        return f"{name.title()} adds some useful evidence, but is not fully convincing yet."
    return f"{name.title()} added only limited evidence."


def build_human_explanation(
    total: float,
    recommendation: str,
    baseline: float,
    ai_penalty: float,
    completeness: float,
    skill_component: float,
    experience_component: float,
    tests_component: float,
    motivation_component: float,
    personality_component: float,
    skill_reasons: List[str],
    experience_reasons: List[str],
    tests_reasons: List[str],
    motivation_reasons: List[str],
    personality_reasons: List[str],
    ai_reasons: List[str],
    missing_fields: List[str],
    tests_found: List[str],
    has_pdf_only: bool,
) -> Dict:
    evidence = []
    evidence.append({'dimension': 'skills', 'score': round(skill_component,2), 'max_score': 18.0, 'summary': describe_dimension('skills', skill_component, 18.0), 'reasons': skill_reasons[:3]})
    evidence.append({'dimension': 'experience', 'score': round(experience_component,2), 'max_score': 14.0, 'summary': describe_dimension('experience', experience_component, 14.0), 'reasons': experience_reasons[:3]})
    evidence.append({'dimension': 'tests', 'score': round(tests_component,2), 'max_score': 10.0, 'summary': describe_dimension('tests', tests_component, 10.0), 'reasons': tests_reasons[:3]})
    evidence.append({'dimension': 'motivation', 'score': round(motivation_component,2), 'max_score': 15.0, 'summary': describe_dimension('motivation', motivation_component, 15.0), 'reasons': motivation_reasons[:3]})
    evidence.append({'dimension': 'personality', 'score': round(personality_component,2), 'max_score': 10.0, 'summary': describe_dimension('personality', personality_component, 10.0), 'reasons': personality_reasons[:3]})

    drivers = []
    if skill_component >= 9:
        drivers.append('concrete skills were detected')
    if experience_component >= 7:
        drivers.append('experience included specific activity, role, or result signals')
    if tests_component >= 5:
        drivers.append('recognized academic tests strengthened the profile')
    if motivation_component >= 8:
        drivers.append('motivation letter showed clear reasons or goals')
    if personality_component >= 6:
        drivers.append('personality stage showed leadership-related signals')

    weak_points = []
    if skill_component <= 3:
        weak_points.append('skills answer was weak, vague, or too short')
    if experience_component <= 3:
        weak_points.append('experience answer lacked concrete evidence')
    if tests_component <= 2:
        weak_points.append('tests section did not provide strong academic evidence')
    if motivation_component <= 3:
        weak_points.append('motivation letter lacked meaning, specificity, or clear reasons')
    if personality_component <= 2:
        weak_points.append('personality stage added little usable signal')
    if ai_penalty >= 3:
        weak_points.append('AI/text-quality penalty reduced the final score noticeably')
    if completeness < 80:
        weak_points.append('missing data reduced confidence in the profile')

    if total >= 76:
        score_story = 'The score is high because the candidate showed multiple strong signals across skills, evidence, motivation, and leadership.'
    elif total >= 56:
        score_story = 'The score is moderate-to-strong: there is enough evidence to continue review, but some parts still need human judgment.'
    elif total >= 40:
        score_story = 'The score is mid-range because the profile shows some potential, but the evidence is uneven or incomplete.'
    else:
        score_story = 'The score is low because the profile currently lacks enough strong, specific, and reliable evidence.'

    manual_review = []
    if motivation_component <= 4:
        manual_review.append('Review the motivation letter manually for real intent and specificity.')
    if ai_penalty > 0:
        manual_review.append('Check whether the writing sounds generic, repetitive, or AI-assisted.')
    if experience_component <= 4:
        manual_review.append('Verify whether the candidate has real project, volunteering, or leadership experience.')
    if tests_component <= 2:
        manual_review.append('Clarify whether the candidate has completed any academic or international tests.')
    if not tests_found:
        manual_review.append('No recognized tests were detected; ask for certificates or scores if relevant.')
    if has_pdf_only:
        manual_review.append('Motivation letter was uploaded as PDF only; semantic review should be done by a human.')
    if completeness < 80 and missing_fields:
        manual_review.append('Complete the missing data before making a final committee decision.')
    if personality_component <= 2:
        manual_review.append('Personality stage needs follow-up because it added limited signal.')

    strong_sides = []
    if skill_component >= 9:
        strong_sides.append('strong skills profile')
    if experience_component >= 7:
        strong_sides.append('clear experience signals')
    if tests_component >= 5:
        strong_sides.append('strong submitted tests')
    if motivation_component >= 8:
        strong_sides.append('clear motivation and goals')
    if personality_component >= 6:
        strong_sides.append('leadership or personality signals')
    if not strong_sides:
        strong_sides.append('at least one section was completed and scorable, but strengths are still limited')

    return {
        'score_story': score_story,
        'recommendation_story': f"Current recommendation: {recommendation}. This is a support signal for the committee, not a final decision.",
        'what_helped': drivers[:5],
        'what_hurt': weak_points[:6],
        'strong_sides': strong_sides[:5],
        'manual_review': manual_review[:6],
        'evidence_by_dimension': evidence,
        'baseline_story': f"Baseline score was {baseline}. The hybrid score changed because motivation quality, personality signals, completeness, and AI-risk checks were added.",
    }


def score_candidate(candidate: Dict) -> Dict:
    skill_component, skill_reasons = skills_score(candidate)
    experience_component, experience_reasons = experience_score(candidate)
    tests_component, tests_reasons, tests_found = tests_score(candidate)
    motivation_component, motivation_reasons = motivation_score(candidate)
    personality_component, personality_raw, personality_reasons, personality_details = personality_score(candidate)
    completeness, missing_fields = data_completeness(candidate)
    has_pdf_only = bool(candidate.get('essay_file_name')) and not normalize_text(candidate.get('essay_text', ''))
    ai_risk, ai_reasons = ai_risk_score(candidate.get('essay_text', ''), has_pdf_only=has_pdf_only)
    ai_penalty = round((ai_risk / 100.0) * 10.0, 2)
    baseline = baseline_score_candidate(candidate)
    base_total = skill_component + experience_component + tests_component + motivation_component + personality_component
    total = round(max(0.0, min(100.0, base_total - ai_penalty)), 2)
    recommendation = band_recommendation(total)

    positives: List[str] = []
    cautions: List[str] = []
    positives.extend(skill_reasons[:2])
    positives.extend(experience_reasons[:2])
    positives.extend(tests_reasons[:1])
    positives.extend(motivation_reasons[:2])
    positives.extend(personality_reasons[:2])

    if ai_penalty > 0:
        cautions.append('AI-risk or text-quality signals reduced the final score')
    if not tests_found:
        cautions.append('No recognizable submitted tests were detected')
    if has_pdf_only:
        cautions.append('Motivation letter was submitted as PDF; semantic review needs human review')
    if completeness < 80:
        cautions.append(f'Profile is incomplete; missing fields: {", ".join(missing_fields[:4])}')
    if personality_component == 0:
        cautions.append('Personality stage was not completed or not scored')
    if motivation_component <= 2.0:
        cautions.append('Motivation letter was too weak, too generic, or not meaningful enough')

    human_expl = build_human_explanation(
        total=total,
        recommendation=recommendation,
        baseline=baseline,
        ai_penalty=ai_penalty,
        completeness=completeness,
        skill_component=skill_component,
        experience_component=experience_component,
        tests_component=tests_component,
        motivation_component=motivation_component,
        personality_component=personality_component,
        skill_reasons=skill_reasons,
        experience_reasons=experience_reasons,
        tests_reasons=tests_reasons,
        motivation_reasons=motivation_reasons,
        personality_reasons=personality_reasons,
        ai_reasons=ai_reasons,
        missing_fields=missing_fields,
        tests_found=tests_found,
        has_pdf_only=has_pdf_only,
    )

    return {
        'score_total': total,
        'baseline_score': baseline,
        'data_completeness': completeness,
        'ai_risk': ai_risk,
        'personality_raw_score': personality_raw,
        'recommendation': recommendation,
        'dimension_scores': {
            'skills': round(skill_component, 2),
            'experience': round(experience_component, 2),
            'tests': round(tests_component, 2),
            'motivation': round(motivation_component, 2),
            'personality': round(personality_component, 2),
            'ai_penalty': round(ai_penalty, 2),
        },
        'explanation': {
            'top_strengths': positives[:6],
            'cautions': cautions[:6],
            'score_story': human_expl['score_story'],
            'recommendation_story': human_expl['recommendation_story'],
            'what_helped': human_expl['what_helped'],
            'what_hurt': human_expl['what_hurt'],
            'strong_sides_human': human_expl['strong_sides'],
            'manual_review_human': human_expl['manual_review'],
            'evidence_by_dimension': human_expl['evidence_by_dimension'],
            'ai_risk_reasons': ai_reasons[:4],
            'baseline_comparison': {
                'baseline_score': baseline,
                'hybrid_delta': round(total - baseline, 2),
                'summary': 'Hybrid score extends the baseline with text quality, motivation meaning, Gallup-style personality responses, and AI-risk checks.',
                'human_summary': human_expl['baseline_story'],
            },
            'fairness': {
                'included_features': SCORING_INCLUDED_FIELDS,
                'excluded_features': SCORING_EXCLUDED_FIELDS,
                'human_in_the_loop': True,
                'location_or_demographics_used_for_scoring': False,
            },
            'data_quality': {
                'data_completeness': completeness,
                'missing_fields': missing_fields,
            },
            'detected_tests': tests_found,
            'personality_profile': personality_details,
        },
    }
