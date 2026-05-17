from __future__ import annotations

from copy import deepcopy
from typing import Dict, List

from .scoring import baseline_score_candidate, score_candidate

VALIDATION_CASES: List[Dict] = [
    {
        'name': 'Strong profile with tests and clear motivation',
        'expected_band': 'High priority for committee review',
        'candidate': {
            'full_name': 'Case A',
            'email': 'a@example.com',
            'phone': '+77000000001',
            'country': 'Kazakhstan',
            'country_code': 'kz',
            'city': 'Almaty',
            'consent': True,
            'preferred_language': 'en',
            'skills_text': 'Python, public speaking, research, English',
            'experience_text': 'I volunteered in a school club, mentored juniors, and organized a small hackathon team.',
            'tests_text': 'IELTS 7.5, SAT 1420',
            'essay_text': 'I want to study at inVision U because I want to build education tools for students in smaller towns. I already help juniors and I want stronger product and leadership training to scale that work.',
            'gallup_answers': ['A','A','B','A','C','A','A','B','A','A','A','B','A','B','A','A','A','A','B','A'],
        },
    },
    {
        'name': 'Generic motivation and weak profile',
        'expected_band': 'Low priority for current shortlist',
        'candidate': {
            'full_name': 'Case B',
            'email': 'b@example.com',
            'phone': '+77000000002',
            'country': 'Kazakhstan',
            'country_code': 'kz',
            'city': 'Taraz',
            'consent': True,
            'preferred_language': 'en',
            'skills_text': 'No',
            'experience_text': 'No',
            'tests_text': 'No',
            'essay_text': "I am highly motivated and passionate about making a difference in today's rapidly changing world. This opportunity will unlock my potential.",
            'gallup_answers': ['B','B','B','B','B','B','B','B','B','B','B','B','B','B','B','B','B','B','B','B'],
        },
    },
    {
        'name': 'Good experience, no tests, decent motivation',
        'expected_band': 'Recommend interview / shortlist review',
        'candidate': {
            'full_name': 'Case C',
            'email': 'c@example.com',
            'phone': '+77000000003',
            'country': 'Kazakhstan',
            'country_code': 'kz',
            'city': 'Shymkent',
            'consent': True,
            'preferred_language': 'en',
            'skills_text': 'Communication, debate, English',
            'experience_text': 'I volunteered in debate tournaments and mentored new club members.',
            'tests_text': 'No',
            'essay_text': 'I want to join inVision U to grow as a youth leader and build real projects for my community. I already help organize student activities and now I need stronger mentorship.',
            'gallup_answers': ['C','C','C','D','C','C','C','C','D','C','C','C','C','C','C','D','C','C','C','C'],
        },
    },
]


def excluded_field_invariance_check() -> Dict:
    base_candidate = {
        'full_name': 'Invariant Case',
        'email': 'base@example.com',
        'phone': '+77000001111',
        'country': 'Kazakhstan',
        'country_code': 'kz',
        'city': 'Almaty',
        'preferred_language': 'en',
        'consent': True,
        'skills_text': 'Python, research, English',
        'experience_text': 'I volunteered in a robotics club and mentored younger students.',
        'tests_text': 'IELTS 7.0, SAT 1380',
        'essay_text': 'I want to study at inVision U to build practical tools for students and become a stronger leader in my community.',
        'gallup_answers': ['A','B','A','B','A','B','A','B','A','B','A','B','A','B','A','B','A','B','A','B'],
    }
    variant = deepcopy(base_candidate)
    variant.update({
        'full_name': 'Other Person',
        'email': 'someone@else.org',
        'phone': '+551199999999',
        'country': 'Brazil',
        'country_code': 'other',
        'city': 'Sao Paulo',
        'preferred_language': 'ru',
    })
    score_a = score_candidate(base_candidate)
    score_b = score_candidate(variant)
    invariant = (
        score_a['score_total'] == score_b['score_total']
        and score_a['baseline_score'] == score_b['baseline_score']
        and score_a['recommendation'] == score_b['recommendation']
        and score_a['dimension_scores'] == score_b['dimension_scores']
    )
    return {
        'base_score': score_a['score_total'],
        'variant_score': score_b['score_total'],
        'base_recommendation': score_a['recommendation'],
        'variant_recommendation': score_b['recommendation'],
        'passed': invariant,
        'note': 'Changing Stage 1 fields (name, email, phone, language, country, city) must not change the score or recommendation.',
    }


def run_validation() -> Dict:
    rows = []
    expected_matches = 0
    hybrid_better_or_equal = 0
    for case in VALIDATION_CASES:
        hybrid = score_candidate(case['candidate'])
        baseline = baseline_score_candidate(case['candidate'])
        match = hybrid['recommendation'] == case['expected_band']
        if match:
            expected_matches += 1
        if hybrid['score_total'] >= baseline:
            hybrid_better_or_equal += 1
        rows.append(
            {
                'case': case['name'],
                'expected': case['expected_band'],
                'hybrid_recommendation': hybrid['recommendation'],
                'hybrid_score': hybrid['score_total'],
                'baseline_score': baseline,
                'match': match,
            }
        )
    fairness_check = excluded_field_invariance_check()
    return {
        'cases': rows,
        'fairness_check': fairness_check,
        'summary': {
            'num_cases': len(VALIDATION_CASES),
            'expected_band_match_rate': round(expected_matches / len(VALIDATION_CASES), 2),
            'hybrid_not_worse_than_baseline_rate': round(hybrid_better_or_equal / len(VALIDATION_CASES), 2),
            'excluded_field_invariance_passed': fairness_check['passed'],
            'note': 'Synthetic validation for hackathon demo only. Replace demo cases with real labeled data in production.',
        },
    }
