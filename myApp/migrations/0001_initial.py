from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='AssessmentSubmission',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('submitted_at', models.DateTimeField(blank=True, null=True)),
                ('client_name', models.CharField(blank=True, default='', max_length=255)),
                ('score', models.PositiveSmallIntegerField(default=0)),
                ('tier', models.CharField(blank=True, default='', max_length=120)),
                ('tier_label', models.CharField(blank=True, default='', max_length=120)),
                ('section_scores', models.JSONField(blank=True, default=list)),
                ('top_priorities', models.JSONField(blank=True, default=list)),
                ('raw_answers', models.JSONField(blank=True, default=dict)),
                ('payload', models.JSONField(blank=True, default=dict)),
                ('pdf_url', models.URLField(blank=True, default='')),
                ('pdf_public_id', models.CharField(blank=True, default='', max_length=255)),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
    ]
