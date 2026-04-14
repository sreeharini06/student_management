from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .forms import CustomPasswordResetForm, CustomSetPasswordForm

urlpatterns = [
    path('', views.login_view, name='login'),
    path('login/', views.login_view, name='login_select'),
    path('admin-login/', views.admin_login_view, name='admin_login'),
    path('faculty-login/', views.faculty_login_view, name='faculty_login'),
    path('student-login/', views.student_login_view, name='student_login'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('faculty-dashboard/', views.faculty_dashboard, name='faculty_dashboard'),
    path('student-dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student/profile/edit/', views.student_profile_edit, name='student_profile_edit'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('management/add-student/', views.admin_add_student, name='admin_add_student'),
    path('management/add-faculty/', views.admin_add_faculty, name='admin_add_faculty'),
    path('faculty/add-student/', views.faculty_add_student, name='faculty_add_student'),
    path('students/', views.student_list, name='student_list'),
    path('students/create/', views.admin_add_student, name='student_create'),  # Redirect to admin_add_student
    path('students/<int:pk>/', views.student_detail, name='student_detail'),
    path('students/<int:pk>/update/', views.student_update, name='student_update'),
    path('students/<int:pk>/delete/', views.student_delete, name='student_delete'),
    path('attendance/', views.attendance_list, name='attendance_list'),
    path('attendance/mark/', views.attendance_mark, name='attendance_mark'),
    path('attendance/bulk/', views.attendance_bulk_mark, name='attendance_bulk_mark'),
    path('marks/', views.marks_list, name='marks_list'),
    path('marks/create/', views.marks_create, name='marks_create'),
    path('marks/<int:pk>/update/', views.marks_update, name='marks_update'),
    path('marks/<int:pk>/delete/', views.marks_delete, name='marks_delete'),
    path('classes/', views.class_list, name='class_list'),
    path('classes/create/', views.class_create, name='class_create'),
    path('classes/<int:pk>/update/', views.class_update, name='class_update'),
    path('subjects/', views.subject_list, name='subject_list'),
    path('subjects/create/', views.subject_create, name='subject_create'),
    path('subjects/<int:pk>/update/', views.subject_update, name='subject_update'),
    path('reports/', views.reports_menu, name='reports_menu'),
    path('reports/attendance/', views.attendance_report, name='attendance_report'),
    path('reports/marks/', views.marks_report, name='marks_report'),
    path('export/students/', views.export_students_csv, name='export_students_csv'),
    path('export/attendance/', views.export_attendance_csv, name='export_attendance_csv'),
    path('users/', views.user_list, name='user_list'),
    
    # Password reset URLs
    path('password-reset/', 
         auth_views.PasswordResetView.as_view(
             template_name='management/password_reset.html',
             form_class=CustomPasswordResetForm
         ), 
         name='password_reset'),
    path('password-reset/done/', 
         auth_views.PasswordResetDoneView.as_view(
             template_name='management/password_reset_done.html'
         ), 
         name='password_reset_done'),
    path('password-reset-confirm/<uidb64>/<token>/', 
         auth_views.PasswordResetConfirmView.as_view(
             template_name='management/password_reset_confirm.html',
             form_class=CustomSetPasswordForm
         ), 
         name='password_reset_confirm'),
    path('password-reset-complete/', 
         auth_views.PasswordResetCompleteView.as_view(
             template_name='management/password_reset_complete.html'
         ), 
         name='password_reset_complete'),
]
