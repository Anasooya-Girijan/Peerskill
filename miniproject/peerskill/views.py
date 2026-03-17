from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db import models
from .models import StudentProfile, FacultyProfile, Question, Answer, Notification, Comment, AnswerRating
from .nlp_service import identify_domain
from django.db.models import Q, Value
from django.db.models.functions import Replace

def perform_smart_search(query):
    if not query:
        return Question.objects.none()
    
    query = query.strip()
    words = query.split()

    # 1. Exact phrase match
    exact_results = Question.objects.filter(
        Q(content__icontains=query) | Q(domain__icontains=query)
    ).distinct()

    # 2. All words match (if exact fails)
    all_word_results = Question.objects.none()
    if len(words) > 1:
        q_obj = Q()
        for w in words:
            q_obj &= (Q(content__icontains=w) | Q(domain__icontains=w))
        all_word_results = Question.objects.filter(q_obj).distinct()

    # 3. Compact match (mergesort vs merge sort)
    compact_query = query.replace(" ", "")
    compact_results = Question.objects.annotate(
        content_compact=Replace('content', Value(' '), Value(''), output_field=models.TextField())
    ).filter(content_compact__icontains=compact_query).distinct()

    # 4. Domain match (Boosting)
    detected_domain = identify_domain(query)
    domain_results = Question.objects.none()
    if detected_domain != "General":
        domain_results = Question.objects.filter(domain__icontains=detected_domain).distinct()

    # Combine all unique results
    final_results = (exact_results | all_word_results | compact_results | domain_results).distinct()
    
    return final_results.order_by("-created_at")

def create_domain_notifications(question):
    if not question.domain or question.domain == "General":
        return
    
    # Split multiple tags
    domains = [d.strip() for d in question.domain.split(',') if d.strip()]
    
    notified_user_ids = set()

    for domain in domains:
        if domain == "General":
            continue
            
        # Notify students interested in this specific domain
        students = StudentProfile.objects.filter(domains__icontains=domain).exclude(user=question.user)
        for student in students:
            if student.user.id not in notified_user_ids:
                Notification.objects.create(
                    user=student.user,
                    message=f"{question.user.get_full_name()} posted a new question in your domain ({domain}): {question.content}",
                    link=f"/question/{question.id}/"
                )
                notified_user_ids.add(student.user.id)
                
        # Notify faculty specializing in this specific domain
        faculties = FacultyProfile.objects.filter(specialization__icontains=domain).exclude(user=question.user)
        for faculty in faculties:
            if faculty.user.id not in notified_user_ids:
                Notification.objects.create(
                    user=faculty.user,
                    message=f"{question.user.get_full_name()} posted a new question in your specialization ({domain}): {question.content}",
                    link=f"/question/{question.id}/"
                )
                notified_user_ids.add(faculty.user.id)

# =========================
# HOME
# =========================
def home(request):
    if request.user.is_authenticated:
        logout(request)
    return render(request, 'peerskill/index.html')


# =========================
# REGISTER
# =========================
def register_view(request):

    if request.method == "POST":

        role = request.POST.get('role')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if password != confirm_password:
            messages.error(request, "Passwords do not match")
            return redirect('register')

        if not email.endswith('@vidyaacademy.ac.in'):
            messages.error(request, "Please use your valid college email (@vidyaacademy.ac.in)")
            return redirect('register')

        if User.objects.filter(username=email).exists():
            messages.error(request, "User already exists")
            return redirect('register')

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name
        )

        # ================= STUDENT =================
        if role == "student":

            domains_list = request.POST.getlist("student_domains[]")
            domains_str = ",".join(domains_list)

            StudentProfile.objects.create(
                user=user,
                domains=domains_str,
                semester=request.POST.get('semester'),
                batch=request.POST.get('batch'),
                department=request.POST.get('department')
            )

        # ================= FACULTY =================
        elif role == "faculty":

            domains_list = request.POST.getlist("faculty_domains[]")
            specialization_str = ",".join(domains_list)

            FacultyProfile.objects.create(
                user=user,
                specialization=specialization_str,
                college_id=request.POST.get('college_id')
            )

        messages.success(request, "Registration successful! Please login.")
        return redirect('login')

    return render(request, 'peerskill/register.html')


# =========================
# LOGIN
# =========================
def login_view(request):

    if request.method == "POST":
        email = request.POST.get('email')
        password = request.POST.get('password')

        user = authenticate(request, username=email, password=password)

        if user is not None:
            login(request, user)

            if FacultyProfile.objects.filter(user=user).exists():
                return redirect('faculty_dashboard')

            return redirect('student_dashboard')
        messages.error(request, "Invalid email or password")
    return render(request, 'peerskill/login.html')


# =========================
# LOGOUT
# =========================
def logout_view(request):
    logout(request)
    return redirect('home')


# =========================
# STUDENT DASHBOARD
# =========================
@login_required
def student_dashboard(request):

    # Faculty must not access student dashboard
    if FacultyProfile.objects.filter(user=request.user).exists():
        return redirect('faculty_dashboard')

    # Try to fetch student profile
    student = StudentProfile.objects.filter(user=request.user).first()
    
    # ---------------- SEARCH & FEED DATA ----------------
    query = request.GET.get('q')
    if query:
        feed_questions = perform_smart_search(query)
    else:
        feed_questions = Question.objects.all().order_by("-created_at")

    my_questions = Question.objects.filter(user=request.user).order_by("-created_at")
    answers = Answer.objects.filter(user=request.user).order_by("-created_at")

    questions_count = my_questions.count()
    answers_count = answers.count()

    if student and student.domains:
        domains_list = student.domains.split(",")
    else:
        domains_list = []

    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')[:20]
    
    # ✅ Mark as read if user is viewing notifications tab
    if request.GET.get('tab') == 'notifications':
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        unread_count = 0
    else:
        unread_count = Notification.objects.filter(user=request.user, is_read=False).count()

    return render(
        request,
        "peerskill/student_dashboard.html",
        {
            "student": student,
            "feed_questions": feed_questions,
            "my_questions": my_questions,
            "answers": answers,
            "questions_count": questions_count,
            "answers_count": answers_count,
            "domains_list": domains_list,
            "notifications": notifications,
            "unread_count": unread_count,
            "query": query,
            "is_faculty": False,
        }
    )

# =========================
# FACULTY DASHBOARD
# =========================
@login_required
def faculty_dashboard(request):

    # ✅ Ensure only faculty can access
    if not FacultyProfile.objects.filter(user=request.user).exists():
        return redirect('student_dashboard')

    faculty = FacultyProfile.objects.get(user=request.user)

    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')[:20]
    
    # ✅ Mark as read if user is viewing notifications tab
    if request.GET.get('tab') == 'notifications':
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        unread_count = 0
    else:
        unread_count = Notification.objects.filter(user=request.user, is_read=False).count()

    # ---------------- SEARCH ----------------
    query = request.GET.get('q')
    if query:
        questions = perform_smart_search(query)
    else:
        questions = Question.objects.all().order_by("-created_at")

    # NEW STATS for profile activity
    my_comments = Comment.objects.filter(user=request.user).order_by("-created_at")
    comments_count = my_comments.count()
    recent_activity = my_comments[:10]

    return render(
        request,
        "peerskill/faculty_dashboard.html",
        {
            "faculty": faculty,
            "questions": questions,
            "notifications": notifications,
            "unread_count": unread_count,
            "query": query,
            "comments_count": comments_count,
            "recent_activity": recent_activity,
            "is_faculty": True,
        }
    )

# =========================
# QUESTION DETAIL
# =========================
@login_required
def question_detail(request, question_id):

    question = get_object_or_404(
        Question.objects.select_related("user"),
        id=question_id
    )

    # Unique view count logic
    if not question.viewed_by.filter(id=request.user.id).exists():
        question.viewed_by.add(request.user)
        question.views += 1
        question.save()

    answers_queryset = Answer.objects.filter(
        question=question
    ).select_related("user").prefetch_related("comments__user", "ratings", "downvotes")

    # Determine user-specific rating status and calculate metrics for sorting
    for a in answers_queryset:
        a.user_rating = AnswerRating.objects.filter(user=request.user, answer=a).first()
        a.avg_r = a.average_rating()
        a.down_count = a.downvotes.count()
        a.is_downvoted_by_me = a.downvotes.filter(id=request.user.id).exists()

    # Priority Algorithm Logic
    # Best answers: (Verified OR Rated) AND NOT Downvoted
    best_answers = []
    remaining_answers = []

    for a in answers_queryset:
        if a.down_count == 0 and (a.faculty_verified or a.avg_r > 0):
            best_answers.append(a)
        else:
            remaining_answers.append(a)

    # Sort best answers: Faculty Verified (top) > Average Rating (desc)
    best_answers.sort(key=lambda x: (x.faculty_verified, x.avg_r), reverse=True)
    
    # Sort remaining answers: Chronological (Newest first)
    remaining_answers.sort(key=lambda x: x.created_at, reverse=True)

    is_faculty = FacultyProfile.objects.filter(user=request.user).exists()
    total_answers = len(best_answers) + len(remaining_answers)

    return render(
        request,
        "peerskill/question_detail.html",
        {
            "question": question,
            "best_answers": best_answers,
            "remaining_answers": remaining_answers,
            "total_answers": total_answers,
            "is_faculty": is_faculty
        }
    )

@login_required
def edit_answer(request, answer_id):
    answer = get_object_or_404(Answer, id=answer_id)
    
    # Permissions: owner only, and not verified
    if answer.user != request.user:
        messages.error(request, "Permission denied.")
        return redirect('question_detail', question_id=answer.question.id)
    
    if answer.faculty_verified:
        messages.error(request, "Verified answers cannot be edited.")
        return redirect('question_detail', question_id=answer.question.id)
    
    if request.method == "POST":
        content = request.POST.get("content", "").strip()
        if content:
            answer.content = content
            if request.FILES.get('image'):
                answer.image = request.FILES['image']
            if request.FILES.get('video'):
                answer.video = request.FILES['video']
            if request.FILES.get('file'):
                answer.file = request.FILES['file']
            if request.FILES.get('voice_message'):
                answer.voice_message = request.FILES['voice_message']
            
            # Store YouTube link as provided
            youtube_link = request.POST.get("youtube_link", "").strip()
            if youtube_link:
                # Ensure it's a full URL if it's just the ID (unlikely but safe)
                if not youtube_link.startswith('http'):
                    youtube_link = f"https://www.youtube.com/watch?v={youtube_link}"
                answer.youtube_link = youtube_link
                
            answer.save()
            messages.success(request, "Answer updated.")
            return redirect('question_detail', question_id=answer.question.id)
        else:
            messages.error(request, "Content cannot be empty.")

    return render(request, "peerskill/edit_answer.html", {"answer": answer})

@login_required
def delete_answer(request, answer_id):
    answer = get_object_or_404(Answer, id=answer_id)
    
    # Permissions: owner only, and not verified
    if answer.user != request.user:
        messages.error(request, "Permission denied.")
    elif answer.faculty_verified:
        messages.error(request, "Verified answers cannot be deleted.")
    else:
        q_id = answer.question.id
        responder_name = answer.user.get_full_name()
        
        # ✅ Surgical Deletion: Remove ONLY notifications for this specific answer
        # 1. First attempt: Use the specific anchor link (Highest precision)
        deleted_count, _ = Notification.objects.filter(link__contains=f"#answer-{answer.id}").delete()
        
        # 2. Fallback: If no anchor-specific notification was found, delete EXACTLY ONE matching notification
        if deleted_count == 0:
            target = Notification.objects.filter(
                user=answer.question.user,
                message__contains=responder_name,
                link__contains=f"/question/{q_id}/"
            ).filter(
                message__contains="responded to your question"
            ).order_by('-created_at').first()
            
            if target:
                target.delete()
        
        answer.delete()
        messages.success(request, "Answer deleted.")
        return redirect('question_detail', question_id=q_id)
        
    return redirect('question_detail', question_id=answer.question.id)

# =========================
# POST ANSWERS
# =========================
@login_required
def post_answers(request, question_id):

    question = get_object_or_404(Question, id=question_id)

    # Prevent answering own question
    if question.user == request.user:
        messages.error(request, "You cannot answer your own question")
        return redirect('question_detail', question_id=question.id)

    if request.method == "POST":
        if FacultyProfile.objects.filter(user=request.user).exists():
            messages.error(request, "Faculty members cannot post answers; they can only verify existing ones.")
            return redirect('question_detail', question_id=question_id)

        content = request.POST.get("content", "").strip()
        image = request.FILES.get('image')
        video = request.FILES.get('video')
        file_attach = request.FILES.get('file')
        voice_message = request.FILES.get('voice_message')
        youtube_link = request.POST.get("youtube_link", "").strip()

        if not content and not image and not video and not file_attach and not voice_message and not youtube_link:
            messages.error(request, "Please add text or attach a file.")
        

        # Store YouTube link as provided
        if youtube_link:
            if not youtube_link.startswith('http'):
                youtube_link = f"https://www.youtube.com/watch?v={youtube_link}"
                
        if content or image or video or file_attach or voice_message or youtube_link: # Check if any content is provided
            answer = Answer.objects.create(
                question=question,
                user=request.user,
                content=content,
                image=image,
                video=video,
                file=file_attach,
                voice_message=voice_message,
                youtube_link=youtube_link
            )
            
            # ✅ Notify question poster
            Notification.objects.create(
                user=question.user,
                message=f"{request.user.get_full_name()} responded to your question: {question.content}",
                link=f"/question/{question.id}/#answer-{answer.id}"
            )
            
            messages.success(request, "Answer posted!")
        else:
            messages.error(request, "Content cannot be empty.")

        return redirect('question_detail', question_id=question_id)

    return render(
        request,
        "peerskill/post_answers.html",
        {
            "question": question
        }
    )
# =========================
# POST QUESTION
# =========================
@login_required 
def post_question(request):

    if FacultyProfile.objects.filter(user=request.user).exists():
        messages.error(request, "Faculty cannot post questions")
        return redirect('faculty_dashboard')

    if request.method == "POST":
        content = request.POST.get("content")

        if content:
            detected_domain = identify_domain(content)
            
            q = Question.objects.create(
                user=request.user,
                content=content,
                domain=detected_domain
            )
            create_domain_notifications(q)
            messages.success(request, f"Question posted! Tagged under: {detected_domain}")

    return redirect('student_dashboard')

@login_required
def delete_question(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    # Owner only
    if question.user != request.user:
        messages.error(request, "Permission denied.")
        return redirect('question_detail', question_id=question_id)
    
    # ✅ Delete all related notifications (for this question and all its answers)
    Notification.objects.filter(link__contains=f"/question/{question.id}/").delete()
    
    question.delete()
    messages.success(request, "Question deleted successfully.")
    return redirect('student_dashboard')

@login_required
def edit_question(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    
    if question.user != request.user:
        messages.error(request, "Permission denied.")
        return redirect('question_detail', question_id=question_id)
        
    if request.method == "POST":
        content = request.POST.get("content")
        if content:
            question.content = content
            question.domain = identify_domain(content)
            question.save()
            messages.success(request, "Question updated.")
            return redirect('question_detail', question_id=question_id)
            
    return render(request, 'peerskill/edit_question.html', {'question': question})


# =========================
# EDIT PROFILE
# =========================
@login_required
def edit_profile(request):
    is_faculty = FacultyProfile.objects.filter(user=request.user).exists()
    
    if is_faculty:
        profile = FacultyProfile.objects.get(user=request.user)
    else:
        profile = StudentProfile.objects.get(user=request.user)

@login_required
def edit_profile(request):
    is_faculty = hasattr(request.user, 'facultyprofile')
    profile = request.user.facultyprofile if is_faculty else request.user.studentprofile
    
    if request.method == "POST":
        changed = False
        if is_faculty:
            # Handle specialization comparison
            domains_list = request.POST.getlist("faculty_domains[]")
            new_specialization = ",".join(domains_list)
            if profile.specialization != new_specialization:
                profile.specialization = new_specialization
                changed = True
            
            # Handle College ID
            new_college_id = request.POST.get('college_id', '').strip()
            if profile.college_id != new_college_id:
                profile.college_id = new_college_id
                changed = True
        else:
            # Handle domains comparison
            domains_list = request.POST.getlist("student_domains[]")
            new_domains = ",".join(domains_list)
            if profile.domains != new_domains:
                profile.domains = new_domains
                changed = True
            
            # Semester, Batch, Department
            fields = ['semester', 'batch', 'department']
            for field in fields:
                new_val = request.POST.get(field, '').strip()
                if getattr(profile, field) != new_val:
                    setattr(profile, field, new_val)
                    changed = True

        # Photo selection logic
        if request.FILES.get('profile_photo'):
            profile.profile_photo = request.FILES['profile_photo']
            changed = True
        elif request.POST.get('remove_photo'):
            if profile.profile_photo:
                profile.profile_photo.delete()
                changed = True

        if changed:
            profile.save()
            messages.success(request, "Profile updated successfully.")
            return redirect('faculty_dashboard' if is_faculty else 'student_dashboard')
        else:
            messages.info(request, "No updates made to your profile.")
            return redirect('edit_profile')

    return render(request, 'peerskill/edit_profile.html', {
        'profile': profile,
        'is_faculty': is_faculty
    })

# =========================
# LIKE & VERIFY ANSWERS
# =========================
@login_required
def like_answer(request, answer_id):
    answer = get_object_or_404(Answer, id=answer_id)
    if answer.likes.filter(id=request.user.id).exists():
        answer.likes.remove(request.user)
        liked = False
    else:
        answer.likes.add(request.user)
        liked = True
    
    if liked:
        Notification.objects.create(
            user=answer.user,
            message=f"{request.user.get_full_name()} liked your answer!",
            link=f"/question/{answer.question.id}/#answer-{answer.id}"
        )

    return JsonResponse({
        'liked': liked,
        'count': answer.total_likes()
    })

@login_required
def downvote_answer(request, answer_id):
    answer = get_object_or_404(Answer, id=answer_id)
    if answer.downvotes.filter(id=request.user.id).exists():
        answer.downvotes.remove(request.user)
        downvoted = False
    else:
        answer.downvotes.add(request.user)
        downvoted = True
        
    return JsonResponse({
        'downvoted': downvoted,
        'count': answer.total_downvotes()
    })

@login_required
def rate_answer(request, answer_id):
    if request.method == "POST":
        import json
        data = json.loads(request.body)
        score = int(data.get('score', 0))
        
        if 1 <= score <= 5:
            answer = get_object_or_404(Answer, id=answer_id)
            
            # ✅ Restriction: Users cannot rate their own answers
            if answer.user == request.user:
                return JsonResponse({'success': False, 'message': 'You cannot rate your own answer.'})
                
            rating, created = AnswerRating.objects.get_or_create(
                user=request.user,
                answer=answer,
                defaults={'score': score}
            )
            if not created:
                rating.score = score
                rating.save()
            
            # ✅ Notify answer responder
            Notification.objects.create(
                user=answer.user,
                message=f"{request.user.get_full_name()} rated your answer with {score} stars!",
                link=f"/question/{answer.question.id}/#answer-{answer.id}"
            )
                
            return JsonResponse({
                'success': True,
                'average': answer.average_rating(),
                'count': answer.ratings.count()
            })
    return JsonResponse({'success': False}, status=400)

@login_required
def verify_answer(request, answer_id):
    if not FacultyProfile.objects.filter(user=request.user).exists():
        messages.error(request, "Only faculty can verify answers.")
        return redirect('student_dashboard')

    answer = get_object_or_404(Answer, id=answer_id)
    answer.faculty_verified = not answer.faculty_verified
    answer.save()

    # ✅ Notify both posters
    if answer.faculty_verified:
        # To responder
        Notification.objects.create(
            user=answer.user,
            message=f"Your answer was verified by Faculty {request.user.get_full_name()}!",
            link=f"/question/{answer.question.id}/#answer-{answer.id}"
        )
        # To question poster
        Notification.objects.create(
            user=answer.question.user,
            message=f"Faculty {request.user.get_full_name()} verified an answer to your question.",
            link=f"/question/{answer.question.id}/#answer-{answer.id}"
        )

    msg = "Answer verified!" if answer.faculty_verified else "Answer unverified."
    messages.success(request, msg)
    return redirect('question_detail', question_id=answer.question.id)

# =========================
# COMMENTS
# =========================
@login_required
def add_comment(request, answer_id):
    if request.method == "POST":
        content = request.POST.get("content", "").strip()
        answer = get_object_or_404(Answer, id=answer_id)
        if content:
            Comment.objects.create(
                user=request.user,
                answer=answer,
                content=content
            )
            # Notify answer responder
            Notification.objects.create(
                user=answer.user,
                message=f"{request.user.get_full_name()} commented on your answer: {content}",
                link=f"/question/{answer.question.id}/#answer-{answer.id}"
            )
            messages.success(request, "Comment added.")
        return redirect('question_detail', question_id=answer.question.id)
    return redirect('home')

