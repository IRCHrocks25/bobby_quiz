from django.contrib import admin
from .models import AssessmentSubmission


@admin.register(AssessmentSubmission)
class AssessmentSubmissionAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'client_name',
        'score',
        'tier',
        'submitted_at',
        'created_at',
    )
    list_filter = ('tier', 'created_at', 'submitted_at')
    search_fields = ('client_name', 'tier', 'tier_label', 'pdf_public_id')
    readonly_fields = ('created_at', 'updated_at')
