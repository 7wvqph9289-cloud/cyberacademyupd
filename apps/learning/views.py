from __future__ import annotations

import re
from typing import Any

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST, require_http_methods

from apps.gamification.selectors import leaderboard_qs
from apps.gamification.services import award_xp_once
from apps.learning.models import Lesson, LessonProgress, Quiz
from apps.learning.phish_data import PHISH_SCENARIOS
from apps.learning.selectors import course_detail, course_list_qs
from apps.learning.services import submit_quiz_attempt
from apps.learning.triage_data import TRIAGE_SCENARIOS
from apps.learning.url_data import URL_SCENARIOS


# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------

def _unpack_attempt(res):
    """
    submit_quiz_attempt() қайтаруы мүмкін:
      - attempt
      - (attempt, xp_awarded)
      - (attempt, xp_awarded, ...)
    """
    xp_awarded = False
    attempt = res
    if isinstance(res, tuple):
        attempt = res[0] if len(res) else None
        xp_awarded = bool(res[1]) if len(res) >= 2 else False
    return attempt, xp_awarded


def _build_correct_map(quiz: Quiz) -> dict[int, int | None]:
    """
    {question_id: correct_choice_id}
    """
    correct_map: dict[int, int | None] = {}
    for q in quiz.questions.all():
        correct = next((c for c in q.choices.all() if c.is_correct), None)
        correct_map[q.id] = correct.id if correct else None
    return correct_map


# ---------------------------------------------------------
# Pages
# ---------------------------------------------------------

def home(request):
    courses = course_list_qs()[:6]
    return render(request, "learning/home.html", {"courses": courses})


def course_list(request):
    courses = course_list_qs()
    return render(request, "learning/course_list.html", {"courses": courses})


def course_page(request, slug: str):
    course, progress_map = course_detail(slug=slug, user=request.user)

    lessons = list(course.lessons.all())
    total_lessons = len(lessons)

    completed_lessons = 0
    if request.user.is_authenticated:
        completed_lessons = sum(1 for l in lessons if progress_map.get(l.id))

    progress_percent = int((completed_lessons / total_lessons) * 100) if total_lessons else 0

    next_lesson = None
    if total_lessons:
        if request.user.is_authenticated:
            next_lesson = next((l for l in lessons if not progress_map.get(l.id)), None)
        else:
            next_lesson = lessons[0]

    return render(
        request,
        "learning/course_detail.html",
        {
            "course": course,
            "progress_map": progress_map,
            "total_lessons": total_lessons,
            "completed_lessons": completed_lessons,
            "progress_percent": progress_percent,
            "next_lesson": next_lesson,
        },
    )


def lesson_detail(request, course_slug: str, lesson_slug: str):
    lesson = get_object_or_404(
        Lesson.objects.select_related("course").prefetch_related("quiz__questions__choices"),
        course__slug=course_slug,
        slug=lesson_slug,
        course__is_published=True,
    )

    lessons = list(
        Lesson.objects.filter(course=lesson.course)
        .order_by("order")
        .prefetch_related("quiz")
    )
    total_lessons = len(lessons)

    idx = next((i for i, l in enumerate(lessons) if l.id == lesson.id), 0)
    prev_lesson = lessons[idx - 1] if idx > 0 else None
    next_lesson = lessons[idx + 1] if (idx + 1) < total_lessons else None

    is_completed = False
    completed_lessons = 0

    if request.user.is_authenticated:
        progress_qs = LessonProgress.objects.filter(
            user=request.user,
            lesson__course=lesson.course
        ).only("lesson_id", "is_completed")

        done_ids = {p.lesson_id for p in progress_qs if p.is_completed}
        is_completed = lesson.id in done_ids
        completed_lessons = len(done_ids)

    progress_percent = int((completed_lessons / total_lessons) * 100) if total_lessons else 0

    return render(
        request,
        "learning/lesson_detail.html",
        {
            "lesson": lesson,
            "prev_lesson": prev_lesson,
            "next_lesson": next_lesson,
            "total_lessons": total_lessons,
            "lesson_index": idx + 1,
            "completed_lessons": completed_lessons,
            "progress_percent": progress_percent,
            "is_completed": is_completed,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def quiz_take(request, course_slug: str, lesson_slug: str):
    lesson = get_object_or_404(
        Lesson.objects.select_related("course"),
        course__slug=course_slug,
        slug=lesson_slug,
        course__is_published=True,
    )
    quiz = get_object_or_404(
        Quiz.objects.prefetch_related("questions__choices"),
        lesson=lesson,
    )

    if request.method == "POST":
        res = submit_quiz_attempt(user=request.user, quiz=quiz, posted_answers=request.POST)
        attempt, xp_awarded = _unpack_attempt(res)

        if not attempt:
            messages.error(request, "Қате: attempt құрылмады. (submit_quiz_attempt тексер)")
            return redirect("learning:lesson_detail", course_slug=course_slug, lesson_slug=lesson_slug)

        correct_map = _build_correct_map(quiz)

        if attempt.is_passed:
            if xp_awarded:
                messages.success(request, f"✅ Өттіңіз! Нәтиже: {attempt.score_percent}%. +{quiz.xp_reward} XP ✨")
            else:
                messages.success(request, f"✅ Өттіңіз! Нәтиже: {attempt.score_percent}%. XP бұрын берілген ✅")
        else:
            messages.error(request, f"❌ Өтпедіңіз. Нәтиже: {attempt.score_percent}%. Шек: {quiz.pass_score}%")

        return render(
            request,
            "learning/quiz_result.html",
            {
                "lesson": lesson,
                "quiz": quiz,
                "attempt": attempt,
                "correct_map": correct_map,
                "xp_awarded": xp_awarded,
            },
        )

    return render(request, "learning/quiz_take.html", {"lesson": lesson, "quiz": quiz})


def leaderboard(request):
    leaders = leaderboard_qs(limit=50)
    return render(request, "learning/leaderboard.html", {"leaders": leaders})


# ---------------------------------------------------------
# Games Hub
# ---------------------------------------------------------

def games_hub(request):
    games = [
        {
            "slug": "phish_hunt",
            "title": "Phish Hunt",
            "desc": "Фишингті анықта: хат/сілтеме қауіпсіз бе әлде тұзақ па?",
            "tag": "Фишинг",
            "xp": "10 XP/дұрыс + бонус",
            "badge": "Жылдам реакция",
            "icon": "phish",
            "url_name": "learning:phish_hunt",
        },
        {
            "slug": "password_forge",
            "title": "Password Forge",
            "desc": "Құпиясөздің күшін тексеріп, пассфраза құрастыруды үйрен.",
            "tag": "Пароль",
            "xp": "20 XP/күніне 1 рет",
            "badge": "Күшті пароль",
            "icon": "password",
            "url_name": "learning:password_forge",
        },
        {
            "slug": "url_inspector",
            "title": "URL Inspector",
            "desc": "Сілтемені тексер: домен/HTTPS/алдау белгілерін тап.",
            "tag": "URL",
            "xp": "8 XP/дұрыс + бонус",
            "badge": "Link Detective",
            "icon": "url",
            "url_name": "learning:url_inspector",
        },
        {
            "slug": "incident_triage",
            "title": "Incident Triage",
            "desc": "SOC сияқты: лог/оқиғаны көріп, қауіптілік деңгейін таңда.",
            "tag": "SOC",
            "xp": "7 XP/дұрыс + бонус",
            "badge": "SOC Mindset",
            "icon": "triage",
            "url_name": "learning:incident_triage",
        },
        {
            "slug": "download_trap",
            "title": "Download Trap",
            "desc": "Файл атауындағы тұзақты таны: .pdf.exe, crack.zip, fake update…",
            "tag": "Malware",
            "xp": "8 XP/дұрыс",
            "badge": "Trap Detector",
            "icon": "download",
            "url_name": "learning:download_trap",
        },

    ]
    return render(request, "learning/games/index.html", {"games": games})


# ---------------------------------------------------------
# Game 1: Phish Hunt
# ---------------------------------------------------------

def phish_hunt(request):
    request.session.setdefault("phish_idx", 0)
    request.session.setdefault("phish_correct", 0)
    request.session.setdefault("phish_total", 0)
    request.session.setdefault("phish_awarded", False)

    idx = int(request.session["phish_idx"])
    total = len(PHISH_SCENARIOS)

    if idx >= total:
        correct = int(request.session.get("phish_correct", 0))
        total_answers = int(request.session.get("phish_total", 0))
        wrong = max(0, total_answers - correct)

        if request.user.is_authenticated and not request.session.get("phish_awarded", False):
            base = correct * 10
            bonus = 20 if wrong == 0 and total_answers == total else 0
            gained = base + bonus

            awarded = award_xp_once(
                user=request.user,
                source="game",
                ref="phish_hunt:finish",
                amount=gained,
            )
            request.session["phish_awarded"] = True

            if awarded:
                messages.success(request, f"🎉 Ойын аяқталды! +{gained} XP қосылды.")
            else:
                messages.info(request, "Ойын аяқталды. XP бұрын берілген ✅")

        return render(
            request,
            "learning/phish_hunt.html",
            {"finished": True, "correct": correct, "total": total, "wrong": wrong},
        )

    scenario = PHISH_SCENARIOS[idx]
    last = request.session.pop("phish_last", None)

    return render(
        request,
        "learning/phish_hunt.html",
        {"finished": False, "scenario": scenario, "index": idx + 1, "total": total, "last": last},
    )


@require_POST
def phish_answer(request):
    idx = int(request.session.get("phish_idx", 0))
    if idx >= len(PHISH_SCENARIOS):
        return redirect("learning:phish_hunt")

    scenario = PHISH_SCENARIOS[idx]
    picked = request.POST.get("answer")  # "phish" | "safe"
    is_correct = (picked == "phish" and scenario["is_phish"]) or (picked == "safe" and not scenario["is_phish"])

    request.session["phish_total"] = int(request.session.get("phish_total", 0)) + 1
    if is_correct:
        request.session["phish_correct"] = int(request.session.get("phish_correct", 0)) + 1

    request.session["phish_last"] = {
        "is_correct": is_correct,
        "picked": picked,
        "explanation": scenario["explanation"],
        "tip": scenario.get("tip", ""),
    }

    request.session["phish_idx"] = idx + 1
    request.session.modified = True
    return redirect("learning:phish_hunt")


@require_POST
def phish_reset(request):
    for k in ["phish_idx", "phish_correct", "phish_total", "phish_last", "phish_awarded"]:
        request.session.pop(k, None)
    request.session.modified = True
    return redirect("learning:phish_hunt")


# ---------------------------------------------------------
# Game 2: Password Forge
# ---------------------------------------------------------

_WEAK_LIST = {
    "password", "qwerty", "123456", "12345678", "111111", "admin", "welcome", "iloveyou",
    "letmein", "000000", "pass", "пароль", "құпиясөз", "qazaq", "kazakhstan",
}
_KEYBOARD_PATTERNS = ("qwerty", "asdf", "zxcv")
_SEQ_PATTERNS = ("1234", "2345", "3456", "4567", "5678", "6789")


def _analyze_password(pw: str) -> dict[str, Any]:
    pw = (pw or "").strip()
    length = len(pw)

    has_upper = bool(re.search(r"[A-ZА-ЯӘІҢҒҮҰҚӨҺ]", pw))
    has_digit = bool(re.search(r"\d", pw))
    has_symbol = bool(re.search(r"[^A-Za-zА-Яа-яӘІҢҒҮҰҚӨҺ\d\s]", pw))
    has_space = " " in pw

    pw_l = pw.lower()
    flags: list[str] = []
    tips: list[str] = []

    score = 0
    if length >= 8:
        score += 20
    if length >= 12:
        score += 25
    if length >= 16:
        score += 15

    score += 10 if has_upper else 0
    score += 10 if has_digit else 0
    score += 10 if has_symbol else 0
    score += 10 if has_space and length >= 16 else 0

    if pw_l in _WEAK_LIST or any(w in pw_l for w in _WEAK_LIST):
        score -= 35
        flags.append("Әлсіз сөз/үлгі табылды (password/123456/admin).")
        tips.append("Танымал үлгілерді қолданбаңыз.")

    if any(p in pw_l for p in _KEYBOARD_PATTERNS) or any(p in pw_l for p in _SEQ_PATTERNS):
        score -= 15
        flags.append("Клавиатура/сан тізбегі сияқты үлгі бар (qwerty/1234).")
        tips.append("Тізбек үлгілерін алмастырыңыз.")

    if length < 12:
        tips.append("Кемінде 12 таңба жасаңыз (ең дұрысы 14–18+).")
    if not has_upper:
        tips.append("Бас әріп қосыңыз (A-Z).")
    if not has_digit:
        tips.append("Сан қосыңыз (0-9).")
    if not has_symbol:
        tips.append("Белгі қосыңыз (!@#...).")
    if not has_space and length < 16:
        tips.append("Пассфраза жасаңыз: 3–4 сөз + белгілер.")

    score = max(0, min(100, score))

    label = "Өте әлсіз"
    if score >= 80:
        label = "Күшті"
    elif score >= 60:
        label = "Жақсы"
    elif score >= 40:
        label = "Орташа"

    return {
        "password": pw,
        "score": score,
        "label": label,
        "flags": flags,
        "tips": list(dict.fromkeys(tips))[:6],
        "meta": {"length": length, "has_upper": has_upper, "has_digit": has_digit, "has_symbol": has_symbol},
    }


def password_forge(request):
    result = None

    if request.method == "POST":
        pw = request.POST.get("password", "")
        result = _analyze_password(pw)

        if request.user.is_authenticated:
            if result["score"] >= 60:
                today = timezone.localdate().isoformat()
                awarded = award_xp_once(
                    user=request.user,
                    source="game",
                    ref=f"password_forge:{today}",
                    amount=20,
                )
                if awarded:
                    messages.success(request, "Жарайсыз! 20 XP қосылды ✅ (күніне 1 рет).")
                else:
                    messages.info(request, "Бүгін XP бұрын берілген ✅")
            else:
                messages.info(request, "60+ ұпай жинасаңыз, XP аласыз. Тағы күшейтіңіз 🙂")

    return render(request, "learning/games/password_forge.html", {"result": result})


# ---------------------------------------------------------
# Game 3: URL Inspector
# ---------------------------------------------------------

def url_inspector(request):
    request.session.setdefault("url_idx", 0)
    request.session.setdefault("url_correct", 0)
    request.session.setdefault("url_total", 0)
    request.session.setdefault("url_awarded", False)

    idx = int(request.session["url_idx"])
    total = len(URL_SCENARIOS)

    if idx >= total:
        correct = int(request.session.get("url_correct", 0))
        total_answers = int(request.session.get("url_total", 0))
        wrong = max(0, total_answers - correct)

        if request.user.is_authenticated and not request.session.get("url_awarded", False):
            gained = correct * 8
            bonus = 15 if wrong == 0 and total_answers == total else 0
            gained += bonus

            awarded = award_xp_once(
                user=request.user,
                source="game",
                ref="url_inspector:finish",
                amount=gained,
            )
            request.session["url_awarded"] = True

            if awarded:
                messages.success(request, f"🎉 Ойын аяқталды! +{gained} XP қосылды.")
            else:
                messages.info(request, "Ойын аяқталды. XP бұрын берілген ✅")

        return render(
            request,
            "learning/games/url_inspector.html",
            {"finished": True, "correct": correct, "wrong": wrong, "total": total},
        )

    scenario = URL_SCENARIOS[idx]
    last = request.session.pop("url_last", None)

    return render(
        request,
        "learning/games/url_inspector.html",
        {"finished": False, "scenario": scenario, "index": idx + 1, "total": total, "last": last},
    )


@require_POST
def url_answer(request):
    idx = int(request.session.get("url_idx", 0))
    if idx >= len(URL_SCENARIOS):
        return redirect("learning:url_inspector")

    scenario = URL_SCENARIOS[idx]
    picked = request.POST.get("answer")  # "safe" | "suspicious"
    is_correct = (picked == "safe" and scenario["is_safe"]) or (picked == "suspicious" and not scenario["is_safe"])

    request.session["url_total"] = int(request.session.get("url_total", 0)) + 1
    if is_correct:
        request.session["url_correct"] = int(request.session.get("url_correct", 0)) + 1

    request.session["url_last"] = {
        "is_correct": is_correct,
        "picked": picked,
        "explanation": scenario["explanation"],
        "tip": scenario.get("tip", ""),
    }

    request.session["url_idx"] = idx + 1
    request.session.modified = True
    return redirect("learning:url_inspector")


@require_POST
def url_reset(request):
    for k in ["url_idx", "url_correct", "url_total", "url_last", "url_awarded"]:
        request.session.pop(k, None)
    request.session.modified = True
    return redirect("learning:url_inspector")


# ---------------------------------------------------------
# Game 4: Incident Triage
# ---------------------------------------------------------

def incident_triage(request):
    request.session.setdefault("triage_idx", 0)
    request.session.setdefault("triage_correct", 0)
    request.session.setdefault("triage_total", 0)
    request.session.setdefault("triage_awarded", False)

    idx = int(request.session["triage_idx"])
    total = len(TRIAGE_SCENARIOS)

    if idx >= total:
        correct = int(request.session.get("triage_correct", 0))
        total_answers = int(request.session.get("triage_total", 0))
        wrong = max(0, total_answers - correct)

        if request.user.is_authenticated and not request.session.get("triage_awarded", False):
            gained = correct * 7
            bonus = 15 if wrong == 0 and total_answers == total else 0
            gained += bonus

            awarded = award_xp_once(
                user=request.user,
                source="game",
                ref="incident_triage:finish",
                amount=gained,
            )
            request.session["triage_awarded"] = True

            if awarded:
                messages.success(request, f"🎉 Ойын аяқталды! +{gained} XP қосылды.")
            else:
                messages.info(request, "Ойын аяқталды. XP бұрын берілген ✅")

        return render(
            request,
            "learning/games/incident_triage.html",
            {"finished": True, "correct": correct, "wrong": wrong, "total": total},
        )

    scenario = TRIAGE_SCENARIOS[idx]
    last = request.session.pop("triage_last", None)

    return render(
        request,
        "learning/games/incident_triage.html",
        {"finished": False, "scenario": scenario, "index": idx + 1, "total": total, "last": last},
    )


@require_POST
def triage_answer(request):
    idx = int(request.session.get("triage_idx", 0))
    if idx >= len(TRIAGE_SCENARIOS):
        return redirect("learning:incident_triage")

    scenario = TRIAGE_SCENARIOS[idx]
    picked = request.POST.get("answer")  # low|medium|high
    is_correct = picked == scenario["correct"]

    request.session["triage_total"] = int(request.session.get("triage_total", 0)) + 1
    if is_correct:
        request.session["triage_correct"] = int(request.session.get("triage_correct", 0)) + 1

    request.session["triage_last"] = {
        "is_correct": is_correct,
        "picked": picked,
        "correct": scenario["correct"],
        "explanation": scenario["explanation"],
        "tip": scenario.get("tip", ""),
    }

    request.session["triage_idx"] = idx + 1
    request.session.modified = True
    return redirect("learning:incident_triage")


@require_POST
def triage_reset(request):
    for k in ["triage_idx", "triage_correct", "triage_total", "triage_last", "triage_awarded"]:
        request.session.pop(k, None)
    request.session.modified = True
    return redirect("learning:incident_triage")

from apps.learning.download_data import DOWNLOAD_SCENARIOS

def download_trap(request):
    request.session.setdefault("dl_idx", 0)
    request.session.setdefault("dl_correct", 0)
    request.session.setdefault("dl_total", 0)
    request.session.setdefault("dl_awarded", False)

    idx = int(request.session["dl_idx"])
    total = len(DOWNLOAD_SCENARIOS)

    if idx >= total:
        correct = int(request.session.get("dl_correct", 0))
        total_answers = int(request.session.get("dl_total", 0))
        wrong = max(0, total_answers - correct)

        gained = correct * 8
        if request.user.is_authenticated and not request.session.get("dl_awarded", False):
            award_xp_once(user=request.user, source="game", ref="download_trap:finish", amount=gained)
            request.session["dl_awarded"] = True

        return render(request, "learning/games/download_trap.html", {
            "finished": True, "correct": correct, "wrong": wrong, "total": total, "gained": gained,
        })

    scenario = DOWNLOAD_SCENARIOS[idx]
    last = request.session.pop("dl_last", None)

    return render(request, "learning/games/download_trap.html", {
        "finished": False,
        "scenario": scenario,
        "index": idx + 1,
        "total": total,
        "last": last,
    })


@require_POST
def download_answer(request):
    idx = int(request.session.get("dl_idx", 0))
    if idx >= len(DOWNLOAD_SCENARIOS):
        return redirect("learning:download_trap")

    scenario = DOWNLOAD_SCENARIOS[idx]
    picked = request.POST.get("answer")  # "download" | "run"
    # дұрыс: safe болса download OK, unsafe болса run/download болмайды
    # жеңіл логика: "download" таңдаса safe болуы керек
    is_correct = (picked == "download" and scenario["is_safe"]) or (picked == "run" and not scenario["is_safe"])

    request.session["dl_total"] = int(request.session.get("dl_total", 0)) + 1
    if is_correct:
        request.session["dl_correct"] = int(request.session.get("dl_correct", 0)) + 1

    request.session["dl_last"] = {
        "is_correct": is_correct,
        "picked": picked,
        "explanation": scenario["explanation"],
        "tip": scenario.get("tip", ""),
    }
    request.session["dl_idx"] = idx + 1
    request.session.modified = True
    return redirect("learning:download_trap")


@require_POST
def download_reset(request):
    for k in ["dl_idx", "dl_correct", "dl_total", "dl_last", "dl_awarded"]:
        request.session.pop(k, None)
    request.session.modified = True
    return redirect("learning:download_trap")


def cyber_3d(request):
    return render(request, "learning/games/cyber_3d.html", {})




import logging
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.template.loader import render_to_string
from django.conf import settings

# PDF үшін қажетті кітапхана
from weasyprint import HTML

from apps.learning.models import Course, LessonProgress

# Логтарды жазу (Senior практикасы)
logger = logging.getLogger(__name__)

def grade_from_percent(p: int) -> dict:
    """Прогресс пайызына байланысты бағаны анықтау."""
    p = max(0, min(100, int(p)))
    if p >= 95: return {"label": "A+", "title": "Өте керемет", "tone": "emerald"}
    if p >= 90: return {"label": "A", "title": "Керемет", "tone": "emerald"}
    if p >= 80: return {"label": "B", "title": "Жақсы", "tone": "cyan"}
    if p >= 70: return {"label": "C", "title": "Орташа", "tone": "amber"}
    return {"label": "D", "title": "Қайта оқу керек", "tone": "rose"}

def get_course_progress_data(user, course: Course) -> dict:
    """
    Курс прогресін есептейтін негізгі бизнес-логика.
    """
    total_lessons = course.lessons.count()
    
    # DISTINCT арқылы дубликаттарды болдырмау
    completed_lessons = (
        LessonProgress.objects.filter(
            user=user,
            lesson__course=course,
            is_completed=True,
        )
        .values("lesson_id")
        .distinct()
        .count()
    )

    progress_percent = int((completed_lessons / total_lessons) * 100) if total_lessons > 0 else 0
    grade = grade_from_percent(progress_percent)

    return {
        "total_lessons": total_lessons,
        "completed_lessons": completed_lessons,
        "progress_percent": progress_percent,
        "grade": grade,
    }

def make_certificate_id(course: Course, user_id: int) -> str:
    """Сертификаттың бірегей ID-ін жасау."""
    return f"CA-{course.slug.upper()}-{user_id:06d}"

@login_required
def certificate_view(request, course_slug: str):
    """Сертификатты веб-интерфейсте көру."""
    course = get_object_or_404(Course, slug=course_slug, is_published=True)
    stats = get_course_progress_data(request.user, course)

    # Егер курс 100% бітпесе, сертификат бетіне жібермейміз
    if stats["progress_percent"] < 100:
        logger.warning(f"User {request.user.id} tried to view certificate for unfinished course {course.id}")
        return redirect("learning:course_detail", slug=course.slug)

    display_name = (request.user.get_full_name() or request.user.get_username()).strip()
    certificate_id = make_certificate_id(course, request.user.id)

    context = {
        "course": course,
        "display_name": display_name,
        "issued_at": timezone.now(),
        "certificate_id": certificate_id,
        **stats,
    }
    return render(request, "learning/certificates/certificate.html", context)

@login_required
def certificate_download(request, course_slug: str):
    """Сертификатты PDF форматында генерациялау және жүктеу."""
    course = get_object_or_404(Course, slug=course_slug, is_published=True)
    stats = get_course_progress_data(request.user, course)

    # Қауіпсіздік тексерісі
    if stats["progress_percent"] < 100:
        return HttpResponseForbidden("Сертификатты жүктеу үшін курсты 100% аяқтау қажет.")

    # Мәліметтерді дайындау
    display_name = (request.user.get_full_name() or request.user.get_username()).strip()
    certificate_id = make_certificate_id(course, request.user.id)
    
    context = {
        "course": course,
        "display_name": display_name,
        "issued_at": timezone.now(),
        "certificate_id": certificate_id,
        **stats,
        "request": request, # static файлдардың толық URL-і үшін
    }

    try:
        # 1. HTML-ді шаблон негізінде жасау
        html_string = render_to_string("learning/certificates/pdf_template.html", context)
        
        # 2. PDF жауабын дайындау
        response = HttpResponse(content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="Certificate-{course.slug}.pdf"'

        # 3. WeasyPrint арқылы PDF-ке айналдыру
        # base_url суреттер мен стильдердің толық жолын табу үшін қажет
        HTML(string=html_string, base_url=request.build_absolute_uri('/')).write_pdf(response)
        
        return response

    except Exception as e:
        import traceback
        # 1. Терминалға (консольге) қатенің толық ізін шығару (Дебаг үшін өте маңызды)
        print("--- PDF Generation Error Start ---")
        print(traceback.format_exc())
        print("--- PDF Generation Error End ---")

        # 2. Егер DEBUG режимі қосулы болса (settings.py-да), толық қатені браузерге шығару
        if settings.DEBUG:
            return HttpResponse(
                f"<h4>PDF генерациялау кезінде техникалық қате кетті:</h4><pre>{str(e)}</pre>", 
                status=500
            )

        # 3. Production серверде пайдаланушыға әдемі хабарлама көрсету
        return HttpResponse(
            "PDF файлын дайындау кезінде қате кетті. Жүйелік кітапханалардың (GTK/Cairo) орнатылғанын тексеріңіз.", 
            status=500,
            content_type="text/plain; charset=utf-8"
        )