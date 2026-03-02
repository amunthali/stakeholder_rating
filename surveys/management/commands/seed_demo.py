"""
Management command: python manage.py seed_demo

Creates a demo Event with sections, questions, and 50 fake responses
so the dashboard has something to visualise immediately.
"""
import random
from datetime import date, timedelta, datetime
from django.core.management.base import BaseCommand
from django.utils import timezone
from surveys.models import (
    Answer, Event, Question, QuestionType, Response, Section, StakeholderType
)


STAKEHOLDERS = [s[0] for s in StakeholderType.choices]

SECTIONS = [
    {
        'title': 'Products & Innovation',
        'questions': [
            ('How would you rate the quality of products showcased?', QuestionType.STAR),
            ('The products are innovative and market-relevant.', QuestionType.LIKERT),
            ('How likely are you to use/purchase our products?', QuestionType.NPS),
        ]
    },
    {
        'title': 'Services Delivery',
        'questions': [
            ('How satisfied are you with our services?', QuestionType.STAR),
            ('Services were delivered professionally and on time.', QuestionType.LIKERT),
            ('Staff were helpful and knowledgeable.', QuestionType.STAR),
        ]
    },
    {
        'title': 'Research & Technology Transfer',
        'questions': [
            ('Research outputs meet industry needs.', QuestionType.LIKERT),
            ('How relevant is our technology to your sector?', QuestionType.STAR),
            ('Would you partner with us on research projects?', QuestionType.NPS),
        ]
    },
    {
        'title': 'Community Engagement',
        'questions': [
            ('The university contributes positively to the community.', QuestionType.LIKERT),
            ('How would you rate our community outreach programmes?', QuestionType.STAR),
        ]
    },
    {
        'title': 'Overall Experience',
        'questions': [
            ('Your overall satisfaction with this event/exhibition.', QuestionType.STAR),
            ('What could we improve? (open comment)', QuestionType.TEXT),
            ('Which best describes your main interest here?', QuestionType.CHOICE),
        ]
    },
]

CHOICE_OPTIONS = "Products\nServices\nResearch Partnerships\nRecruitment\nGeneral Interest"
OPEN_COMMENTS = [
    "Very impressed with the range of products on display.",
    "Would love to see more interactive demonstrations.",
    "The staff were extremely helpful and informative.",
    "More variety in the agricultural sector would be great.",
    "Excellent organisation. Will definitely return next year.",
    "Some stalls were understaffed during peak hours.",
    "Great to see local innovation being showcased.",
    "Would appreciate more digital/tech focused exhibits.",
    "",  # some blank
]


class Command(BaseCommand):
    help = 'Seeds the database with a demo event and 50 fake responses'

    def handle(self, *args, **options):
        self.stdout.write('🌱 Seeding demo data...')

        # Create event
        event, created = Event.objects.get_or_create(
            slug='harare-agri-show-2024',
            defaults={
                'name': 'Harare Agricultural Show 2024',
                'description': 'Annual showcase of university research, products & services at the Harare Agricultural Showgrounds.',
                'location': 'Harare Showgrounds, Harare',
                'start_date': date(2024, 8, 21),
                'end_date': date(2024, 8, 31),
                'is_active': True,
            }
        )
        if created:
            self.stdout.write(f'  ✓ Created event: {event.name}')
        else:
            self.stdout.write(f'  ℹ Event already exists, adding more responses...')

        # Create sections & questions
        all_questions = []
        for i, sec_data in enumerate(SECTIONS):
            section, _ = Section.objects.get_or_create(
                event=event, title=sec_data['title'],
                defaults={'order': i}
            )
            for j, (q_text, q_type) in enumerate(sec_data['questions']):
                q_kwargs = {'text': q_text, 'question_type': q_type, 'order': j}
                if q_type == QuestionType.CHOICE:
                    q_kwargs['choices'] = CHOICE_OPTIONS
                    q_kwargs['is_required'] = False
                elif q_type == QuestionType.TEXT:
                    q_kwargs['is_required'] = False
                question, _ = Question.objects.get_or_create(
                    section=section, text=q_text, defaults=q_kwargs
                )
                all_questions.append(question)

        self.stdout.write(f'  ✓ Created {len(all_questions)} questions across {len(SECTIONS)} sections')

        # Generate 50 responses spread over 10 days
        start_dt = datetime(2024, 8, 21, 8, 0, tzinfo=timezone.utc)
        responses_created = 0

        for _ in range(50):
            days_offset = random.randint(0, 9)
            hours_offset = random.randint(8, 18)
            submitted_at = start_dt + timedelta(days=days_offset, hours=hours_offset,
                                                minutes=random.randint(0, 59))
            stakeholder = random.choice(STAKEHOLDERS)

            response = Response.objects.create(
                event=event,
                stakeholder_type=stakeholder,
                name='',
                organisation='',
                email='',
                submitted_at=submitted_at,
            )

            answers = []
            for question in all_questions:
                if question.question_type == QuestionType.STAR:
                    # Slightly skewed positive
                    val = random.choices([1,2,3,4,5], weights=[2,5,15,40,38])[0]
                    answers.append(Answer(response=response, question=question,
                                          numeric_value=val, text_value=''))

                elif question.question_type == QuestionType.LIKERT:
                    val = random.choices([1,2,3,4,5], weights=[3,7,15,40,35])[0]
                    answers.append(Answer(response=response, question=question,
                                          numeric_value=val, text_value=''))

                elif question.question_type == QuestionType.NPS:
                    val = random.choices(range(11), weights=[1,1,1,2,3,5,8,10,20,25,24])[0]
                    answers.append(Answer(response=response, question=question,
                                          numeric_value=val, text_value=''))

                elif question.question_type == QuestionType.TEXT:
                    if random.random() > 0.3:
                        answers.append(Answer(response=response, question=question,
                                              text_value=random.choice(OPEN_COMMENTS)))

                elif question.question_type == QuestionType.CHOICE:
                    choice = random.choice(CHOICE_OPTIONS.splitlines())
                    answers.append(Answer(response=response, question=question,
                                          text_value=choice))

            Answer.objects.bulk_create(answers)
            responses_created += 1

        self.stdout.write(f'  ✓ Created {responses_created} demo responses')
        self.stdout.write(self.style.SUCCESS('\n✅ Demo data seeded successfully!'))
        self.stdout.write('   Run: python manage.py runserver')
        self.stdout.write('   Dashboard: http://localhost:8000/dashboard/')
