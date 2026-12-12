from datetime import datetime, timedelta, timezone

import pytest

from app import create_app
from app.extensions import db
from app.models import Option, Question, Quiz, Result, User


@pytest.fixture()
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}",
        "SECRET_KEY": "test-secret",
    })
    yield app


@pytest.fixture()
def client(app):
    return app.test_client()


def create_users(app):
    with app.app_context():
        admin = User(name="Admin", email="admin@example.com", role="admin")
        admin.set_password("password123")
        student = User(name="Student", email="student@example.com", role="student")
        student.set_password("password123")
        db.session.add_all([admin, student])
        db.session.commit()
        return admin.id, student.id


def create_quiz(app):
    with app.app_context():
        quiz = Quiz(title="Python", description="Basics", time_limit_minutes=10,
                    is_published=True)
        question = Question(text="What is 2 + 2?", marks=5)
        quiz.questions.append(question)
        db.session.add_all([
            quiz,
            Option(question=question, text="3", is_correct=False),
            Option(question=question, text="4", is_correct=True),
        ])
        db.session.commit()
        return quiz.id, question.id


def login(client, email):
    return client.post("/auth/login", data={"email": email, "password": "password123"})


def test_password_is_hashed(app):
    create_users(app)
    with app.app_context():
        user = db.session.scalar(db.select(User).where(User.email == "student@example.com"))
        assert user.password_hash != "password123"
        assert user.check_password("password123")


def test_student_cannot_see_correct_answer_before_submit(app, client):
    create_users(app)
    quiz_id, _ = create_quiz(app)
    login(client, "student@example.com")
    response = client.get(f"/student/quizzes/{quiz_id}")
    assert response.status_code == 200
    assert b"\xe2\x80\x94 <strong>Correct</strong>" not in response.data


def test_student_submission_is_evaluated(app, client):
    create_users(app)
    quiz_id, question_id = create_quiz(app)
    login(client, "student@example.com")

    client.get(f"/student/quizzes/{quiz_id}")
    with app.app_context():
        option_id = db.session.scalar(
            db.select(Option.id).where(
                Option.question_id == question_id,
                Option.is_correct.is_(True),
            )
        )
    response = client.post(
        f"/student/quizzes/{quiz_id}/submit",
        data={f"question_{question_id}": str(option_id)},
    )
    assert response.status_code == 302
    with app.app_context():
        result = db.session.scalar(db.select(Result))
        assert result.score == 5
        assert result.total_marks == 5


def test_expired_submission_is_rejected(app, client):
    create_users(app)
    quiz_id, question_id = create_quiz(app)
    login(client, "student@example.com")
    client.get(f"/student/quizzes/{quiz_id}")

    with client.session_transaction() as session:
        session[f"quiz_started_{quiz_id}"] = (
            datetime.now(timezone.utc) - timedelta(minutes=11)
        ).isoformat()
    response = client.post(
        f"/student/quizzes/{quiz_id}/submit",
        data={f"question_{question_id}": "1"},
    )
    assert response.status_code == 302
    with app.app_context():
        assert db.session.scalar(db.select(Result)) is None
