from django.test import TestCase
from django.urls import reverse

from apps.home.models import User
from apps.user_settings.models import UserSettings


class UserSettingsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            school_id="settings-user",
            email="settings@example.edu",
            full_name="Settings User",
            password="test-password",
            role="student",
        )

    def test_settings_page_has_no_dark_mode_toggle(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("user_settings:settings"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'name="dark_mode"')

    def test_theme_toggle_is_in_shared_header_on_login_page(self):
        response = self.client.get(reverse("login:login"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="themeToggle"')

    def test_password_change_form_requires_current_and_matching_new_passwords(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("user_settings:settings"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="old_password"')
        self.assertContains(response, 'name="new_password1"')
        self.assertContains(response, 'name="new_password2"')

    def test_email_notification_preferences_still_save(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("user_settings:settings"),
            {"email_notifications": "on"},
        )

        self.assertRedirects(response, reverse("user_settings:settings"))
        self.assertTrue(UserSettings.objects.get(user=self.user).email_notifications)

    def test_user_can_change_password_and_remains_signed_in(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("user_settings:settings"),
            {
                "change_password": "1",
                "old_password": "test-password",
                "new_password1": "Secure-New-Passphrase-2032!",
                "new_password2": "Secure-New-Passphrase-2032!",
            },
        )

        self.assertRedirects(response, reverse("user_settings:settings"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Secure-New-Passphrase-2032!"))
        self.assertEqual(
            self.client.get(reverse("user_settings:settings")).status_code,
            200,
        )

    def test_password_change_rejects_an_incorrect_current_password(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("user_settings:settings"),
            {
                "change_password": "1",
                "old_password": "wrong-password",
                "new_password1": "Secure-New-Passphrase-2032!",
                "new_password2": "Secure-New-Passphrase-2032!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Your old password was entered incorrectly.")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("test-password"))

    def test_password_change_rejects_mismatched_new_passwords(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("user_settings:settings"),
            {
                "change_password": "1",
                "old_password": "test-password",
                "new_password1": "Secure-New-Passphrase-2032!",
                "new_password2": "Different-New-Passphrase-2032!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The two password fields didn’t match.")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("test-password"))
