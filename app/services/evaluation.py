"""Quiz evaluation business logic."""

from datetime import datetime, timezone

from app.extensions import db
from app.models import Option, Question, Response, Result


def evaluate_submission(user_id, quiz, started_at, answers):
    """Create a result and response records for a submitted quiz."""
    if db.session.scalar(
        db.select(Result).where(
            Result.user_id == user_id,
            Result.quiz_id == quiz.id,
        )
    ):
        raise ValueError("This quiz has already been submitted.")

    submitted_at = datetime.now(timezone.utc)
    elapsed_seconds = (submitted_at - started_at).total_seconds()
    if elapsed_seconds > quiz.time_limit_minutes * 60:
        raise ValueError("The quiz time limit has expired.")

    score = 0
    total_marks = 0
    questions = list(quiz.questions)

    result = Result(
        user_id=user_id,
        quiz_id=quiz.id,
        score=0,
        total_marks=0,
        started_at=started_at,
        submitted_at=submitted_at,
    )
    db.session.add(result)
    db.session.flush()

    for question in questions:
        total_marks += question.marks
        selected_id = answers.get(f"question_{question.id}")
        selected_option = None
        if selected_id:
            try:
                option_id = int(selected_id)
            except (TypeError, ValueError):
                option_id = None
            if option_id is not None:
                selected_option = db.session.scalar(
                    db.select(Option).where(
                        Option.id == option_id,
                        Option.question_id == question.id,
                    )
                )
            if selected_option and selected_option.is_correct:
                score += question.marks
        db.session.add(Response(
            result_id=result.id,
            question_id=question.id,
            selected_option_id=selected_option.id if selected_option else None,
        ))
    result.score = score
    result.total_marks = total_marks
    db.session.commit()
    return result
