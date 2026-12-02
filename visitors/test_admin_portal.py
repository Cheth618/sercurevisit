from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import UserProfile
from visitors.models import Visitor, VisitorActivity


User = get_user_model()


class AdminPortalTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username='admin', email='admin@example.test', password='StrongPass123!')
        self.admin.profile.role = UserProfile.ADMIN
        self.admin.profile.save(update_fields=['role'])
        self.receptionist = User.objects.create_user(username='frontdesk', password='StrongPass123!')
        self.receptionist.profile.role = UserProfile.RECEPTIONIST
        self.receptionist.profile.save(update_fields=['role'])

    def test_admin_endpoints_require_admin_role(self):
        for name in ('visitor_analytics', 'activity_logs', 'receptionist_list', 'admin_profile'):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302, name)
            self.assertIn('/accounts/login/', response.url)
        self.client.force_login(self.receptionist)
        for name in ('visitor_analytics', 'activity_logs', 'receptionist_list', 'admin_profile'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)

    def test_admin_email_login_and_logout(self):
        response = self.client.post(reverse('admin_login'), {'username': 'ADMIN@example.test', 'password': 'StrongPass123!'})
        self.assertRedirects(response, reverse('visitor_analytics'))
        self.assertEqual(int(self.client.session['_auth_user_id']), self.admin.pk)
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('login'))

    def test_admin_login_refuses_receptionist_even_with_correct_password(self):
        response = self.client.post(reverse('admin_login'), {'username': 'frontdesk', 'password': 'StrongPass123!'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_profile_only_shows_signed_in_account(self):
        other = User.objects.create_user(username='otheradmin', email='other@example.test')
        other.profile.role = UserProfile.ADMIN
        other.profile.save(update_fields=['role'])
        self.client.force_login(self.admin)
        response = self.client.get(reverse('admin_profile'))
        self.assertContains(response, 'admin@example.test')
        self.assertNotContains(response, 'other@example.test')
        self.assertContains(response, 'Save profile')
        response = self.client.post(reverse('admin_profile'), {
            'first_name': 'Admin', 'last_name': 'Updated', 'email': 'updated-admin@example.test',
        })
        self.assertRedirects(response, reverse('admin_profile'))
        self.admin.refresh_from_db()
        other.refresh_from_db()
        self.assertEqual(self.admin.email, 'updated-admin@example.test')
        self.assertEqual(other.email, 'other@example.test')

    def test_analytics_uses_saved_database_records(self):
        visitor = Visitor.objects.create(full_name='A. Visitor', email='visitor@example.test', phone='123', company='Acme', purpose='Meeting', host='Office', status='CHECKED_IN', check_in_at=timezone.now(), created_by=self.receptionist)
        VisitorActivity.objects.create(visitor=visitor, actor=self.receptionist, action='CHECKED_IN')
        self.client.force_login(self.admin)
        response = self.client.get(reverse('visitor_analytics'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['checkin_count'], 1)
        self.assertEqual(response.context['checkout_count'], 0)
        self.assertEqual(response.context['companies'][0]['company'], 'Acme')
        self.assertRedirects(self.client.get(reverse('admin_dashboard')), reverse('visitor_analytics'))
