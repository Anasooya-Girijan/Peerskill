from .models import StudentProfile, FacultyProfile, Notification

def peerskill_context(request):
    if not request.user.is_authenticated:
        return {}
        
    is_faculty = FacultyProfile.objects.filter(user=request.user).exists()
    student = StudentProfile.objects.filter(user=request.user).first()
    faculty = FacultyProfile.objects.filter(user=request.user).first()
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
    query = request.GET.get('q', '')
    
    return {
        'is_faculty': is_faculty,
        'student': student,
        'faculty': faculty,
        'unread_count': unread_count,
        'query': query,
    }
