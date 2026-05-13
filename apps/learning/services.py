from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from apps.gamification.services import award_xp_once
from apps.learning.models import Choice, CourseEnrollment, LessonProgress, QuizAttempt


def _is_enrolled(*, user, course) -> bool:
    return CourseEnrollment.objects.filter(user=user, course=course).exists()


@transaction.atomic
def submit_quiz_attempt(*, user, quiz, posted_answers):
    """
    posted_answers: request.POST (QueryDict)
    Логика:
    1) score есептеу
    2) attempt жазу (әр тапсыру — тарих ретінде қалсын)
    3) passed болса:
       - course enrollment бар ма тексеру
       - lesson progress complete (бір рет)
       - XPEvent арқылы XP бір рет ғана (quiz_pass + lesson_complete)
    """

    # 0) basic prefetch (қызметтің ішінде тұрақты)
    questions = list(quiz.questions.prefetch_related("choices").all())
    total = len(questions)
    correct = 0

    normalized = {}

    for q in questions:
        raw = posted_answers.get(str(q.id), "")
        choice_id = int(raw) if str(raw).isdigit() else 0
        normalized[q.id] = choice_id

        if choice_id:
            # супер жылдам: дұрыс жауап бар-жоғын тексеру
            if Choice.objects.filter(id=choice_id, question=q, is_correct=True).exists():
                correct += 1

    score = int((correct / total) * 100) if total else 0
    passed = score >= quiz.pass_score

    attempt = QuizAttempt.objects.create(
        user=user,
        quiz=quiz,
        score_percent=score,
        is_passed=passed,
        answers=normalized,
    )

    # Егер өтпесе — тек attempt қалады
    if not passed:
        return attempt

    # 1) Enrollment gate: курсқа тіркелмесе — прогресс/XP бермейміз
    course = quiz.lesson.course
    if not _is_enrolled(user=user, course=course):
        return attempt

    # 2) Lesson progress — бір рет
    lp, _ = LessonProgress.objects.select_for_update().get_or_create(user=user, lesson=quiz.lesson)
    if not lp.is_completed:
        lp.is_completed = True
        lp.completed_at = timezone.now()
        lp.save(update_fields=["is_completed", "completed_at"])

        # optional: lesson completion XP (қаласаң 0 қылып тастаймыз)
        award_xp_once(
            user=user,
            source="lesson_complete",
            ref=f"lesson:{quiz.lesson.id}",
            amount=10,
        )

    # 3) Quiz XP — тек бір рет (қанша рет тапсырса да)
    award_xp_once(
        user=user,
        source="quiz_pass",
        ref=f"quiz:{quiz.id}",
        amount=int(quiz.xp_reward),
    )

    return attempt

@transaction.atomic
def submit_quiz_attempt(*, user, quiz, posted_answers):
    questions = list(quiz.questions.prefetch_related("choices").all())
    total = len(questions)
    correct = 0

    normalized: dict[int, int] = {}
    correct_choice_by_q: dict[int, int] = {}

    for q in questions:
        # HTML input name="{{ q.id }}"
        raw = posted_answers.get(str(q.id), "")
        choice_id = int(raw) if str(raw).isdigit() else 0
        normalized[q.id] = choice_id

        # correct choice id (1 ғана дұрыс деп есептейміз)
        c = next((x for x in q.choices.all() if x.is_correct), None)
        correct_choice_by_q[q.id] = c.id if c else 0

        if choice_id and correct_choice_by_q[q.id] and choice_id == correct_choice_by_q[q.id]:
            correct += 1

    score = int((correct / total) * 100) if total else 0
    passed = score >= int(quiz.pass_score)

    attempt = QuizAttempt.objects.create(
        user=user,
        quiz=quiz,
        score_percent=score,
        is_passed=passed,
        answers=normalized,
    )

    xp_awarded = False
    if passed:
        # lesson complete
        lp, _ = LessonProgress.objects.get_or_create(user=user, lesson=quiz.lesson)
        if not lp.is_completed:
            lp.is_completed = True
            lp.completed_at = timezone.now()
            lp.save(update_fields=["is_completed", "completed_at"])

        # XP бір рет қана (бір квиз үшін)
        xp_awarded = award_xp_once(
            user=user,
            source="quiz",
            ref=f"quiz:{quiz.id}:passed",
            amount=int(quiz.xp_reward),
        )

    return attempt, xp_awarded

# apps/learning/services.py
import secrets
from django.db import transaction
from apps.learning.models import CourseCertificate
from apps.learning.selectors import is_course_completed

def _new_code() -> str:
    return secrets.token_hex(8).upper()  # 16 chars

@transaction.atomic
def issue_certificate_if_completed(*, user, course):
    if not is_course_completed(user=user, course=course):
        return None

    cert = CourseCertificate.objects.filter(user=user, course=course).first()
    if cert:
        return cert

    # create new
    code = _new_code()
    # ensure uniqueness just in case
    while CourseCertificate.objects.filter(code=code).exists():
        code = _new_code()

    cert = CourseCertificate.objects.create(
        user=user,
        course=course,
        code=code,
    )
    return cert
