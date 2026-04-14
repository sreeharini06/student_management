from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from datetime import datetime, timedelta
import csv
from io import BytesIO

from .models import (
    Student, Attendance, Marks, Class, Subject,
    UserProfile, ActivityLog, User
)
from .forms import (
    UserRegistrationForm, StudentForm, AttendanceForm,
    MarksForm, ClassForm, SubjectForm, BulkAttendanceForm,
    AttendanceReportForm, MarksReportForm, AdminAddStudentForm,
    AdminAddFacultyForm, FacultyAddStudentForm
)
from .decorators import admin_required, teacher_required, role_required
from .utils import (
    log_activity, get_client_ip, get_dashboard_stats,
    calculate_student_performance, get_class_statistics,
    get_attendance_report, get_marks_report
)


# ============= Authentication Views =============

def login_view(request):
    """Main login page - shows role selection"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'management/login_select.html')


def admin_login_view(request):
    """Handle admin login"""
    if request.user.is_authenticated:
        return redirect('admin_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            try:
                if user.profile.role == 'admin':
                    login(request, user)
                    log_activity(
                        user=user,
                        action='login',
                        description=f'{user.username} logged in as admin',
                        ip_address=get_client_ip(request)
                    )
                    messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
                    return redirect('admin_dashboard')
                else:
                    messages.error(request, 'Access denied. Admin credentials required.')
            except UserProfile.DoesNotExist:
                messages.error(request, 'Invalid admin account.')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'management/admin_login.html')


def faculty_login_view(request):
    """Handle faculty/teacher login"""
    if request.user.is_authenticated:
        return redirect('faculty_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            try:
                if user.profile.role == 'teacher':
                    login(request, user)
                    log_activity(
                        user=user,
                        action='login',
                        description=f'{user.username} logged in as teacher',
                        ip_address=get_client_ip(request)
                    )
                    messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
                    return redirect('faculty_dashboard')
                else:
                    messages.error(request, 'Access denied. Faculty credentials required.')
            except UserProfile.DoesNotExist:
                messages.error(request, 'Invalid faculty account.')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'management/faculty_login.html')


def student_login_view(request):
    """Handle student login"""
    if request.user.is_authenticated:
        return redirect('student_dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            try:
                if user.profile.role == 'student':
                    login(request, user)
                    log_activity(
                        user=user,
                        action='login',
                        description=f'{user.username} logged in as student',
                        ip_address=get_client_ip(request)
                    )
                    messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
                    return redirect('student_dashboard')
                else:
                    messages.error(request, 'Access denied. Student credentials required.')
            except UserProfile.DoesNotExist:
                messages.error(request, 'Invalid student account.')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'management/student_login.html')


def logout_view(request):
    """Handle logout"""
    if request.user.is_authenticated:
        log_activity(
            user=request.user,
            action='logout',
            description=f'{request.user.username} logged out',
            ip_address=get_client_ip(request)
        )
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')


# ============= Admin Add Student/Faculty Views =============

@login_required
@admin_required
def admin_add_student(request):
    """Admin can add a new student with complete profile details"""
    if request.method == 'POST':
        form = AdminAddStudentForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save(commit=False)
            user.save()
            # Create user profile with student role
            profile = user.profile
            profile.role = 'student'
            profile.phone = form.cleaned_data.get('phone')
            profile.address = form.cleaned_data.get('address')
            profile.save()
            
            # Create student record with all details
            Student.objects.create(
                user=user,
                roll_number=form.cleaned_data.get('roll_number'),
                first_name=form.cleaned_data.get('first_name'),
                last_name=form.cleaned_data.get('last_name'),
                date_of_birth=form.cleaned_data.get('date_of_birth'),
                gender=form.cleaned_data.get('gender'),
                email=form.cleaned_data.get('email'),
                phone=form.cleaned_data.get('phone'),
                parent_phone=form.cleaned_data.get('parent_phone'),
                address=form.cleaned_data.get('address'),
                class_assigned=form.cleaned_data.get('class_assigned'),
                admission_date=form.cleaned_data.get('admission_date') or timezone.now().date(),
                photo=form.cleaned_data.get('photo'),
                is_active=form.cleaned_data.get('is_active', True)
            )
            
            log_activity(
                user=request.user,
                action='create',
                description=f'Admin added student: {user.username} ({form.cleaned_data.get("roll_number")})',
                ip_address=get_client_ip(request)
            )
            messages.success(request, f'Student "{user.get_full_name()}" (Roll: {form.cleaned_data.get("roll_number")}) created successfully!')
            return redirect('student_list')
    else:
        form = AdminAddStudentForm()
    
    return render(request, 'management/admin_add_student.html', {'form': form})


@login_required
@admin_required
def admin_add_faculty(request):
    """Admin can add a new faculty with user account"""
    if request.method == 'POST':
        form = AdminAddFacultyForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.save()
            # Create user profile with teacher role
            profile = user.profile
            profile.role = 'teacher'
            profile.phone = form.cleaned_data.get('phone')
            profile.save()
            log_activity(
                user=request.user,
                action='create',
                description=f'Admin added faculty user: {user.username}',
                ip_address=get_client_ip(request)
            )
            messages.success(request, f'Faculty account "{user.username}" created successfully!')
            return redirect('admin_dashboard')
    else:
        form = AdminAddFacultyForm()
    
    return render(request, 'management/admin_add_faculty.html', {'form': form})


# ============= Faculty Add Student View =============

@login_required
@teacher_required
def faculty_add_student(request):
    """Faculty can add a new student with complete profile details"""
    if request.method == 'POST':
        form = FacultyAddStudentForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save(commit=False)
            user.save()
            # Create user profile with student role
            profile = user.profile
            profile.role = 'student'
            profile.phone = form.cleaned_data.get('phone')
            profile.address = form.cleaned_data.get('address')
            profile.save()
            
            # Create student record with all details
            Student.objects.create(
                user=user,
                roll_number=form.cleaned_data.get('roll_number'),
                first_name=form.cleaned_data.get('first_name'),
                last_name=form.cleaned_data.get('last_name'),
                date_of_birth=form.cleaned_data.get('date_of_birth'),
                gender=form.cleaned_data.get('gender'),
                email=form.cleaned_data.get('email'),
                phone=form.cleaned_data.get('phone'),
                parent_phone=form.cleaned_data.get('parent_phone'),
                address=form.cleaned_data.get('address'),
                class_assigned=form.cleaned_data.get('class_assigned'),
                admission_date=form.cleaned_data.get('admission_date') or timezone.now().date(),
                photo=form.cleaned_data.get('photo'),
                is_active=form.cleaned_data.get('is_active', True)
            )
            
            log_activity(
                user=request.user,
                action='create',
                description=f'Faculty added student: {user.username} ({form.cleaned_data.get("roll_number")})',
                ip_address=get_client_ip(request)
            )
            messages.success(request, f'Student "{user.get_full_name()}" (Roll: {form.cleaned_data.get("roll_number")}) created successfully!')
            return redirect('student_list')
    else:
        form = FacultyAddStudentForm()
    
    return render(request, 'management/faculty_add_student.html', {'form': form})


# ============= Dashboard Views =============

@login_required
def dashboard(request):
    """Main dashboard - redirects to role-specific dashboard"""
    try:
        user_role = request.user.profile.role
        if user_role == 'admin':
            return redirect('admin_dashboard')
        elif user_role == 'teacher':
            return redirect('faculty_dashboard')
        else:
            return redirect('student_dashboard')
    except UserProfile.DoesNotExist:
        messages.error(request, 'User profile not found.')
        return redirect('login')


@login_required
def admin_dashboard(request):
    """Admin dashboard"""
    try:
        if request.user.profile.role != 'admin':
            messages.error(request, 'Access denied.')
            return redirect('login')
    except UserProfile.DoesNotExist:
        messages.error(request, 'User profile not found.')
        return redirect('login')
    
    stats = get_dashboard_stats()
    
    context = {
        'stats': stats,
        'total_users': User.objects.count(),
        'recent_students': Student.objects.filter(is_active=True).order_by('-created_at')[:5],
        'recent_activities': ActivityLog.objects.all().order_by('-timestamp')[:10],
        'pending_faculty': User.objects.filter(profile__role='teacher', is_active=False).count(),
    }
    
    return render(request, 'management/admin_dashboard.html', context)


@login_required
def faculty_dashboard(request):
    """Faculty/Teacher dashboard"""
    try:
        if request.user.profile.role != 'teacher':
            messages.error(request, 'Access denied.')
            return redirect('login')
    except UserProfile.DoesNotExist:
        messages.error(request, 'User profile not found.')
        return redirect('login')
    
    stats = get_dashboard_stats()
    
    context = {
        'stats': stats,
        'classes_taught': Class.objects.filter(class_teacher=request.user),
        'subjects_taught': Subject.objects.filter(teacher=request.user),
        'total_classes': Class.objects.filter(class_teacher=request.user).count(),
        'total_subjects': Subject.objects.filter(teacher=request.user).count(),
    }
    
    return render(request, 'management/faculty_dashboard.html', context)


@login_required
def student_dashboard(request):
    """Student dashboard"""
    try:
        if request.user.profile.role != 'student':
            messages.error(request, 'Access denied.')
            return redirect('login')
    except UserProfile.DoesNotExist:
        messages.error(request, 'User profile not found.')
        return redirect('login')
    
    stats = get_dashboard_stats()
    
    context = {
        'stats': stats,
    }
    
    # Get student's own data
    try:
        student = Student.objects.get(user=request.user)
        context['student'] = student
        context['attendance_percentage'] = student.get_attendance_percentage()
        context['performance'] = calculate_student_performance(student)
        context['recent_marks'] = Marks.objects.filter(student=student).order_by('-exam_date')[:5]
        context['recent_attendance'] = Attendance.objects.filter(student=student).order_by('-date')[:7]
    except Student.DoesNotExist:
        messages.warning(request, 'Student profile not found. Please contact administrator.')
    
    return render(request, 'management/student_dashboard.html', context)


@login_required
def student_profile_edit(request):
    """Allow students to edit their own profile"""
    try:
        if request.user.profile.role != 'student':
            messages.error(request, 'Access denied.')
            return redirect('login')
    except UserProfile.DoesNotExist:
        messages.error(request, 'User profile not found.')
        return redirect('login')
    
    try:
        student = Student.objects.get(user=request.user)
    except Student.DoesNotExist:
        messages.error(request, 'Student profile not found. Please contact administrator.')
        return redirect('student_dashboard')
    
    if request.method == 'POST':
        from .forms import StudentProfileEditForm
        form = StudentProfileEditForm(request.POST, request.FILES, instance=student)
        if form.is_valid():
            student = form.save()
            # Also update user model fields
            request.user.first_name = student.first_name
            request.user.last_name = student.last_name
            request.user.email = student.email
            request.user.save()
            
            log_activity(
                user=request.user,
                action='update',
                description=f'{request.user.username} updated their profile',
                ip_address=get_client_ip(request)
            )
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('student_dashboard')
    else:
        from .forms import StudentProfileEditForm
        form = StudentProfileEditForm(instance=student)
    
    return render(request, 'management/student_profile_edit.html', {'form': form, 'student': student})


# ============= Student Management Views =============

@login_required
@role_required(['admin', 'teacher'])
def student_list(request):
    """List all students with search and filter"""
    query = request.GET.get('q', '')
    class_filter = request.GET.get('class', '')
    
    students = Student.objects.filter(is_active=True)
    
    if query:
        students = students.filter(
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(roll_number__icontains=query) |
            Q(email__icontains=query)
        )
    
    if class_filter:
        students = students.filter(class_assigned_id=class_filter)
    
    students = students.order_by('class_assigned', 'roll_number')
    classes = Class.objects.all()
    
    context = {
        'students': students,
        'classes': classes,
        'query': query,
        'class_filter': class_filter,
    }
    
    return render(request, 'management/student_list.html', context)


@login_required
@admin_required
def student_create(request):
    """Create new student"""
    if request.method == 'POST':
        form = StudentForm(request.POST)
        if form.is_valid():
            student = form.save()
            log_activity(
                user=request.user,
                action='create',
                description=f'Created student: {student.full_name}',
                ip_address=get_client_ip(request)
            )
            messages.success(request, f'Student {student.full_name} created successfully.')
            return redirect('student_list')
    else:
        form = StudentForm()
    
    return render(request, 'management/student_form.html', {'form': form, 'action': 'Create'})


@login_required
@role_required(['admin', 'teacher'])
def student_detail(request, pk):
    """View student details"""
    student = get_object_or_404(Student, pk=pk)
    
    # Get recent marks and attendance
    recent_marks = Marks.objects.filter(student=student).order_by('-exam_date')[:10]
    recent_attendance = Attendance.objects.filter(student=student).order_by('-date')[:10]
    
    context = {
        'student': student,
        'recent_marks': recent_marks,
        'recent_attendance': recent_attendance,
        'attendance_percentage': student.get_attendance_percentage(),
    }
    
    return render(request, 'management/student_detail.html', context)


@login_required
@admin_required
def student_update(request, pk):
    """Update student information"""
    student = get_object_or_404(Student, pk=pk)
    
    if request.method == 'POST':
        form = StudentForm(request.POST, instance=student)
        if form.is_valid():
            student = form.save()
            log_activity(
                user=request.user,
                action='update',
                description=f'Updated student: {student.full_name}',
                ip_address=get_client_ip(request)
            )
            messages.success(request, f'Student {student.full_name} updated successfully.')
            return redirect('student_detail', pk=student.pk)
    else:
        form = StudentForm(instance=student)
    
    return render(request, 'management/student_form.html', {'form': form, 'action': 'Update', 'student': student})


@login_required
@admin_required
def student_delete(request, pk):
    """Delete student"""
    student = get_object_or_404(Student, pk=pk)
    
    if request.method == 'POST':
        student_name = student.full_name
        student.is_active = False
        student.save()
        log_activity(
            user=request.user,
            action='delete',
            description=f'Deleted student: {student_name}',
            ip_address=get_client_ip(request)
        )
        messages.success(request, f'Student {student_name} deleted successfully.')
        return redirect('student_list')
    
    return render(request, 'management/student_confirm_delete.html', {'student': student})


# ============= Attendance Management Views =============

@login_required
@role_required(['admin', 'teacher'])
def attendance_list(request):
    """List attendance records"""
    date = request.GET.get('date', timezone.now().date())
    class_filter = request.GET.get('class', '')
    
    attendance = Attendance.objects.filter(date=date)
    
    if class_filter:
        attendance = attendance.filter(student__class_assigned_id=class_filter)
    
    attendance = attendance.order_by('student__roll_number')
    classes = Class.objects.all()
    
    context = {
        'attendance_records': attendance,
        'classes': classes,
        'date': date,
        'class_filter': class_filter,
    }
    
    return render(request, 'management/attendance_list.html', context)


@login_required
@role_required(['admin', 'teacher'])
def attendance_mark(request):
    """Mark attendance for individual student"""
    if request.method == 'POST':
        form = AttendanceForm(request.POST)
        if form.is_valid():
            attendance = form.save(commit=False)
            attendance.marked_by = request.user
            attendance.save()
            log_activity(
                user=request.user,
                action='mark_attendance',
                description=f'Marked attendance for {attendance.student.full_name}',
                ip_address=get_client_ip(request)
            )
            messages.success(request, 'Attendance marked successfully.')
            return redirect('attendance_list')
    else:
        form = AttendanceForm()
    
    return render(request, 'management/attendance_form.html', {'form': form})


@login_required
@role_required(['admin', 'teacher'])
def attendance_bulk_mark(request):
    """Mark attendance for multiple students at once"""
    if request.method == 'POST':
        form = BulkAttendanceForm(request.POST)
        if form.is_valid():
            class_obj = form.cleaned_data['class_assigned']
            subject = form.cleaned_data['subject']
            date = form.cleaned_data['date']
            
            students = Student.objects.filter(class_assigned=class_obj, is_active=True)
            
            marked_count = 0
            for student in students:
                status = request.POST.get(f'status_{student.id}', 'absent')
                
                # Create or update attendance
                attendance, created = Attendance.objects.update_or_create(
                    student=student,
                    subject=subject,
                    date=date,
                    defaults={
                        'status': status,
                        'marked_by': request.user
                    }
                )
                marked_count += 1
            
            log_activity(
                user=request.user,
                action='bulk_attendance',
                description=f'Marked attendance for {marked_count} students in {class_obj.name}',
                ip_address=get_client_ip(request)
            )
            messages.success(request, f'Attendance marked for {marked_count} students.')
            return redirect('attendance_list')
    else:
        form = BulkAttendanceForm()
    
    # If class and subject are selected, show students
    class_id = request.GET.get('class')
    subject_id = request.GET.get('subject')
    students = None
    
    if class_id and subject_id:
        students = Student.objects.filter(class_assigned_id=class_id, is_active=True).order_by('roll_number')
    
    return render(request, 'management/attendance_bulk_form.html', {
        'form': form,
        'students': students
    })


# ============= Marks Management Views =============

@login_required
@role_required(['admin', 'teacher'])
def marks_list(request):
    """List all marks"""
    class_filter = request.GET.get('class', '')
    subject_filter = request.GET.get('subject', '')
    
    marks = Marks.objects.all()
    
    if class_filter:
        marks = marks.filter(student__class_assigned_id=class_filter)
    
    if subject_filter:
        marks = marks.filter(subject_id=subject_filter)
    
    marks = marks.order_by('-exam_date', 'student__roll_number')
    classes = Class.objects.all()
    subjects = Subject.objects.all()
    
    context = {
        'marks': marks,
        'classes': classes,
        'subjects': subjects,
        'class_filter': class_filter,
        'subject_filter': subject_filter,
    }
    
    return render(request, 'management/marks_list.html', context)


@login_required
@role_required(['admin', 'teacher'])
def marks_create(request):
    """Create new marks entry"""
    if request.method == 'POST':
        form = MarksForm(request.POST)
        if form.is_valid():
            marks = form.save(commit=False)
            marks.entered_by = request.user
            marks.save()
            log_activity(
                user=request.user,
                action='enter_marks',
                description=f'Entered marks for {marks.student.full_name} in {marks.subject.name}',
                ip_address=get_client_ip(request)
            )
            messages.success(request, 'Marks entered successfully.')
            return redirect('marks_list')
    else:
        form = MarksForm()
    
    return render(request, 'management/marks_form.html', {'form': form, 'action': 'Create'})


@login_required
@role_required(['admin', 'teacher'])
def marks_update(request, pk):
    """Update marks entry"""
    marks = get_object_or_404(Marks, pk=pk)
    
    if request.method == 'POST':
        form = MarksForm(request.POST, instance=marks)
        if form.is_valid():
            marks = form.save()
            log_activity(
                user=request.user,
                action='update_marks',
                description=f'Updated marks for {marks.student.full_name} in {marks.subject.name}',
                ip_address=get_client_ip(request)
            )
            messages.success(request, 'Marks updated successfully.')
            return redirect('marks_list')
    else:
        form = MarksForm(instance=marks)
    
    return render(request, 'management/marks_form.html', {'form': form, 'action': 'Update', 'marks': marks})


@login_required
@role_required(['admin', 'teacher'])
def marks_delete(request, pk):
    """Delete marks entry"""
    marks = get_object_or_404(Marks, pk=pk)
    
    if request.method == 'POST':
        student_name = marks.student.full_name
        subject_name = marks.subject.name
        marks.delete()
        log_activity(
            user=request.user,
            action='delete_marks',
            description=f'Deleted marks for {student_name} in {subject_name}',
            ip_address=get_client_ip(request)
        )
        messages.success(request, 'Marks deleted successfully.')
        return redirect('marks_list')
    
    return render(request, 'management/marks_confirm_delete.html', {'marks': marks})


# ============= Class Management Views =============

@login_required
@role_required(['admin', 'teacher'])
def class_list(request):
    """List all classes"""
    classes = Class.objects.all().order_by('name')
    
    context = {
        'classes': classes,
    }
    
    return render(request, 'management/class_list.html', context)


@login_required
@admin_required
def class_create(request):
    """Create new class"""
    if request.method == 'POST':
        form = ClassForm(request.POST)
        if form.is_valid():
            class_obj = form.save()
            log_activity(
                user=request.user,
                action='create',
                description=f'Created class: {class_obj.name}',
                ip_address=get_client_ip(request)
            )
            messages.success(request, f'Class {class_obj.name} created successfully.')
            return redirect('class_list')
    else:
        form = ClassForm()
    
    return render(request, 'management/class_form.html', {'form': form, 'action': 'Create'})


@login_required
@admin_required
def class_update(request, pk):
    """Update class information"""
    class_obj = get_object_or_404(Class, pk=pk)
    
    if request.method == 'POST':
        form = ClassForm(request.POST, instance=class_obj)
        if form.is_valid():
            class_obj = form.save()
            log_activity(
                user=request.user,
                action='update',
                description=f'Updated class: {class_obj.name}',
                ip_address=get_client_ip(request)
            )
            messages.success(request, f'Class {class_obj.name} updated successfully.')
            return redirect('class_list')
    else:
        form = ClassForm(instance=class_obj)
    
    return render(request, 'management/class_form.html', {'form': form, 'action': 'Update', 'class': class_obj})


# ============= Subject Management Views =============

@login_required
@role_required(['admin', 'teacher'])
def subject_list(request):
    """List all subjects"""
    subjects = Subject.objects.all().order_by('name')
    
    context = {
        'subjects': subjects,
    }
    
    return render(request, 'management/subject_list.html', context)


@login_required
@admin_required
def subject_create(request):
    """Create new subject"""
    if request.method == 'POST':
        form = SubjectForm(request.POST)
        if form.is_valid():
            subject = form.save()
            log_activity(
                user=request.user,
                action='create',
                description=f'Created subject: {subject.name}',
                ip_address=get_client_ip(request)
            )
            messages.success(request, f'Subject {subject.name} created successfully.')
            return redirect('subject_list')
    else:
        form = SubjectForm()
    
    return render(request, 'management/subject_form.html', {'form': form, 'action': 'Create'})


@login_required
@admin_required
def subject_update(request, pk):
    """Update subject information"""
    subject = get_object_or_404(Subject, pk=pk)
    
    if request.method == 'POST':
        form = SubjectForm(request.POST, instance=subject)
        if form.is_valid():
            subject = form.save()
            log_activity(
                user=request.user,
                action='update',
                description=f'Updated subject: {subject.name}',
                ip_address=get_client_ip(request)
            )
            messages.success(request, f'Subject {subject.name} updated successfully.')
            return redirect('subject_list')
    else:
        form = SubjectForm(instance=subject)
    
    return render(request, 'management/subject_form.html', {'form': form, 'action': 'Update', 'subject': subject})


# ============= Report Views =============

@login_required
@role_required(['admin', 'teacher'])
def reports_menu(request):
    """Reports menu"""
    return render(request, 'management/reports_menu.html')


@login_required
@role_required(['admin', 'teacher'])
def attendance_report(request):
    """Generate attendance report"""
    if request.method == 'POST':
        form = AttendanceReportForm(request.POST)
        if form.is_valid():
            report_data = get_attendance_report(
                class_obj=form.cleaned_data.get('class_assigned'),
                start_date=form.cleaned_data.get('start_date'),
                end_date=form.cleaned_data.get('end_date')
            )
            context = {
                'form': form,
                'report_data': report_data,
                'filters': form.cleaned_data,
            }
            return render(request, 'management/attendance_report.html', context)
    else:
        form = AttendanceReportForm()
    
    return render(request, 'management/attendance_report.html', {'form': form})


@login_required
@role_required(['admin', 'teacher'])
def marks_report(request):
    """Generate marks report"""
    if request.method == 'POST':
        form = MarksReportForm(request.POST)
        if form.is_valid():
            report_data = get_marks_report(
                class_obj=form.cleaned_data.get('class_assigned'),
                subject=form.cleaned_data.get('subject'),
                exam_type=form.cleaned_data.get('exam_type')
            )
            context = {
                'form': form,
                'report_data': report_data,
                'filters': form.cleaned_data,
            }
            return render(request, 'management/marks_report.html', context)
    else:
        form = MarksReportForm()
    
    return render(request, 'management/marks_report.html', {'form': form})


# ============= Export Views =============

@login_required
@role_required(['admin', 'teacher'])
def export_students_csv(request):
    """Export students list to CSV"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="students.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Roll Number', 'Name', 'Class', 'Email', 'Phone', 'Status'])
    
    students = Student.objects.filter(is_active=True).order_by('class_assigned', 'roll_number')
    
    for student in students:
        writer.writerow([
            student.roll_number,
            student.get_full_name(),
            f"{student.class_assigned.name} - {student.class_assigned.section}",
            student.email,
            student.phone,
            'Active' if student.is_active else 'Inactive'
        ])
    
    log_activity(
        user=request.user,
        action='export',
        description='Exported students list to CSV',
        ip_address=get_client_ip(request)
    )
    
    return response


@login_required
@role_required(['admin', 'teacher'])
def export_attendance_csv(request):
    """Export attendance records to CSV"""
    date = request.GET.get('date', timezone.now().date())
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="attendance_{date}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Date', 'Roll Number', 'Student Name', 'Class', 'Subject', 'Status'])
    
    attendance = Attendance.objects.filter(date=date).order_by('student__roll_number')
    
    for record in attendance:
        writer.writerow([
            record.date,
            record.student.roll_number,
            record.student.get_full_name(),
            f"{record.student.class_assigned.name} - {record.student.class_assigned.section}",
            record.subject.name,
            record.status.title()
        ])
    
    log_activity(
        user=request.user,
        action='export',
        description=f'Exported attendance records for {date}',
        ip_address=get_client_ip(request)
    )
    
    return response


# ============= User Management Views =============

@login_required
@admin_required
def user_list(request):
    """List all users"""
    users = User.objects.all().order_by('-date_joined')
    
    context = {
        'users': users,
    }
    
    return render(request, 'management/user_list.html', context)
