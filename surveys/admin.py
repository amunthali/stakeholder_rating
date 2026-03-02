from django.contrib import admin
from django.utils.html import format_html
from .models import Event, Section, Question, Response, Answer


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1
    fields = ('text', 'question_type', 'is_required', 'order', 'choices')
    ordering = ('order',)


class SectionInline(admin.StackedInline):
    model = Section
    extra = 1
    show_change_link = True
    ordering = ('order',)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'start_date', 'end_date', 'is_active', 'total_responses', 'avg_score_display')
    list_filter = ('is_active',)
    search_fields = ('name', 'location')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [SectionInline]
    date_hierarchy = 'start_date'

    def total_responses(self, obj):
        return obj.responses.count()
    total_responses.short_description = 'Responses'

    def avg_score_display(self, obj):
        score = obj.avg_overall_score
        if score is None:
            return '—'
        color = '#28a745' if score >= 4 else '#ffc107' if score >= 3 else '#dc3545'
        return format_html('<span style="color:{}; font-weight:bold;">{}/5</span>', color, score)
    avg_score_display.short_description = 'Avg Score'


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ('title', 'event', 'order')
    list_filter = ('event',)
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('text', 'section', 'question_type', 'is_required', 'order')
    list_filter = ('question_type', 'section__event')
    search_fields = ('text',)


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 0
    readonly_fields = ('question', 'numeric_value', 'text_value')
    can_delete = False


@admin.register(Response)
class ResponseAdmin(admin.ModelAdmin):
    list_display = ('event', 'stakeholder_type', 'name', 'organisation', 'submitted_at', 'overall_score')
    list_filter = ('event', 'stakeholder_type', 'submitted_at')
    search_fields = ('name', 'organisation', 'email')
    readonly_fields = ('submitted_at', 'ip_address')
    inlines = [AnswerInline]
    date_hierarchy = 'submitted_at'

    def overall_score(self, obj):
        score = obj.overall_score
        return f'{score}/5' if score else '—'
    overall_score.short_description = 'Score'
