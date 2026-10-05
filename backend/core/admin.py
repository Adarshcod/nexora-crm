from django.contrib import admin

from .models import (
    AccountDeletionRequest,
    AuditLog,
    BackupRecord,
    DataExport,
    IntegrationConnection,
    LegalAcceptance,
    Organization,
    Plan,
    Subscription,
)

admin.site.register(Plan)
admin.site.register(Organization)
admin.site.register(Subscription)
admin.site.register(LegalAcceptance)
admin.site.register(AuditLog)
admin.site.register(DataExport)
admin.site.register(BackupRecord)
admin.site.register(AccountDeletionRequest)
admin.site.register(IntegrationConnection)
