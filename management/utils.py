from django.db.models import Count, Q, Avg
from django.utils import timezone
from datetime import datetime, timedelta
from .models import Student, Attendance, Marks, ActivityLog, Class, Subject


def log_activity(user, action, description, model_name=None, object_id=None, ip_address=None):
    """
    Helper function to log user activities
    """
    ActivityLog.objects.create(
        user=user,
        action=action,
        model_name=model_name,
        object_id=object_id,
        description=description,
        ip_address=ip_address
    )


def get_client_ip(request):
    """
    Get client's IP address from request
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_dashboard_stats():
    """
    Get statistics for dashboard
    """
    today = timezone.now().date()
    
    # Total counts
    total_students = Student.objects.filter(is_active=True).count()
    total_classes = Class.objects.count()
    total_subjects = Subject.objects.count()
    
    # Today's attendance
    today_attendance = Attendance.objects.filter(date=today)
    total_present_today = today_attendance.filter(status='P').count()
    total_absent_today = today_attendance.filter(status='A').count()
    
    # Overall attendance percentage
    if total_students > 0:
        attendance_percentage = round((total_present_today / total_students) * 100, 2) if total_students else 0
    else:
        attendance_percentage = 0
    
    # Recent activities
    recent_activities = ActivityLog.objects.select_related('user').order_by('-timestamp')[:10]
    
    return {
        'total_students': total_students,
        'total_classes': total_classes,
        'total_subjects': total_subjects,
        'total_present_today': total_present_today,
        'total_absent_today': total_absent_today,
        'attendance_percentage': attendance_percentage,
        'recent_activities': recent_activities,
    }


def calculate_student_performance(student):
    """
    Calculate overall performance for a student
    """
    marks = Marks.objects.filter(student=student)
    
    if not marks.exists():
        return {
            'average_percentage': 0,
            'total_exams': 0,
            'passed_exams': 0,
            'failed_exams': 0,
        }
    
    total_exams = marks.count()
    total_percentage = sum([mark.get_percentage() for mark in marks])
    average_percentage = round(total_percentage / total_exams, 2)
    
    passed_exams = sum([1 for mark in marks if mark.is_pass()])
    failed_exams = total_exams - passed_exams
    
    return {
        'average_percentage': average_percentage,
        'total_exams': total_exams,
        'passed_exams': passed_exams,
        'failed_exams': failed_exams,
    }


def get_class_statistics(class_obj):
    """
    Get statistics for a specific class
    """
    students = Student.objects.filter(class_assigned=class_obj, is_active=True)
    student_count = students.count()
    
    if student_count == 0:
        return {
            'student_count': 0,
            'average_attendance': 0,
            'subjects_count': 0,
        }
    
    # Calculate average attendance for the class
    total_attendance_percentage = sum([s.get_attendance_percentage() for s in students])
    average_attendance = round(total_attendance_percentage / student_count, 2) if student_count else 0
    
    # Count subjects
    subjects_count = class_obj.subjects.count()
    
    return {
        'student_count': student_count,
        'average_attendance': average_attendance,
        'subjects_count': subjects_count,
    }


def get_attendance_report(class_obj=None, start_date=None, end_date=None):
    """
    Generate attendance report for a class or all classes within a date range
    """
    attendance_records = Attendance.objects.all()
    
    if class_obj:
        attendance_records = attendance_records.filter(student__class_assigned=class_obj)
    
    if start_date:
        attendance_records = attendance_records.filter(date__gte=start_date)
    
    if end_date:
        attendance_records = attendance_records.filter(date__lte=end_date)
    
    # Aggregate statistics
    total_records = attendance_records.count()
    present_count = attendance_records.filter(status='P').count()
    absent_count = attendance_records.filter(status='A').count()
    late_count = attendance_records.filter(status='L').count()
    excused_count = attendance_records.filter(status='E').count()
    
    return {
        'total_records': total_records,
        'present_count': present_count,
        'absent_count': absent_count,
        'late_count': late_count,
        'excused_count': excused_count,
        'attendance_records': attendance_records.select_related('student', 'marked_by').order_by('-date'),
    }


def get_marks_report(class_obj=None, subject=None, exam_type=None):
    """
    Generate marks report filtered by class, subject, and exam type
    """
    marks_records = Marks.objects.all()
    
    if class_obj:
        marks_records = marks_records.filter(student__class_assigned=class_obj)
    
    if subject:
        marks_records = marks_records.filter(subject=subject)
    
    if exam_type:
        marks_records = marks_records.filter(exam_type=exam_type)
    
    # Calculate statistics
    if marks_records.exists():
        total_marks = marks_records.count()
        average_marks = marks_records.aggregate(Avg('marks_obtained'))['marks_obtained__avg']
        passed_count = sum([1 for mark in marks_records if mark.is_pass()])
        failed_count = total_marks - passed_count
    else:
        total_marks = 0
        average_marks = 0
        passed_count = 0
        failed_count = 0
    
    return {
        'total_marks': total_marks,
        'average_marks': round(average_marks, 2) if average_marks else 0,
        'passed_count': passed_count,
        'failed_count': failed_count,
        'marks_records': marks_records.select_related('student', 'subject', 'entered_by').order_by('-exam_date'),
    }
