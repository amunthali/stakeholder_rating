"""
Views:
  - landing            GET  /
  - survey_form        GET/POST /survey/<slug>/
  - thankyou           GET  /survey/thankyou/
  - dashboard          GET  /dashboard/               (login required)
  - dashboard_event    GET  /dashboard/<slug>/        (login required)
  - export_csv         GET  /dashboard/<slug>/export/ (login required)
"""
import csv
import json
from datetime import date

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .analytics import full_dashboard_data
from .forms import RespondentInfoForm, SurveyForm
from .models import Answer, Event, Question, Response, Section


# ─────────────────────────────────────────────
# PUBLIC — SURVEY FLOW
# ─────────────────────────────────────────────

def landing(request):
    """Show list of active events for respondent to choose from."""
    events = Event.objects.filter(is_active=True).order_by('-start_date')
    return render(request, 'surveys/landing.html', {'events': events})


def survey_form(request, slug):
    """
    Two-phase form:
      GET  → Show respondent info + all questions
      POST → Validate, save Response + Answers, redirect to thankyou
    """
    event = get_object_or_404(Event, slug=slug, is_active=True)
    sections = Section.objects.filter(event=event).prefetch_related('questions')

    all_questions = []
    for section in sections:
        all_questions.extend(section.questions.all())

    if request.method == 'POST':
        info_form = RespondentInfoForm(request.POST)
        survey = SurveyForm(request.POST, questions=all_questions)

        if info_form.is_valid() and survey.is_valid():
            # Create Response
            response = Response.objects.create(
                event=event,
                stakeholder_type=info_form.cleaned_data['stakeholder_type'],
                name=info_form.cleaned_data.get('name', ''),
                organisation=info_form.cleaned_data.get('organisation', ''),
                email=info_form.cleaned_data.get('email', ''),
                ip_address=_get_client_ip(request),
                submitted_at=timezone.now(),
            )

            # Save Answers
            answer_objects = []
            for question, numeric_value, text_value in survey.get_answers():
                answer_objects.append(Answer(
                    response=response,
                    question=question,
                    numeric_value=numeric_value,
                    text_value=text_value,
                ))
            Answer.objects.bulk_create(answer_objects)

            return redirect('thankyou')
    else:
        info_form = RespondentInfoForm()
        survey = SurveyForm(questions=all_questions)

    return render(request, 'surveys/survey.html', {
        'event': event,
        'sections': sections,
        'info_form': info_form,
        'survey': survey,
    })


def thankyou(request):
    return render(request, 'surveys/thankyou.html')


# ─────────────────────────────────────────────
# ADMIN — DASHBOARD
# ─────────────────────────────────────────────

@login_required
def dashboard(request):
    """Event selector / overview dashboard."""
    events = Event.objects.all().order_by('-start_date')
    # If only one event, redirect straight to it
    if events.count() == 1:
        return redirect('dashboard_event', slug=events.first().slug)
    return render(request, 'dashboard/event_list.html', {'events': events})


@login_required
def dashboard_event(request, slug):
    """Full analytics dashboard for a specific event."""
    event = get_object_or_404(Event, slug=slug)
    data = full_dashboard_data(event)

    # Serialize chart data to JSON for the template
    ctx = {
        **data,
        'all_events': Event.objects.all().order_by('-start_date'),
        # JSON blobs for Chart.js
        'stakeholder_json': json.dumps(data['overview']['stakeholder_data']),
        'trend_json': json.dumps(data['trend']),
        'stakeholder_scores_json': json.dumps(data['stakeholder_scores']),
        'si_json': json.dumps({
            'labels': [r['section'] for r in data['satisfaction_indices']],
            'values': [r['index'] for r in data['satisfaction_indices']],
        }),
    }
    return render(request, 'dashboard/dashboard.html', ctx)


@login_required
def export_csv(request, slug):
    """Export raw response data as CSV."""
    event = get_object_or_404(Event, slug=slug)
    questions = Question.objects.filter(section__event=event).order_by('section__order', 'order')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{event.slug}-responses.csv"'

    writer = csv.writer(response)

    # Header row
    header = ['Submitted At', 'Stakeholder Type', 'Name', 'Organisation', 'Email']
    for q in questions:
        header.append(q.text[:50])
    writer.writerow(header)

    # Data rows
    for resp in event.responses.all().prefetch_related('answers__question'):
        row = [
            resp.submitted_at.strftime('%Y-%m-%d %H:%M'),
            resp.get_stakeholder_type_display(),
            resp.name,
            resp.organisation,
            resp.email,
        ]
        answer_map = {a.question_id: a for a in resp.answers.all()}
        for q in questions:
            a = answer_map.get(q.id)
            if a:
                row.append(a.numeric_value if a.numeric_value is not None else a.text_value)
            else:
                row.append('')
        writer.writerow(row)

    return response


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def _get_client_ip(request):
    x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded:
        return x_forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')
