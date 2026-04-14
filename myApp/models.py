from django.db import models


class AssessmentSubmission(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    client_name = models.CharField(max_length=255, blank=True, default='')
    score = models.PositiveSmallIntegerField(default=0)
    tier = models.CharField(max_length=120, blank=True, default='')
    tier_label = models.CharField(max_length=120, blank=True, default='')
    section_scores = models.JSONField(default=list, blank=True)
    top_priorities = models.JSONField(default=list, blank=True)
    raw_answers = models.JSONField(default=dict, blank=True)
    payload = models.JSONField(default=dict, blank=True)
    pdf_url = models.URLField(blank=True, default='')
    pdf_public_id = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        score_text = f'{self.score}%' if self.score else 'No score'
        return f'AssessmentSubmission #{self.pk} - {self.client_name or "Unknown"} - {score_text}'
