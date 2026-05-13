from django.contrib import admin
from django.utils.text import slugify

from .models import Course, Lesson, Quiz, Question, Choice


# -------------------------
# Inlines
# -------------------------

class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 4
    min_num = 2


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 1
    show_change_link = True


class QuestionWithChoicesInline(admin.StackedInline):
    """
    Quiz ішінде Question-дарды inline шығарамыз,
    ал Choices бөлек Question бетінде қосылады (ыңғайлырақ).
    """
    model = Question
    extra = 1


# -------------------------
# Admins
# -------------------------

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "is_published", "order", "created_at")
    list_filter = ("is_published",)
    search_fields = ("title", "slug")
    ordering = ("order", "title")
    prepopulated_fields = {"slug": ("title",)}
    list_editable = ("is_published", "order")
    date_hierarchy = "created_at"


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "order", "estimated_minutes", "has_quiz", "has_video")
    list_filter = ("course",)
    search_fields = ("title", "slug", "course__title")
    ordering = ("course", "order", "title")
    prepopulated_fields = {"slug": ("title",)}
    list_editable = ("order", "estimated_minutes")

    def has_quiz(self, obj):
        return hasattr(obj, "quiz") and obj.quiz is not None
    has_quiz.boolean = True
    has_quiz.short_description = "Quiz"

    def has_video(self, obj):
        # video_url немесе video_file болса true
        video_url = getattr(obj, "video_url", "")
        video_file = getattr(obj, "video_file", None)
        return bool(video_url) or bool(video_file)
    has_video.boolean = True
    has_video.short_description = "Video"


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ("title", "lesson", "pass_score", "xp_reward", "created_at")
    list_filter = ("pass_score",)
    search_fields = ("title", "lesson__title", "lesson__course__title")
    ordering = ("-created_at",)
    inlines = [QuestionWithChoicesInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("quiz", "order", "prompt")
    list_filter = ("quiz",)
    search_fields = ("prompt", "quiz__title", "quiz__lesson__title")
    ordering = ("quiz", "order", "id")
    inlines = [ChoiceInline]


@admin.register(Choice)
class ChoiceAdmin(admin.ModelAdmin):
    list_display = ("question", "text", "is_correct")
    list_filter = ("is_correct", "question__quiz")
    search_fields = ("text", "question__prompt")
    ordering = ("question", "-is_correct", "id")
