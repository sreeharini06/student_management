from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import (
    UserProfile, Class, Subject, Student,
    Attendance, Marks, ActivityLog
)


# UserProfile Inline for User Admin
class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'
    fk_name = 'user'


# Extended User Admin
class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'get_role', 'is_staff')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'profile__role')
    
    def get_role(self, obj):
        return obj.profile.get_role_display() if hasattr(obj, 'profile') else 'N/A'
    get_role.short_description = 'Role'


# Re-register UserAdmin
admin.site.unregister(User)
admin.site.register(User, UserAdmin)


# Class Admin
@admin.register(Class)
class ClassAdmin(admin.ModelAdmin):
    list_display = ('name', 'section', 'class_teacher', 'academic_year', 'get_student_count', 'created_at')
    list_filter = ('academic_year', 'section')
    search_fields = ('name', 'section', 'academic_year')
    readonly_fields = ('created_at', 'updated_at')
    
    def get_student_count(self, obj):
        return obj.students.filter(is_active=True).count()
    get_student_count.short_description = 'Students'


# Subject Admin
@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'teacher', 'max_marks', 'pass_marks', 'created_at')
    list_filter = ('teacher', 'classes')
    search_fields = ('name', 'code')
    filter_horizontal = ('classes',)
    readonly_fields = ('created_at', 'updated_at')


# Student Admin
@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = (
        'roll_number', 'first_name', 'last_name', 'class_assigned',
        'gender', 'is_active', 'admission_date'
    )
    list_filter = ('is_active', 'gender', 'class_assigned', 'admission_date')
    search_fields = ('roll_number', 'first_name', 'last_name', 'email', 'phone')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Basic Information', {
            'fields': ('roll_number', 'first_name', 'last_name', 'date_of_birth', 'gender', 'photo')
        }),
        ('Contact Information', {
            'fields': ('email', 'phone', 'parent_phone', 'address')
        }),
        ('Academic Information', {
            'fields': ('class_assigned', 'admission_date', 'is_active')
        }),
        ('Account Link', {
            'fields': ('user',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


# Attendance Admin
@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'date', 'status', 'marked_by', 'created_at')
    list_filter = ('status', 'date', 'student__class_assigned')
    search_fields = ('student__roll_number', 'student__first_name', 'student__last_name')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'date'


# Marks Admin
@admin.register(Marks)
class MarksAdmin(admin.ModelAdmin):
    list_display = (
        'student', 'subject', 'exam_type', 'marks_obtained',
        'max_marks', 'get_percentage', 'exam_date', 'entered_by'
    )
    list_filter = ('exam_type', 'subject', 'student__class_assigned', 'exam_date')
    search_fields = ('student__roll_number', 'student__first_name', 'student__last_name')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'exam_date'
    
    def get_percentage(self, obj):
        return f"{obj.get_percentage()}%"
    get_percentage.short_description = 'Percentage'


# Activity Log Admin
@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'model_name', 'description', 'timestamp', 'ip_address')
    list_filter = ('action', 'model_name', 'timestamp')
    search_fields = ('user__username', 'description', 'object_id')
    readonly_fields = ('user', 'action', 'model_name', 'object_id', 'description', 'timestamp', 'ip_address')
    date_hierarchy = 'timestamp'
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False


# Customize Admin Site
admin.site.site_header = "Student Management System Administration"
admin.site.site_title = "SMS Admin"
admin.site.index_title = "Welcome to Student Management System Admin Panel"
