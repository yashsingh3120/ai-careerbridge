from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from accounts.models import RecruiterProfile, Skill, StudentProfile, StudentSkill, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "role", "is_active", "is_verified")
    list_filter = ("role", "is_active", "is_verified")
    fieldsets = BaseUserAdmin.fieldsets + (
        ("CareerBridge Role", {"fields": ("role", "phone", "avatar_url", "google_sub", "is_verified")}),
    )


admin.site.register(Skill)
admin.site.register(StudentProfile)
admin.site.register(StudentSkill)
admin.site.register(RecruiterProfile)
