from django.conf import settings
from django.db import models
from django.utils import timezone


class Visitor(models.Model):
    STATUSES = [('EXPECTED', 'Expected'), ('CHECKED_IN', 'Inside'), ('CHECKED_OUT', 'Checked Out'), ('CANCELLED', 'Cancelled')]

    full_name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    company = models.CharField(max_length=120, blank=True)
    purpose = models.CharField(max_length=180)
    host = models.CharField(max_length=150, verbose_name='Person to Meet')
    status = models.CharField(max_length=20, choices=STATUSES, default='EXPECTED')
    created_at = models.DateTimeField(auto_now_add=True)
    check_in_at = models.DateTimeField(null=True, blank=True)
    check_out_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='registered_visitors')

    class Meta:
        ordering = ['-created_at']

    def set_status(self, status):
        if status not in dict(self.STATUSES):
            raise ValueError(f'Unsupported visitor status: {status}')
        if self.status == status:
            return
        if status in ('EXPECTED', 'CANCELLED'):
            self.check_in_at = None
            self.check_out_at = None
        elif status == 'CHECKED_IN':
            self.check_in_at = timezone.now()
            self.check_out_at = None
        else:
            self.check_out_at = timezone.now()
        self.status = status
        self.save(update_fields=['status', 'check_in_at', 'check_out_at'])

    def check_in(self):
        self.set_status('CHECKED_IN')

    def check_out(self):
        self.set_status('CHECKED_OUT')

    def __str__(self):
        return f'{self.full_name} — {self.get_status_display()}'


class VisitorActivity(models.Model):
    ACTIONS = [
        ('REGISTERED', 'Registered'),
        ('UPDATED', 'Updated'),
        ('CHECKED_IN', 'Checked in'),
        ('CHECKED_OUT', 'Checked out'),
    ]

    visitor = models.ForeignKey(Visitor, on_delete=models.SET_NULL, null=True, blank=True, related_name='activities')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='visitor_activities')
    action = models.CharField(max_length=20, choices=ACTIONS)
    details = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        visitor_name = self.visitor.full_name if self.visitor else 'Deleted visitor'
        return f'{self.get_action_display()} — {visitor_name}'
