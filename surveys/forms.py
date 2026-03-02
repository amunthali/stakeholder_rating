"""
Dynamic survey form built from Question objects.
Generates the correct widget for each QuestionType.
"""
from django import forms
from .models import QuestionType, StakeholderType


STAR_CHOICES = [(i, str(i)) for i in range(1, 6)]
LIKERT_CHOICES = [
    (1, '1 – Strongly Disagree'),
    (2, '2 – Disagree'),
    (3, '3 – Neutral'),
    (4, '4 – Agree'),
    (5, '5 – Strongly Agree'),
]
NPS_CHOICES = [(i, str(i)) for i in range(0, 11)]


class RespondentInfoForm(forms.Form):
    stakeholder_type = forms.ChoiceField(
        choices=StakeholderType.choices,
        label='I am a...',
        widget=forms.Select(attrs={'class': 'form-select form-select-lg'}),
    )
    name = forms.CharField(
        max_length=150,
        required=False,
        label='Your Name (optional)',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full Name'}),
    )
    organisation = forms.CharField(
        max_length=200,
        required=False,
        label='Organisation (optional)',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Company / Institution'}),
    )
    email = forms.EmailField(
        required=False,
        label='Email (optional)',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'your@email.com'}),
    )


class SurveyForm(forms.Form):
    """
    Dynamically built from a list of Question objects.
    Field names are "q_{question.id}".
    """

    def __init__(self, *args, questions=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.question_map = {}

        for question in (questions or []):
            field_name = f'q_{question.id}'
            self.question_map[field_name] = question

            if question.question_type == QuestionType.STAR:
                field = forms.ChoiceField(
                    label=question.text,
                    choices=STAR_CHOICES,
                    required=question.is_required,
                    widget=forms.RadioSelect(attrs={'class': 'star-radio'}),
                )

            elif question.question_type == QuestionType.LIKERT:
                field = forms.ChoiceField(
                    label=question.text,
                    choices=LIKERT_CHOICES,
                    required=question.is_required,
                    widget=forms.RadioSelect(attrs={'class': 'likert-radio'}),
                )

            elif question.question_type == QuestionType.NPS:
                field = forms.ChoiceField(
                    label=question.text,
                    choices=NPS_CHOICES,
                    required=question.is_required,
                    widget=forms.RadioSelect(attrs={'class': 'nps-radio'}),
                )

            elif question.question_type == QuestionType.TEXT:
                field = forms.CharField(
                    label=question.text,
                    required=question.is_required,
                    widget=forms.Textarea(attrs={
                        'class': 'form-control',
                        'rows': 3,
                        'placeholder': 'Please share your thoughts...',
                    }),
                )

            elif question.question_type == QuestionType.CHOICE:
                choices = [(c, c) for c in question.get_choices_list()]
                field = forms.ChoiceField(
                    label=question.text,
                    choices=choices,
                    required=question.is_required,
                    widget=forms.RadioSelect(attrs={'class': 'choice-radio'}),
                )

            else:
                continue

            self.fields[field_name] = field

    def get_answers(self):
        """Returns list of (question, numeric_value, text_value) tuples."""
        results = []
        for field_name, question in self.question_map.items():
            value = self.cleaned_data.get(field_name)
            if question.question_type in (
                QuestionType.STAR, QuestionType.LIKERT, QuestionType.NPS
            ):
                results.append((question, float(value) if value else None, ''))
            else:
                results.append((question, None, value or ''))
        return results
