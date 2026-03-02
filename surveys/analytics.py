"""
Analytics engine for the dashboard.
Computes:
  - Response counts & trends
  - Satisfaction Index (SI) per section
  - Net Promoter Score (NPS)
  - Stakeholder breakdown
  - Question-level averages
  - Time-series response volume
"""
from django.db.models import Avg, Count, Q
from django.db.models.functions import TruncDate

from .models import Answer, Event, Question, QuestionType, Response, Section, StakeholderType


def _round(val, digits=2):
    return round(val, digits) if val is not None else None


def event_overview(event: Event) -> dict:
    """High-level KPIs for an event."""
    qs = Response.objects.filter(event=event)
    total = qs.count()

    # Average score across all numeric answers
    avg = Answer.objects.filter(
        response__event=event,
        numeric_value__isnull=False,
    ).aggregate(avg=Avg('numeric_value'))['avg']

    # Stakeholder breakdown
    breakdown = (
        qs.values('stakeholder_type')
          .annotate(count=Count('id'))
          .order_by('-count')
    )
    stakeholder_data = {
        'labels': [StakeholderType(r['stakeholder_type']).label for r in breakdown],
        'values': [r['count'] for r in breakdown],
    }

    return {
        'total_responses': total,
        'avg_score': _round(avg),
        'stakeholder_data': stakeholder_data,
    }


def nps_score(event: Event) -> dict:
    """
    Net Promoter Score from NPS-type questions.
    NPS = %Promoters (9-10) - %Detractors (0-6)
    Scaled here: promoters=5, passives=4, detractors=1-3 (from 1-5 NPS field if used)
    We support both 0-10 raw NPS and adapted 1-5 NPS.
    """
    answers = Answer.objects.filter(
        response__event=event,
        question__question_type=QuestionType.NPS,
        numeric_value__isnull=False,
    )
    total = answers.count()
    if total == 0:
        return {'score': None, 'promoters_pct': 0, 'passives_pct': 0, 'detractors_pct': 0, 'total': 0}

    # Determine scale
    max_val = answers.order_by('-numeric_value').values_list('numeric_value', flat=True).first() or 10

    if max_val <= 5:
        # Map 1-5 → detractors:1-2, passives:3, promoters:4-5
        promoters = answers.filter(numeric_value__gte=4).count()
        passives = answers.filter(numeric_value=3).count()
        detractors = answers.filter(numeric_value__lte=2).count()
    else:
        # Standard 0-10
        promoters = answers.filter(numeric_value__gte=9).count()
        passives = answers.filter(numeric_value__in=[7, 8]).count()
        detractors = answers.filter(numeric_value__lte=6).count()

    score = round(((promoters - detractors) / total) * 100)

    return {
        'score': score,
        'promoters_pct': round(promoters / total * 100),
        'passives_pct': round(passives / total * 100),
        'detractors_pct': round(detractors / total * 100),
        'total': total,
    }


def satisfaction_index(event: Event) -> list:
    """
    Satisfaction Index per section.
    SI = (avg_score / max_possible) * 100  →  percentage
    Returns list of {section, avg, index, response_count}
    """
    results = []
    for section in Section.objects.filter(event=event).prefetch_related('questions'):
        question_ids = section.questions.filter(
            question_type__in=[QuestionType.STAR, QuestionType.LIKERT, QuestionType.NPS]
        ).values_list('id', flat=True)

        if not question_ids:
            continue

        agg = Answer.objects.filter(
            response__event=event,
            question_id__in=question_ids,
            numeric_value__isnull=False,
        ).aggregate(avg=Avg('numeric_value'), count=Count('id'))

        avg = agg['avg']
        if avg is None:
            continue

        # Determine max based on question types in section
        has_nps = section.questions.filter(question_type=QuestionType.NPS).exists()
        max_score = 10 if has_nps else 5
        si = round((avg / max_score) * 100, 1)

        results.append({
            'section': section.title,
            'avg': _round(avg),
            'index': si,
            'response_count': agg['count'],
        })

    return results


def question_averages(event: Event) -> list:
    """Per-question average scores for numeric questions."""
    questions = Question.objects.filter(
        section__event=event,
        question_type__in=[QuestionType.STAR, QuestionType.LIKERT, QuestionType.NPS]
    ).select_related('section')

    results = []
    for q in questions:
        agg = q.answers.filter(
            response__event=event,
            numeric_value__isnull=False
        ).aggregate(avg=Avg('numeric_value'), count=Count('id'))

        results.append({
            'question_id': q.id,
            'section': q.section.title,
            'question': q.text,
            'avg': _round(agg['avg']),
            'count': agg['count'],
            'type': q.question_type,
        })

    return results


def response_trend(event: Event) -> dict:
    """Daily response counts for time-series chart."""
    trend = (
        Response.objects.filter(event=event)
        .annotate(day=TruncDate('submitted_at'))
        .values('day')
        .annotate(count=Count('id'))
        .order_by('day')
    )
    return {
        'labels': [str(r['day']) for r in trend],
        'values': [r['count'] for r in trend],
    }


def stakeholder_scores(event: Event) -> dict:
    """Average score broken down by stakeholder type."""
    rows = (
        Answer.objects.filter(
            response__event=event,
            numeric_value__isnull=False,
        )
        .values('response__stakeholder_type')
        .annotate(avg=Avg('numeric_value'))
        .order_by('response__stakeholder_type')
    )
    labels = []
    values = []
    for r in rows:
        labels.append(StakeholderType(r['response__stakeholder_type']).label)
        values.append(_round(r['avg']))
    return {'labels': labels, 'values': values}


def choice_distribution(question: Question) -> dict:
    """For CHOICE questions: count per choice option."""
    if question.question_type != QuestionType.CHOICE:
        return {}
    options = question.get_choices_list()
    dist = {}
    for opt in options:
        dist[opt] = question.answers.filter(text_value__iexact=opt).count()
    return dist


def full_dashboard_data(event: Event) -> dict:
    """Aggregate everything needed for the dashboard in one call."""
    return {
        'event': event,
        'overview': event_overview(event),
        'nps': nps_score(event),
        'satisfaction_indices': satisfaction_index(event),
        'question_averages': question_averages(event),
        'trend': response_trend(event),
        'stakeholder_scores': stakeholder_scores(event),
    }
