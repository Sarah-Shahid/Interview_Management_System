import io

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table

from app.schemas.feedback import FeedbackOut
from app.schemas.interview import InterviewOut


def render_feedback_pdf(interview: InterviewOut, feedback: FeedbackOut) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=LETTER)
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Tech Recruit - Feedback Report", styles["Title"]),
        Spacer(1, 12),
        Paragraph(f"Candidate: {interview.candidate_name}", styles["Normal"]),
        Paragraph(f"Role: {interview.role}", styles["Normal"]),
        Paragraph(f"Interviewer: {interview.interviewer_name}", styles["Normal"]),
        Paragraph(f"Overall rating: {feedback.overall_rating}", styles["Normal"]),
        Spacer(1, 12),
        Paragraph("Skill ratings", styles["Heading2"]),
    ]
    rows = [["Skill", "Rating"]] + [
        [skill, str(rating)] for skill, rating in feedback.skill_ratings.items()
    ]
    story.append(Table(rows))
    story.append(Spacer(1, 12))
    story.append(Paragraph("Strengths", styles["Heading2"]))
    story.append(Paragraph(", ".join(feedback.strengths) or "-", styles["Normal"]))
    story.append(Paragraph("Gaps", styles["Heading2"]))
    story.append(Paragraph(", ".join(feedback.gaps) or "-", styles["Normal"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph("Notes", styles["Heading2"]))
    for line in (feedback.final_text or "").splitlines():
        story.append(Paragraph(line or "&nbsp;", styles["Normal"]))

    doc.build(story)
    return buffer.getvalue()
