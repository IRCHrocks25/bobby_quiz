import io
import json
import re
from datetime import datetime

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import AssessmentSubmission


def home(request):
    return render(request, 'index.html')


def _safe_filename_part(value):
    cleaned = re.sub(r'[^a-zA-Z0-9_-]+', '-', (value or '').strip())
    return cleaned.strip('-') or 'submission'


def _generate_pdf_bytes(report):
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
    except ImportError as exc:
        raise RuntimeError('reportlab is not installed') from exc

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    y = height - 50
    line_height = 16

    def write_line(text, size=11, bold=False, gap=0):
        nonlocal y
        if y < 50:
            pdf.showPage()
            y = height - 50
        font = 'Helvetica-Bold' if bold else 'Helvetica'
        pdf.setFont(font, size)
        pdf.drawString(50, y, text)
        y -= (line_height + gap)

    write_line('AI Readiness Report Submission', size=14, bold=True, gap=6)
    write_line(f"Client: {report.get('client_name') or 'Unknown'}")
    write_line(f"Saved at: {report.get('savedAt') or timezone.now().isoformat()}")
    write_line(f"Score: {report.get('score', 0)}%", bold=True)
    write_line(f"Tier: {report.get('tier', '')} ({report.get('tierLabel', '')})")
    write_line('', gap=4)

    write_line('Section Scores', bold=True)
    for section in report.get('sectionScores', []):
        write_line(f"- {section.get('section', 'Section')}: {section.get('percent', 0)}%")

    write_line('', gap=4)
    write_line('Top Priorities', bold=True)
    for idx, rec in enumerate(report.get('topPriorities', []), 1):
        label = rec.get('label', f'Priority {idx}')
        text = rec.get('text', '')
        write_line(f"{idx}. {label}", bold=True)
        for chunk in [text[i:i + 95] for i in range(0, len(text), 95)] or ['']:
            write_line(f"   {chunk}")

    write_line('', gap=4)
    question_answers = report.get('questionAnswers') or []
    if question_answers:
        write_line('Question & Answer Transcript', bold=True)
        current_section = ''
        for item in question_answers:
            section_name = item.get('sectionName', 'Section')
            question_text = item.get('question', '')
            answer_text = item.get('answer', 'Not answered')
            question_no = item.get('questionNumber', '')

            if section_name != current_section:
                current_section = section_name
                write_line('', gap=3)
                write_line(section_name, bold=True)

            write_line(f"Q{question_no}: {question_text}", bold=True)
            for chunk in [answer_text[i:i + 95] for i in range(0, len(answer_text), 95)] or ['']:
                write_line(f"A: {chunk}")
            write_line('', gap=1)
    else:
        write_line('Raw Answers Snapshot', bold=True)
        raw_answers_text = json.dumps(report.get('rawAnswers', {}), ensure_ascii=True)
        for chunk in [raw_answers_text[i:i + 95] for i in range(0, len(raw_answers_text), 95)]:
            write_line(chunk)

    pdf.save()
    buffer.seek(0)
    return buffer.getvalue()


def _upload_pdf_to_cloudinary(pdf_bytes, filename):
    try:
        import cloudinary
        import cloudinary.uploader
    except ImportError as exc:
        raise RuntimeError('cloudinary package is not installed') from exc

    cloud_name = getattr(settings, 'CLOUDINARY_CLOUD_NAME', '')
    api_key = getattr(settings, 'CLOUDINARY_API_KEY', '')
    api_secret = getattr(settings, 'CLOUDINARY_API_SECRET', '')

    if not cloud_name or not api_key or not api_secret:
        raise RuntimeError('Cloudinary credentials are missing in settings')

    cloudinary.config(
        cloud_name=cloud_name,
        api_key=api_key,
        api_secret=api_secret,
        secure=True,
    )

    uploaded = cloudinary.uploader.upload(
        io.BytesIO(pdf_bytes),
        resource_type='raw',
        folder='ai-readiness-reports',
        public_id=f"{filename}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
        format='pdf',
    )
    return uploaded.get('secure_url', ''), uploaded.get('public_id', '')


@csrf_exempt
@require_POST
def submit_assessment(request):
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (TypeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'Invalid JSON payload'}, status=400)

    client_name = (payload.get('clientName') or '').strip()
    try:
        score = int(payload.get('score') or 0)
    except (TypeError, ValueError):
        score = 0
    tier = payload.get('tier') or ''
    tier_label = payload.get('tierLabel') or ''
    section_scores = payload.get('sectionScores') or []
    top_priorities = payload.get('topPriorities') or []
    raw_answers = payload.get('rawAnswers') or {}
    question_answers = payload.get('questionAnswers') or []

    submission = AssessmentSubmission.objects.create(
        submitted_at=timezone.now(),
        client_name=client_name,
        score=max(0, min(score, 100)),
        tier=tier,
        tier_label=tier_label,
        section_scores=section_scores,
        top_priorities=top_priorities,
        raw_answers=raw_answers,
        payload=payload,
    )

    cloudinary_url = ''
    try:
        report_payload = {
            'client_name': submission.client_name,
            'savedAt': timezone.now().isoformat(),
            'score': submission.score,
            'tier': submission.tier,
            'tierLabel': submission.tier_label,
            'sectionScores': submission.section_scores,
            'topPriorities': submission.top_priorities,
            'rawAnswers': submission.raw_answers,
            'questionAnswers': question_answers,
        }
        pdf_bytes = _generate_pdf_bytes(report_payload)
        file_slug = _safe_filename_part(submission.client_name or f'submission-{submission.id}')
        cloudinary_url, public_id = _upload_pdf_to_cloudinary(pdf_bytes, file_slug)
        submission.pdf_url = cloudinary_url
        submission.pdf_public_id = public_id
        submission.save(update_fields=['pdf_url', 'pdf_public_id', 'updated_at'])
    except Exception as exc:
        return JsonResponse({
            'ok': True,
            'saved': True,
            'submission_id': submission.id,
            'pdf_uploaded': False,
            'warning': str(exc),
        })

    return JsonResponse({
        'ok': True,
        'saved': True,
        'submission_id': submission.id,
        'pdf_uploaded': bool(cloudinary_url),
        'pdf_url': cloudinary_url,
    })
