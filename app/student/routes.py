"""Student routes for taking quizzes and viewing results."""

from datetime import datetime, timezone

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from app.decorators import student_required
from app.extensions import db
from app.models import Quiz, Result
from app.services.evaluation import evaluate_submission

student_bp = Blueprint("student", __name__, url_prefix="/student")


@student_bp.route("/")
@student_required
def dashboard():
    quizzes = db.session.scalars(
        db.select(Quiz).where(Quiz.is_published.is_(True)).order_by(Quiz.created_at.desc())
    ).all()
    submitted_quiz_ids = set(db.session.scalars(
        db.select(Result.quiz_id).where(Result.user_id == session["user_id"])
    ).all())
    return render_template(
        "student/dashboard.html",
        quizzes=quizzes,
        submitted_quiz_ids=submitted_quiz_ids,
    )


@student_bp.route("/quizzes/<int:quiz_id>")
@student_required
def take_quiz(quiz_id):
    quiz = db.session.get(Quiz, quiz_id)
    if quiz is None or not quiz.is_published:
        abort(404)

    existing = db.session.scalar(
        db.select(Result).where(
            Result.quiz_id == quiz.id,
            Result.user_id == session["user_id"],
        )
    )
    if existing:
        return redirect(url_for("student.result", result_id=existing.id))

    attempt_key = f"quiz_started_{quiz.id}"
    if attempt_key not in session:
        session[attempt_key] = datetime.now(timezone.utc).isoformat()
    started_at = datetime.fromisoformat(session[attempt_key])
    elapsed = (datetime.now(timezone.utc) - started_at).total_seconds()
    remaining = max(0, quiz.time_limit_minutes * 60 - int(elapsed))

    if remaining == 0:
        flash("The quiz time limit has expired.", "error")
        return redirect(url_for("student.dashboard"))

    return render_template("student/quiz.html", quiz=quiz, remaining=remaining)


@student_bp.route("/quizzes/<int:quiz_id>/submit", methods=["POST"])
@student_required
def submit_quiz(quiz_id):
    quiz = db.session.get(Quiz, quiz_id)
    if quiz is None or not quiz.is_published:
        abort(404)

    attempt_key = f"quiz_started_{quiz.id}"
    if attempt_key not in session:
        flash("Start the quiz before submitting it.", "error")
        return redirect(url_for("student.take_quiz", quiz_id=quiz.id))

    try:
        started_at = datetime.fromisoformat(session[attempt_key])
        result = evaluate_submission(
            session["user_id"],
            quiz,
            started_at,
            request.form,
        )
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc), "error")
        return redirect(url_for("student.dashboard"))

    session.pop(attempt_key, None)
    flash("Quiz submitted.", "success")
    return redirect(url_for("student.result", result_id=result.id))


@student_bp.route("/results/<int:result_id>")
@student_required
def result(result_id):
    result = db.session.get(Result, result_id)
    if result is None:
        abort(404)
    if result.user_id != session["user_id"]:
        abort(403)
    return render_template("student/result.html", result=result)
