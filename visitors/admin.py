from django.contrib import admin

from .models import Visitor, VisitorActivity


@admin.register(Visitor)
class VisitorAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'company', 'host', 'status', 'created_by', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('full_name', 'email', 'company', 'purpose', 'host')
    readonly_fields = ('created_at', 'check_in_at', 'check_out_at')


@admin.register(VisitorActivity)
class VisitorActivityAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'actor', 'action', 'visitor')
    list_filter = ('action', 'created_at')
    search_fields = ('actor__username', 'visitor__full_name', 'details')
    readonly_fields = ('visitor', 'actor', 'action', 'details', 'created_at')
