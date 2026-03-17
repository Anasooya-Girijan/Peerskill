from django.contrib import admin
from .models import StudentProfile, FacultyProfile, Question, Answer, Notification


admin.site.register(StudentProfile)
admin.site.register(FacultyProfile)
admin.site.register(Question)
admin.site.register(Answer)
admin.site.register(Notification)
