from django.contrib.auth.models import User
from django.db import models


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    domains = models.TextField(blank=True)
    semester = models.CharField(max_length=10, blank=True, null=True)
    batch = models.CharField(max_length=20, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    profile_photo = models.ImageField(upload_to="profiles/", blank=True, null=True)

    def domain_list(self):
        return self.domains.split(",") if self.domains else []

    def __str__(self):
        return self.user.first_name


class FacultyProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    college_id = models.CharField(max_length=50, blank=True, null=True)
    specialization = models.TextField()
    profile_photo = models.ImageField(upload_to="profiles/", blank=True, null=True)

    def __str__(self):
        return self.user.first_name


class Question(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    subject = models.CharField(max_length=150, blank=True)
    content = models.TextField()
    domain = models.TextField(blank=True, null=True)
    views = models.PositiveIntegerField(default=0)
    viewed_by = models.ManyToManyField(User, related_name='viewed_questions', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.content[:50]

    def tag_list(self):
        if self.domain and self.domain != "General":
            return [t.strip() for t in self.domain.split(',') if t.strip()]
        return []


class Answer(models.Model):

    question = models.ForeignKey(
        Question,
        related_name='answers',
        on_delete=models.CASCADE
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    file = models.FileField(
        upload_to='answers/files/',
        null=True,
        blank=True
    )

    image = models.ImageField(
        upload_to='answers/images/',
        null=True,
        blank=True
    )

    video = models.FileField(
        upload_to='answers/videos/',
        null=True,
        blank=True
    )

    youtube_link = models.URLField(blank=True, null=True)

    voice_message = models.FileField(
        upload_to='answers/voice/',
        null=True,
        blank=True
    )

    likes = models.ManyToManyField(User, related_name='liked_answers', blank=True)
    downvotes = models.ManyToManyField(User, related_name='downvoted_answers', blank=True)
    faculty_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def total_likes(self):
        return self.likes.count()

    def total_downvotes(self):
        return self.downvotes.count()

    def average_rating(self):
        ratings = self.ratings.all()
        if not ratings:
            return 0
        return sum(r.score for r in ratings) / ratings.count()

    def is_flagged_by_faculty(self):
        """Returns True if any faculty has commented with 'wrong' or 'error' keywords."""
        error_keywords = ['wrong', 'error', 'mistake', 'incorrect']
        faculty_comments = self.comments.filter(user__facultyprofile__isnull=False)
        for comment in faculty_comments:
            if any(keyword in comment.content.lower() for keyword in error_keywords):
                return True
        return False

    def __str__(self):
        return self.content[:50]


class Notification(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="notifications"
    )
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.message

class Comment(models.Model):
    answer = models.ForeignKey(
        Answer,
        on_delete=models.CASCADE,
        related_name="comments"
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.content[:50]

class AnswerRating(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    answer = models.ForeignKey(Answer, on_delete=models.CASCADE, related_name='ratings')
    score = models.IntegerField(default=0) # 1-5
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'answer')

    def __str__(self):
        return f"{self.user.username} rated {self.answer.id} with {self.score}"
