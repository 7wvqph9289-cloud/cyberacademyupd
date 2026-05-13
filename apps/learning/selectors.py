from django.db.models import Count, Prefetch

from apps.learning.models import Course, Lesson


def course_list_qs():
    return (
        Course.objects.filter(is_published=True)
        .annotate(lesson_count=Count("lessons"))
        .order_by("order", "title")
    )


def course_detail(*, slug: str, user=None):
    course = (
        Course.objects.filter(slug=slug, is_published=True)
        .prefetch_related(
            Prefetch(
                "lessons",
                queryset=Lesson.objects.order_by("order").prefetch_related("quiz"),
            )
        )
        .get()
    )

    progress_map = {}
    if user and user.is_authenticated:
        from apps.learning.models import LessonProgress

        progress_map = {
            p.lesson_id: p.is_completed
            for p in LessonProgress.objects.filter(user=user, lesson__course=course)
        }

    return course, progress_map

# apps/learning/selectors.py
from django.db.models import Count, Q
from apps.learning.models import Course, LessonProgress

def is_course_completed(*, user, course: Course) -> bool:
    if not user.is_authenticated:
        return False

    total = course.lessons.count()
    if total == 0:
        return False

    done = LessonProgress.objects.filter(
        user=user,
        lesson__course=course,
        is_completed=True
    ).count()

    return done >= total
