from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import UserProfile


User = get_user_model()


class RoleAccessTests(TestCase):
    def setUp(self):
        self.receptionist = User.objects.create_user(username='frontdesk', password='Strong-test-pass-123!')
        self.admin = User.objects.create_user(username='manager', password='Strong-test-pass-123!')
        self.admin.profile.role = UserProfile.ADMIN
        self.admin.profile.save(update_fields=['role'])

    def test_login_redirects_receptionist_to_receptionist_dashboard(self):
        response = self.client.post(reverse('login'), {'username': 'frontdesk', 'password': 'Strong-test-pass-123!'})
        self.assertRedirects(response, reverse('receptionist_dashboard'), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse('receptionist_dashboard')).status_code, 200)

    def test_receptionist_login_rejects_admin_role(self):
        response = self.client.post(reverse('login'), {'username': 'manager', 'password': 'Strong-test-pass-123!'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertContains(response, 'Receptionist access')
        response = self.client.post(reverse('admin_login'), {'username': 'manager', 'password': 'Strong-test-pass-123!'})
        self.assertRedirects(response, reverse('visitor_analytics'))

    def test_superuser_keeps_admin_access(self):
        superuser = User.objects.create_superuser(username='root', email='root@example.com', password='Strong-test-pass-123!')
        superuser.profile.role = UserProfile.RECEPTIONIST
        superuser.profile.save(update_fields=['role'])
        self.client.force_login(superuser)
        self.assertEqual(self.client.get(reverse('admin_dashboard')).status_code, 302)
        self.assertEqual(self.client.get('/admin/').status_code, 200)

    def test_receptionist_is_forbidden_from_admin_urls_and_reports(self):
        self.client.force_login(self.receptionist)
        for url in (
            reverse('admin_dashboard'), reverse('reports'), reverse('activity_logs'),
            reverse('receptionist_list'), reverse('visitor_export', args=['csv']), '/admin/',
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_admin_role_can_access_user_management(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('receptionist_list')).status_code, 200)


class ReceptionistManagementTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username='admin', password='Strong-test-pass-123!')
        self.admin.profile.role = UserProfile.ADMIN
        self.admin.profile.save(update_fields=['role'])
        self.receptionist = User.objects.create_user(username='staff', password='Strong-test-pass-123!')

    def test_admin_can_create_receptionist_account(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse('receptionist_create'), {
            'username': 'newdesk', 'first_name': 'New', 'last_name': 'Desk',
            'email': 'newdesk@example.com', 'password1': 'Strong-test-pass-456!',
            'password2': 'Strong-test-pass-456!',
        })
        self.assertRedirects(response, reverse('receptionist_list'))
        user = User.objects.get(username='newdesk')
        self.assertEqual(user.profile.role, UserProfile.RECEPTIONIST)
        self.assertTrue(user.is_active)

    def test_admin_can_edit_and_deactivate_receptionist(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse('receptionist_update', args=[self.receptionist.pk]), {
            'first_name': 'Staff', 'last_name': 'Member', 'email': '',
        })
        self.assertRedirects(response, reverse('receptionist_list'))
        self.receptionist.refresh_from_db()
        self.assertFalse(self.receptionist.is_active)

    def test_receptionist_cannot_access_account_management(self):
        self.client.force_login(self.receptionist)
        self.assertEqual(self.client.get(reverse('receptionist_list')).status_code, 403)


class ProfileAndSignupTests(TestCase):
    def test_receptionist_cannot_edit_profile(self):
        user = User.objects.create_user(username='me', password='Strong-test-pass-123!', email='me@example.com')
        self.client.force_login(user)
        response = self.client.post(reverse('my_profile'), {'first_name': 'My', 'last_name': 'Name', 'email': 'new@example.com'})
        self.assertEqual(response.status_code, 403)
        user.refresh_from_db()
        self.assertEqual(user.email, 'me@example.com')

    def test_admin_password_change_updates_only_authenticated_users_password(self):
        user = User.objects.create_user(username='passworduser', password='Old-strong-pass-123!')
        user.profile.role = UserProfile.ADMIN
        user.profile.save(update_fields=['role'])
        self.client.force_login(user)
        response = self.client.post(reverse('password_change'), {
            'old_password': 'Old-strong-pass-123!',
            'new_password1': 'New-strong-pass-456!',
            'new_password2': 'New-strong-pass-456!',
        })
        self.assertRedirects(response, reverse('admin_profile'))
        user.refresh_from_db()
        self.assertTrue(user.check_password('New-strong-pass-456!'))

    def test_receptionist_cannot_change_password(self):
        user = User.objects.create_user(username='desk', password='Old-strong-pass-123!')
        self.client.force_login(user)
        response = self.client.get(reverse('password_change'))
        self.assertEqual(response.status_code, 403)

    def test_public_signup_creates_inactive_receptionist_request(self):
        response = self.client.post(reverse('signup'), {
            'first_name': 'New', 'last_name': 'User', 'username': 'newuser',
            'email': 'newuser@example.com', 'password1': 'Strong-test-pass-456!',
            'password2': 'Strong-test-pass-456!',
        })
        self.assertRedirects(response, reverse('login'))
        user = User.objects.get(username='newuser')
        self.assertEqual(user.profile.role, UserProfile.RECEPTIONIST)
        self.assertFalse(user.is_active)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_signup_rejects_duplicate_email(self):
        User.objects.create_user(username='existing', email='existing@example.com', password='Strong-test-pass-123!')
        response = self.client.post(reverse('signup'), {
            'first_name': 'New', 'username': 'newuser', 'email': 'EXISTING@example.com',
            'password1': 'Strong-test-pass-456!', 'password2': 'Strong-test-pass-456!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'This email is already registered.')
        self.assertFalse(User.objects.filter(username='newuser').exists())

    def test_only_two_application_roles_are_defined(self):
        self.assertEqual({role for role, _label in UserProfile.ROLES}, {'ADMIN', 'RECEPTIONIST'})
