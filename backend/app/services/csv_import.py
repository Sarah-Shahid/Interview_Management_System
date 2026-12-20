import csv
import io

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.constants import QUESTION_CATEGORIES, QUESTION_DIFFICULTIES
from app.models.question import Question
from app.models.question_skill import QuestionSkill
from app.repositories import question_repository
from app.schemas.question import CsvImportResult, QuestionCreate, RejectedRow

MAX_CSV_BYTES = 2 * 1024 * 1024
EXPECTED_HEADER = [
    "text",
    "category",
    "difficulty",
    "min_yoe",
    "max_yoe",
    "tags",
    "expected_points",
    "follow_ups",
    "estimated_minutes",
]


def _parse_int(value: str) -> int:
    return int(value.strip())


def import_csv(db: Session, raw: bytes) -> CsvImportResult:
    if len(raw) > MAX_CSV_BYTES:
        raise ValueError("CSV file exceeds the 2 MB limit.")

    text = raw.decode("utf-8")
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != EXPECTED_HEADER:
        raise ValueError(f"Header row must be exactly: {','.join(EXPECTED_HEADER)}")

    rejected: list[RejectedRow] = []
    imported = 0
    seen_texts = set()

    for row_number, row in enumerate(reader, start=1):
        try:
            tags = [t.strip() for t in row["tags"].split(";") if t.strip()]
            data = QuestionCreate(
                text=row["text"].strip(),
                category=row["category"].strip(),
                difficulty=row["difficulty"].strip(),
                min_yoe=_parse_int(row["min_yoe"]),
                max_yoe=_parse_int(row["max_yoe"]),
                tags=tags,
                expected_points=row["expected_points"].strip() or None,
                follow_ups=row["follow_ups"].strip() or None,
                estimated_minutes=_parse_int(row["estimated_minutes"]),
            )
            if data.category not in QUESTION_CATEGORIES:
                raise ValueError(f"category must be one of {QUESTION_CATEGORIES}")
            if data.difficulty not in QUESTION_DIFFICULTIES:
                raise ValueError(f"difficulty must be one of {QUESTION_DIFFICULTIES}")
        except (ValidationError, ValueError, KeyError) as exc:
            rejected.append(RejectedRow(row=row_number, reason=str(exc).splitlines()[0]))
            continue

        if data.text in seen_texts or question_repository.text_exists(db, data.text):
            rejected.append(RejectedRow(row=row_number, reason="Duplicate question text."))
            continue

        question = Question(
            text=data.text,
            category=data.category,
            difficulty=data.difficulty,
            min_yoe=data.min_yoe,
            max_yoe=data.max_yoe,
            expected_points=data.expected_points,
            follow_ups=data.follow_ups,
            estimated_minutes=data.estimated_minutes,
            active=True,
        )
        question.skills = [QuestionSkill(tech_stack_tag=t) for t in dict.fromkeys(tags)]
        question_repository.create(db, question)
        seen_texts.add(data.text)
        imported += 1

    db.commit()
    return CsvImportResult(imported=imported, rejected=rejected)
