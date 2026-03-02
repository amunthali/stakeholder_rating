"""
Models for the University Stakeholder Rating System.

Entity hierarchy:
  Event (TradeShow/AgriculturalShow)
    └── Section (grouping of questions, e.g. "Products", "Services")
          └── Question (individual survey question)
                └── Answer  ← belongs to a Response
  Response (one per stakeholder submission, linked to Event)
"""
from django.db import models
from django.utils.text import slugify
from django.utils import timezone


class StakeholderType(models.TextChoices):
    ALUMNI = 'alumni', 'Alumni'
    BUSINESS = 'business', 'Business'
    INDUSTRY = 'industry', 'Industry'
    COMMUNITY = 'community', 'Community'
    GOVERNMENT = 'government', 'Government'
    OTHER = 'other', 'Other'


class QuestionType(models.TextChoices):
    STAR = 'star', 'Star Rating (1-5)'
    LIKERT = 'likert', 'Likert Scale (1-5 Agree)'
    NPS = 'nps', 'Net Promoter Score (0-10)'
    TEXT = 'text', 'Open Text'
    CHOICE = 'choice', 'Multiple Choice'


# ─────────────────────────────────────────────
# EVENT
# ─────────────────────────────────────────────
class Event(models.Model):
    name = models.CharField(max_length=200, help_text="e.g. Harare Agricultural Show 2024")
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True, help_text="Only active events accept submissions")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_date']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    @property
    def total_responses(self):
        return self.responses.count()

    @property
    def avg_overall_score(self):
        """Average of all numeric answers for this event."""
        from django.db.models import Avg
        result = Answer.objects.filter(
            response__event=self,
            numeric_value__isnull=False
        ).aggregate(avg=Avg('numeric_value'))
        val = result['avg']
        return round(val, 2) if val else None


# ─────────────────────────────────────────────
# SECTION
# ─────────────────────────────────────────────
class Section(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='sections')
    title = models.CharField(max_length=150, help_text="e.g. Products, Services, Staff")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.event.name} — {self.title}"


# ─────────────────────────────────────────────
# QUESTION
# ─────────────────────────────────────────────
class Question(models.Model):
    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name='questions')
    text = models.CharField(max_length=500)
    question_type = models.CharField(max_length=20, choices=QuestionType.choices, default=QuestionType.STAR)
    # For CHOICE type: pipe-separated options e.g. "Excellent|Good|Average|Poor"
    choices = models.TextField(blank=True, help_text="For Multiple Choice: one option per line")
    is_required = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"[{self.get_question_type_display()}] {self.text[:60]}"

    def get_choices_list(self):
        if self.choices:
            return [c.strip() for c in self.choices.splitlines() if c.strip()]
        return []


# ─────────────────────────────────────────────
# RESPONSE (one per submission)
# ─────────────────────────────────────────────
class Response(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='responses')
    stakeholder_type = models.CharField(max_length=20, choices=StakeholderType.choices)
    # Optional respondent info
    name = models.CharField(max_length=150, blank=True)
    organisation = models.CharField(max_length=200, blank=True)
    email = models.EmailField(blank=True)
    submitted_at = models.DateTimeField(default=timezone.now)
    # Store IP for basic dedup (not PII-critical)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ['-submitted_at']

    def __str__(self):
        return f"{self.get_stakeholder_type_display()} response to {self.event} @ {self.submitted_at:%Y-%m-%d %H:%M}"

    @property
    def overall_score(self):
        from django.db.models import Avg
        result = self.answers.filter(numeric_value__isnull=False).aggregate(avg=Avg('numeric_value'))
        val = result['avg']
        return round(val, 2) if val else None


# ─────────────────────────────────────────────
# ANSWER
# ─────────────────────────────────────────────
class Answer(models.Model):
    response = models.ForeignKey(Response, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers')
    # Numeric value for rating/Likert/NPS questions
    numeric_value = models.FloatField(null=True, blank=True)
    # Text value for open text and choice questions
    text_value = models.TextField(blank=True)

    class Meta:
        unique_together = ('response', 'question')

    def __str__(self):
        val = self.numeric_value if self.numeric_value is not None else self.text_value
        return f"Q{self.question_id}: {val}"
