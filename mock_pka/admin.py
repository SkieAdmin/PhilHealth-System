"""
Admin configuration for PhilHealth Mock PKA System.
Enhanced with better search, filters, and actions.
"""
from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html
from .models import (
    MockHealthcareInstitution,
    MockMember,
    MockATC,
    MockAccessToken,
    MockSubmission,
    MockEnlistment,
    APILog,
)


# Custom admin site configuration
admin.site.site_header = "PhilHealth Mock PKA Admin"
admin.site.site_title = "Mock PKA"
admin.site.index_title = "Mock API Management"


@admin.register(MockHealthcareInstitution)
class MockHealthcareInstitutionAdmin(admin.ModelAdmin):
    list_display = ['accreditation_no', 'facility_name', 'pka_username', 'is_active_display', 'created_at']
    list_filter = ['is_active']
    search_fields = ['accreditation_no', 'facility_name', 'pka_username', 'pmcc_no']
    readonly_fields = ['created_at']
    fieldsets = (
        ('Facility Info', {
            'fields': ('accreditation_no', 'pmcc_no', 'facility_name', 'address')
        }),
        ('PKA Credentials', {
            'fields': ('pka_username', 'pka_password', 'cipher_key', 'software_cert_id'),
            'classes': ('collapse',),
        }),
        ('Status', {
            'fields': ('is_active', 'created_at')
        }),
    )

    def is_active_display(self, obj):
        if obj.is_active:
            return format_html('<span style="color: green;">● Active</span>')
        return format_html('<span style="color: red;">● Inactive</span>')
    is_active_display.short_description = 'Status'


@admin.register(MockMember)
class MockMemberAdmin(admin.ModelAdmin):
    list_display = ['pin', 'full_name_display', 'member_type_display', 'status_display', 'birth_date', 'gender']
    list_filter = ['member_type', 'membership_status', 'gender']
    search_fields = ['pin', 'last_name', 'first_name', 'middle_name', 'principal_pin']
    readonly_fields = ['created_at', 'updated_at']
    list_per_page = 25
    ordering = ['last_name', 'first_name']

    fieldsets = (
        ('PhilHealth Info', {
            'fields': ('pin', 'member_type', 'membership_status')
        }),
        ('Personal Info', {
            'fields': ('last_name', 'first_name', 'middle_name', 'suffix', 'birth_date', 'gender')
        }),
        ('Dependent Info', {
            'fields': ('principal_pin', 'relationship'),
            'classes': ('collapse',),
        }),
        ('Contact', {
            'fields': ('address',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    actions = ['make_active', 'make_inactive', 'make_suspended']

    def full_name_display(self, obj):
        return obj.full_name
    full_name_display.short_description = 'Full Name'

    def member_type_display(self, obj):
        if obj.member_type == 'MM':
            return format_html('<span style="background: #007bff; color: white; padding: 2px 8px; border-radius: 3px;">Member</span>')
        return format_html('<span style="background: #6c757d; color: white; padding: 2px 8px; border-radius: 3px;">Dependent</span>')
    member_type_display.short_description = 'Type'

    def status_display(self, obj):
        colors = {'A': 'green', 'I': 'orange', 'S': 'red'}
        labels = {'A': 'Active', 'I': 'Inactive', 'S': 'Suspended'}
        color = colors.get(obj.membership_status, 'gray')
        label = labels.get(obj.membership_status, 'Unknown')
        return format_html(f'<span style="color: {color};">● {label}</span>')
    status_display.short_description = 'Status'

    @admin.action(description='Mark selected members as Active')
    def make_active(self, request, queryset):
        queryset.update(membership_status='A')

    @admin.action(description='Mark selected members as Inactive')
    def make_inactive(self, request, queryset):
        queryset.update(membership_status='I')

    @admin.action(description='Mark selected members as Suspended')
    def make_suspended(self, request, queryset):
        queryset.update(membership_status='S')


@admin.register(MockATC)
class MockATCAdmin(admin.ModelAdmin):
    list_display = ['atc_code', 'member_display', 'status_display', 'issue_date', 'expiry_date', 'is_valid_display']
    list_filter = ['status', 'facility']
    search_fields = ['atc_code', 'member__pin', 'member__last_name', 'member__first_name']
    readonly_fields = ['created_at', 'issue_date']
    date_hierarchy = 'expiry_date'
    list_per_page = 25

    actions = ['mark_as_valid', 'mark_as_used', 'mark_as_expired', 'mark_as_cancelled']

    def member_display(self, obj):
        return f"{obj.member.pin} - {obj.member.last_name}"
    member_display.short_description = 'Member'

    def status_display(self, obj):
        colors = {
            'VALID': 'green',
            'USED': 'blue',
            'EXPIRED': 'orange',
            'CANCELLED': 'red'
        }
        color = colors.get(obj.status, 'gray')
        return format_html(f'<span style="color: {color}; font-weight: bold;">{obj.status}</span>')
    status_display.short_description = 'Status'

    def is_valid_display(self, obj):
        if obj.is_valid:
            return format_html('<span style="color: green;">✓</span>')
        return format_html('<span style="color: red;">✗</span>')
    is_valid_display.short_description = 'Valid?'

    @admin.action(description='Mark as VALID')
    def mark_as_valid(self, request, queryset):
        queryset.update(status='VALID')

    @admin.action(description='Mark as USED')
    def mark_as_used(self, request, queryset):
        queryset.update(status='USED', used_date=timezone.now().date())

    @admin.action(description='Mark as EXPIRED')
    def mark_as_expired(self, request, queryset):
        queryset.update(status='EXPIRED')

    @admin.action(description='Mark as CANCELLED')
    def mark_as_cancelled(self, request, queryset):
        queryset.update(status='CANCELLED')


@admin.register(MockAccessToken)
class MockAccessTokenAdmin(admin.ModelAdmin):
    list_display = ['facility', 'token_short', 'created_at', 'expires_at', 'is_valid_display', 'is_revoked']
    list_filter = ['is_revoked', 'facility']
    search_fields = ['facility__facility_name', 'token']
    readonly_fields = ['created_at', 'token']
    date_hierarchy = 'created_at'

    actions = ['revoke_tokens']

    def token_short(self, obj):
        return f"{obj.token[:20]}..."
    token_short.short_description = 'Token'

    def is_valid_display(self, obj):
        if obj.is_valid:
            return format_html('<span style="color: green;">✓ Valid</span>')
        return format_html('<span style="color: red;">✗ Invalid</span>')
    is_valid_display.short_description = 'Valid?'

    @admin.action(description='Revoke selected tokens')
    def revoke_tokens(self, request, queryset):
        queryset.update(is_revoked=True)


@admin.register(MockSubmission)
class MockSubmissionAdmin(admin.ModelAdmin):
    list_display = ['transaction_no', 'facility', 'report_type', 'status_display', 'record_counts', 'submitted_at']
    list_filter = ['status', 'report_type', 'facility']
    search_fields = ['transaction_no', 'transmittal_id', 'facility__facility_name']
    readonly_fields = ['submitted_at', 'validated_at', 'processed_at', 'transaction_no']
    date_hierarchy = 'submitted_at'

    fieldsets = (
        ('Submission Info', {
            'fields': ('transaction_no', 'transmittal_id', 'facility', 'report_type')
        }),
        ('Record Counts', {
            'fields': ('enlistment_count', 'profile_count', 'consultation_count')
        }),
        ('Status', {
            'fields': ('status', 'validation_remarks', 'error_details')
        }),
        ('Timestamps', {
            'fields': ('submitted_at', 'validated_at', 'processed_at'),
            'classes': ('collapse',),
        }),
        ('Raw Data', {
            'fields': ('raw_xml',),
            'classes': ('collapse',),
        }),
    )

    actions = ['mark_validated', 'mark_rejected', 'mark_processed']

    def status_display(self, obj):
        colors = {
            'RECEIVED': 'blue',
            'VALIDATING': 'orange',
            'VALIDATED': 'green',
            'REJECTED': 'red',
            'PROCESSED': 'purple'
        }
        color = colors.get(obj.status, 'gray')
        return format_html(f'<span style="color: {color}; font-weight: bold;">{obj.status}</span>')
    status_display.short_description = 'Status'

    def record_counts(self, obj):
        return f"E:{obj.enlistment_count} P:{obj.profile_count} C:{obj.consultation_count}"
    record_counts.short_description = 'Records (E/P/C)'

    @admin.action(description='Mark as VALIDATED')
    def mark_validated(self, request, queryset):
        queryset.update(status='VALIDATED', validated_at=timezone.now())

    @admin.action(description='Mark as REJECTED')
    def mark_rejected(self, request, queryset):
        queryset.update(status='REJECTED', validated_at=timezone.now())

    @admin.action(description='Mark as PROCESSED')
    def mark_processed(self, request, queryset):
        queryset.update(status='PROCESSED', processed_at=timezone.now())


@admin.register(MockEnlistment)
class MockEnlistmentAdmin(admin.ModelAdmin):
    list_display = ['hci_case_no', 'member_display', 'facility', 'effectivity_year', 'package_display', 'status_display']
    list_filter = ['status', 'package_type', 'effectivity_year', 'facility']
    search_fields = ['hci_case_no', 'member__pin', 'member__last_name', 'member__first_name']
    readonly_fields = ['created_at']
    date_hierarchy = 'enlistment_date'

    def member_display(self, obj):
        return f"{obj.member.pin} - {obj.member.last_name}"
    member_display.short_description = 'Member'

    def package_display(self, obj):
        labels = {'K': 'Konsulta', 'P': 'PCB1', 'E': 'Expanded'}
        return labels.get(obj.package_type, obj.package_type)
    package_display.short_description = 'Package'

    def status_display(self, obj):
        colors = {'1': 'green', '2': 'red', '3': 'orange'}
        labels = {'1': 'Active', '2': 'Cancelled', '3': 'Transferred'}
        color = colors.get(obj.status, 'gray')
        label = labels.get(obj.status, 'Unknown')
        return format_html(f'<span style="color: {color};">● {label}</span>')
    status_display.short_description = 'Status'


@admin.register(APILog)
class APILogAdmin(admin.ModelAdmin):
    list_display = ['created_at', 'method_display', 'endpoint', 'facility', 'status_code_display', 'duration_display', 'success_display']
    list_filter = ['method', 'success', 'status_code', 'facility']
    search_fields = ['endpoint', 'request_body', 'response_body', 'error_message']
    readonly_fields = ['created_at', 'endpoint', 'method', 'facility', 'request_body', 'response_body',
                       'status_code', 'ip_address', 'user_agent', 'duration_ms', 'success', 'error_message']
    date_hierarchy = 'created_at'
    list_per_page = 50
    ordering = ['-created_at']

    fieldsets = (
        ('Request Info', {
            'fields': ('endpoint', 'method', 'facility', 'ip_address', 'user_agent')
        }),
        ('Request/Response', {
            'fields': ('request_body', 'response_body'),
            'classes': ('collapse',),
        }),
        ('Result', {
            'fields': ('status_code', 'success', 'error_message', 'duration_ms')
        }),
        ('Timestamp', {
            'fields': ('created_at',)
        }),
    )

    actions = ['clear_logs']

    def method_display(self, obj):
        colors = {'GET': 'blue', 'POST': 'green', 'PUT': 'orange', 'DELETE': 'red'}
        color = colors.get(obj.method, 'gray')
        return format_html(f'<span style="color: {color}; font-weight: bold;">{obj.method}</span>')
    method_display.short_description = 'Method'

    def status_code_display(self, obj):
        if 200 <= obj.status_code < 300:
            color = 'green'
        elif 400 <= obj.status_code < 500:
            color = 'orange'
        elif obj.status_code >= 500:
            color = 'red'
        else:
            color = 'gray'
        return format_html(f'<span style="color: {color}; font-weight: bold;">{obj.status_code}</span>')
    status_code_display.short_description = 'Status'

    def duration_display(self, obj):
        if obj.duration_ms > 1000:
            return format_html(f'<span style="color: red;">{obj.duration_ms}ms</span>')
        elif obj.duration_ms > 500:
            return format_html(f'<span style="color: orange;">{obj.duration_ms}ms</span>')
        return f'{obj.duration_ms}ms'
    duration_display.short_description = 'Duration'

    def success_display(self, obj):
        if obj.success:
            return format_html('<span style="color: green;">✓</span>')
        return format_html('<span style="color: red;">✗</span>')
    success_display.short_description = 'OK?'

    @admin.action(description='Clear all API logs')
    def clear_logs(self, request, queryset):
        APILog.objects.all().delete()

    def has_add_permission(self, request):
        return False  # Logs are created automatically

    def has_change_permission(self, request, obj=None):
        return False  # Logs should not be edited
