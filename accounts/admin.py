from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import ClinicianProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'sensor_user_id', 'is_staff')
    list_filter = ('role', 'is_staff', 'is_active')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Graphene Trace', {'fields': ('role', 'sensor_user_id')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Graphene Trace', {'fields': ('role', 'sensor_user_id')}),
    )


@admin.register(ClinicianProfile)
class ClinicianProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'department')
