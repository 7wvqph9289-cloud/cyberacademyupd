from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify
from django.core.validators import FileExtensionValidator

User = settings.AUTH_USER_MODEL


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Course(TimeStampedModel):
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField(blank=True)
    is_published = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "title"]
        indexes = [
            models.Index(fields=["is_published", "order"]),
            models.Index(fields=["slug"]),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:220]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Lesson(TimeStampedModel):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="lessons")
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=220, blank=True)
    content = models.TextField()
    order = models.PositiveIntegerField(default=0)
    estimated_minutes = models.PositiveIntegerField(default=8)

    # ✅ Video link (ең оңай)
    video_url = models.URLField(
        blank=True,
        default="",
        help_text="YouTube/Vimeo embed немесе video link (мыс: https://www.youtube.com/embed/ID)"
    )

    # ✅ Optional: upload file (қаласаң)
    video_file = models.FileField(
        upload_to="lesson_videos/",
        blank=True,
        null=True,
        validators=[FileExtensionValidator(["mp4", "webm", "ogg"])],
        help_text="MP4/WebM/Ogg video файл (optional)"
    )

    class Meta:
        ordering = ["course", "order", "title"]
        constraints = [
            models.UniqueConstraint(fields=["course", "slug"], name="uniq_lesson_course_slug"),
        ]
        indexes = [
            models.Index(fields=["course", "order"]),
            models.Index(fields=["course", "slug"]),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:220]
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.course.title} — {self.title}"


class Quiz(TimeStampedModel):
    lesson = models.OneToOneField(Lesson, on_delete=models.CASCADE, related_name="quiz")
    title = models.CharField(max_length=180)
    pass_score = models.PositiveIntegerField(default=70)  # %
    xp_reward = models.PositiveIntegerField(default=50)

    class Meta:
        indexes = [
            models.Index(fields=["pass_score"]),
            models.Index(fields=["lesson"]),
        ]

    def __str__(self):
        return f"Quiz: {self.lesson.title}"


class Question(TimeStampedModel):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    prompt = models.CharField(max_length=500)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        indexes = [
            models.Index(fields=["quiz", "order"]),
        ]

    def __str__(self):
        return self.prompt[:60]


class Choice(TimeStampedModel):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="choices")
    text = models.CharField(max_length=300)
    is_correct = models.BooleanField(default=False)

    class Meta:
        indexes = [
            models.Index(fields=["question", "is_correct"]),
        ]

    def __str__(self):
        return self.text[:60]


class CourseEnrollment(models.Model):
    """
    Курсқа тіркелу:
    - тіркелмесе → lesson/quiz кірмейді (view-де тексересің)
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="enrollments")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="enrollments")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "course"], name="uniq_enroll_user_course"),
        ]
        indexes = [
            models.Index(fields=["user", "course"]),
            models.Index(fields=["course", "created_at"]),
        ]

    def __str__(self):
        return f"{self.user_id} -> {self.course_id}"


class LessonProgress(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="lesson_progress")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="progress")
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "lesson"], name="uniq_progress_user_lesson"),
        ]
        indexes = [
            models.Index(fields=["user", "lesson"]),
            models.Index(fields=["user", "is_completed"]),
            models.Index(fields=["lesson", "is_completed"]),
        ]

    def mark_completed(self, save: bool = True):
        if not self.is_completed:
            self.is_completed = True
            self.completed_at = timezone.now()
            if save:
                self.save(update_fields=["is_completed", "completed_at"])


class QuizAttempt(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="quiz_attempts")
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    score_percent = models.PositiveIntegerField(default=0)
    is_passed = models.BooleanField(default=False)
    answers = models.JSONField(default=dict, blank=True)  # {question_id: choice_id}

    class Meta:
        indexes = [
            models.Index(fields=["user", "quiz"]),
            models.Index(fields=["user", "is_passed"]),
            models.Index(fields=["quiz", "created_at"]),
        ]

    def __str__(self):
        return f"{self.user_id} quiz={self.quiz_id} score={self.score_percent}%"

# apps/learning/models.py
from django.conf import settings
from django.db import models
from django.utils import timezone

class CourseCertificate(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="certificates")
    course = models.ForeignKey("learning.Course", on_delete=models.CASCADE, related_name="certificates")

    code = models.CharField(max_length=32, unique=True)  # verification code
    issued_at = models.DateTimeField(default=timezone.now)

    # PDF файлды сақтағың келсе:
    pdf_file = models.FileField(upload_to="certificates/", blank=True, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "course"], name="uniq_cert_user_course"),
        ]
        indexes = [
            models.Index(fields=["code"]),
            models.Index(fields=["user", "course"]),
        ]

    def __str__(self):
        return f"Cert {self.user_id} - {self.course_id} - {self.code}"
