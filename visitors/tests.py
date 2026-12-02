import csv
import json

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import UserProfile
from .models import Visitor, VisitorActivity


User = get_user_model()


class VisitorRoleOperationsTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username='admin', password='Strong-test-pass-123!')
        self.admin.profile.role = UserProfile.ADMIN
        self.admin.profile.save(update_fields=['role'])
        self.receptionist = User.objects.create_user(username='desk', password='Strong-test-pass-123!')
        self.visitor = Visitor.objects.create(
            full_name='Test Visitor', email='visitor@example.com', phone='1234567890',
            purpose='Meeting', host='Dr. Host',
        )

    def test_receptionist_sees_shared_visitor_directory_and_can_edit(self):
        other = User.objects.create_user(username='colleague', password='Strong-test-pass-123!')
        Visitor.objects.create(full_name='Colleague Visitor', email='colleague@example.com', phone='1234567890', purpose='Interview', host='A Person', created_by=other)
        self.client.force_login(self.receptionist)
        response = self.client.get(reverse('visitor_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Colleague Visitor')
        self.assertEqual(self.client.get(reverse('visitor_update', args=[self.visitor.pk])).status_code, 200)

    def test_receptionist_can_register_manual_person_to_meet_and_creator_is_recorded(self):
        self.client.force_login(self.receptionist)
        response = self.client.get(reverse('visitor_create'))
        self.assertContains(response, 'name="host"')
        response = self.client.post(reverse('visitor_create'), {
            'full_name': 'New Visitor', 'email': 'new@example.com', 'phone': '1234567890',
            'company': '', 'purpose': 'Meeting', 'host': 'Dr. Manual Entry', 'status': 'EXPECTED',
        })
        self.assertRedirects(response, reverse('visitor_list'))
        visitor = Visitor.objects.get(email='new@example.com')
        self.assertEqual(visitor.host, 'Dr. Manual Entry')
        self.assertEqual(visitor.created_by, self.receptionist)
        self.assertTrue(VisitorActivity.objects.filter(visitor=visitor, actor=self.receptionist, action='REGISTERED').exists())

    def test_receptionist_can_check_in_and_out_with_actor_audit(self):
        self.client.force_login(self.receptionist)
        self.assertRedirects(self.client.post(reverse('check_in', args=[self.visitor.pk])), reverse('visitor_list'))
        self.visitor.refresh_from_db()
        self.assertEqual(self.visitor.status, 'CHECKED_IN')
        self.assertIsNotNone(self.visitor.check_in_at)
        self.assertTrue(VisitorActivity.objects.filter(visitor=self.visitor, actor=self.receptionist, action='CHECKED_IN').exists())
        self.client.post(reverse('check_out', args=[self.visitor.pk]))
        self.visitor.refresh_from_db()
        self.assertEqual(self.visitor.status, 'CHECKED_OUT')
        self.assertIsNotNone(self.visitor.check_out_at)
        self.assertTrue(VisitorActivity.objects.filter(visitor=self.visitor, actor=self.receptionist, action='CHECKED_OUT').exists())

    def test_receptionist_cannot_delete_or_download_reports(self):
        self.client.force_login(self.receptionist)
        self.assertEqual(self.client.get(reverse('visitor_delete', args=[self.visitor.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse('visitor_delete', args=[self.visitor.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse('visitor_export', args=['csv'])).status_code, 403)
        self.assertTrue(Visitor.objects.filter(pk=self.visitor.pk).exists())

    def test_admin_can_delete_and_log_the_deleted_visitors_name(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse('visitor_delete', args=[self.visitor.pk]))
        self.assertRedirects(response, reverse('visitor_list'))
        self.assertFalse(Visitor.objects.filter(pk=self.visitor.pk).exists())
        activity = VisitorActivity.objects.get(visitor=None, details__contains='Test Visitor')
        self.assertEqual(activity.actor, self.admin)

    def test_status_endpoint_rejects_invalid_status(self):
        self.client.force_login(self.receptionist)
        response = self.client.post(reverse('visitor_change_status', args=[self.visitor.pk]), {'status': 'INVALID'})
        self.assertEqual(response.status_code, 400)
        self.visitor.refresh_from_db()
        self.assertEqual(self.visitor.status, 'EXPECTED')

    def test_check_in_and_out_endpoints_require_post(self):
        self.client.force_login(self.receptionist)
        self.assertEqual(self.client.get(reverse('check_in', args=[self.visitor.pk])).status_code, 405)
        self.assertEqual(self.client.get(reverse('check_out', args=[self.visitor.pk])).status_code, 405)


class VisitorReportsAndActivityTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username='admin', password='Strong-test-pass-123!')
        self.admin.profile.role = UserProfile.ADMIN
        self.admin.profile.save(update_fields=['role'])
        self.receptionist = User.objects.create_user(username='desk', password='Strong-test-pass-123!')
        self.visitor = Visitor.objects.create(
            full_name='=Formula Visitor', email='visitor@example.com', phone='1234567890',
            purpose='Meeting', host='Dr. Host', created_by=self.receptionist,
        )
        VisitorActivity.objects.create(visitor=self.visitor, actor=self.receptionist, action='REGISTERED')

    def test_admin_csv_and_json_reports_are_filtered_and_csv_safe(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('visitor_export', args=['csv']), {'q': 'Formula', 'status': 'EXPECTED'})
        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        rows = list(csv.reader(response.content.decode('utf-8-sig').splitlines()))
        self.assertEqual(rows[1][0], "'=Formula Visitor")
        response = self.client.get(reverse('visitor_export', args=['json']))
        self.assertEqual(json.loads(response.content)[0]['host'], 'Dr. Host')

    def test_activity_pages_are_scoped_by_role(self):
        self.client.force_login(self.receptionist)
        self.assertEqual(self.client.get(reverse('my_activity')).status_code, 403)
        self.assertEqual(self.client.get(reverse('activity_logs')).status_code, 403)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('activity_logs')), 'desk')
        self.assertRedirects(self.client.get(reverse('my_activity')), reverse('activity_logs'))

    def test_dashboard_counts_are_dynamic(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('visitor_analytics'))
        self.assertEqual(response.context['checkin_count'], 0)
        self.assertEqual(response.context['receptionist_totals'][0].total, 1)
        self.client.force_login(self.receptionist)
        response = self.client.get(reverse('receptionist_dashboard'))
        self.assertEqual(response.context['today_count'], 1)
        self.assertContains(response, 'Register visitor')
