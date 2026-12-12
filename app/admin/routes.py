"""Admin routes for quiz and question management."""

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.decorators import admin_required
from app.extensions import db
from app.models import Option, Question, Quiz, Result

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@admin_required
def dashboard():
    quizzes = db.session.scalars(db.select(Quiz).order_by(Quiz.created_at.desc())).all()
    return render_template("admin/dashboard.html", quizzes=quizzes)


@admin_bp.route("/quizzes/create", methods=["GET", "POST"])
@admin_required
def create_quiz():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        try:
            time_limit = int(request.form.get("time_limit", ""))
        except (TypeError, ValueError):
            time_limit = 0

        if not title or len(title) > 200:
            flash("Title must be between 1 and 200 characters.", "error")
        elif time_limit < 1 or time_limit > 180:
            flash("Time limit must be between 1 and 180 minutes.", "error")
        else:
            quiz = Quiz(title=title, description=description,
                        time_limit_minutes=time_limit)
            db.session.add(quiz)
            db.session.commit()
            flash("Quiz created.", "success")
            return redirect(url_for("admin.quiz_detail", quiz_id=quiz.id))

    return render_template("admin/quiz_form.html")


@admin_bp.route("/quizzes/<int:quiz_id>")
@admin_required
def quiz_detail(quiz_id):
    quiz = db.session.get(Quiz, quiz_id)
    if quiz is None:
        abort(404)
    return render_template("admin/quiz_detail.html", quiz=quiz)


@admin_bp.route("/quizzes/<int:quiz_id>/questions/add", methods=["POST"])
@admin_required
def add_question(quiz_id):
    quiz = db.session.get(Quiz, quiz_id)
    if quiz is None:
        abort(404)
    if quiz.is_published:
        flash("Published quizzes cannot be edited.", "error")
        return redirect(url_for("admin.quiz_detail", quiz_id=quiz.id))

    text = request.form.get("text", "").strip()
    try:
        marks = int(request.form.get("marks", ""))
    except (TypeError, ValueError):
        marks = 0
    option_texts = [request.form.get(f"option_{i}", "").strip() for i in range(1, 5)]
    correct_index = request.form.get("correct")

    if not text or len(text) > 2000:
        flash("Question text must be between 1 and 2000 characters.", "error")
    elif marks < 1 or marks > 100:
        flash("Marks must be between 1 and 100.", "error")
    elif any(not option for option in option_texts):
        flash("All four options are required.", "error")
    elif correct_index not in {"1", "2", "3", "4"}:
        flash("Choose the correct option.", "error")
    else:
        question = Question(quiz=quiz, text=text, marks=marks)
        db.session.add(question)
        db.session.flush()
        for index, option_text in enumerate(option_texts, start=1):
            db.session.add(Option(
                question=question,
                text=option_text,
                is_correct=(correct_index == str(index)),
            ))
        db.session.commit()
        flash("Question added.", "success")

    return redirect(url_for("admin.quiz_detail", quiz_id=quiz.id))


@admin_bp.route("/quizzes/<int:quiz_id>/publish", methods=["POST"])
@admin_required
def publish_quiz(quiz_id):
    quiz = db.session.get(Quiz, quiz_id)
    if quiz is None:
        abort(404)
    if not quiz.questions:
        flash("Add at least one question before publishing.", "error")
    else:
        quiz.is_published = True
        db.session.commit()
        flash("Quiz published.", "success")
    return redirect(url_for("admin.quiz_detail", quiz_id=quiz.id))


@admin_bp.route("/quizzes/<int:quiz_id>/results")
@admin_required
def quiz_results(quiz_id):
    quiz = db.session.get(Quiz, quiz_id)
    if quiz is None:
        abort(404)
    results = db.session.scalars(
        db.select(Result).where(Result.quiz_id == quiz.id).order_by(Result.score.desc())
    ).all()
    return render_template("admin/results.html", quiz=quiz, results=results)
