from django.test import TestCase

from django.urls import reverse

from apps.home.models import Building, RepairRequest, Room, User


class UserManagerTests(TestCase):
    def test_create_superuser_defaults_to_admin_role(self):
        user = User.objects.create_superuser(
            school_id="admin-1",
            email="admin@example.edu",
            full_name="CampusFix Admin",
            password="test-password",
        )

        self.assertEqual(user.role, "admin")
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)


class MaintenanceDashboardTests(TestCase):
    def test_staff_dashboard_lists_only_unclaimed_pending_requests(self):
        staff = User.objects.create_user(
            school_id="staff-queue",
            email="staff-queue@example.edu",
            full_name="Queue Staff",
            password="test-password",
            role="maintenance_staff",
            is_staff=True,
        )
        reporter = User.objects.create_user(
            school_id="student-queue",
            email="student-queue@example.edu",
            full_name="Queue Reporter",
            password="test-password",
            role="student",
        )
        building = Building.objects.create(
            building_code="SCI",
            building_name="Science",
            total_floors=3,
        )
        room = Room.objects.create(
            building=building,
            room_name="201",
            floor_number=2,
        )
        available_ticket = RepairRequest.objects.create(
            reporter=reporter,
            room=room,
            title="Available light repair",
            description="A light is out.",
            priority="high",
            status="pending",
        )
        RepairRequest.objects.create(
            reporter=reporter,
            assigned_staff=staff,
            room=room,
            title="Claimed repair",
            description="Already assigned.",
            priority="medium",
            status="in_progress",
        )
        RepairRequest.objects.create(
            reporter=reporter,
            room=room,
            title="Unclaimed in-progress repair",
            description="Active but not yet assigned.",
            priority="medium",
            status="in_progress",
        )
        RepairRequest.objects.create(
            reporter=reporter,
            room=room,
            title="Finished repair",
            description="Already finished.",
            priority="low",
            status="finished",
        )
        self.client.force_login(staff)

        response = self.client.get(reverse("home:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Available light repair")
        self.assertContains(response, "Unclaimed in-progress repair")
        self.assertContains(response, "View")
        self.assertContains(response, f'href="{reverse("tickets:ticket_detail", kwargs={"pk": available_ticket.request_id})}" class="btn btn-primary btn-sm">View</a>')
        self.assertNotContains(response, "Take Request")
        self.assertNotContains(response, "Claimed repair")
        self.assertNotContains(response, "Finished repair")


class AdminDashboardAccessTests(TestCase):
    def test_superuser_sees_admin_dashboard_link_and_shared_theme_toggle(self):
        admin_user = User.objects.create_superuser(
            school_id="admin-dashboard",
            email="admin-dashboard@example.edu",
            full_name="CampusFix Admin",
            password="test-password",
        )
        self.client.force_login(admin_user)

        dashboard_response = self.client.get(reverse("home:home"))
        admin_response = self.client.get(reverse("admin:index"))

        self.assertContains(
            dashboard_response,
            f'href="{reverse("admin:index")}" class="citu-primary-nav-link citu-primary-nav-cta" id="btnAdminDashboard"',
        )
        self.assertLess(
            dashboard_response.content.index(b'id="btnAdminDashboard"'),
            dashboard_response.content.index(b'id="themeToggle"'),
        )
        for page_url in (
            reverse("tickets:ticket_list"),
            reverse("profile:profile"),
            reverse("user_settings:settings"),
        ):
            with self.subTest(page_url=page_url):
                self.assertContains(
                    self.client.get(page_url),
                    'id="btnAdminDashboard"',
                )
        self.assertContains(admin_response, 'id="adminThemeToggle"')
        self.assertContains(admin_response, "js/admin/admin-theme.js")

    def test_regular_user_does_not_see_admin_dashboard_link(self):
        reporter = User.objects.create_user(
            school_id="reporter-dashboard",
            email="reporter-dashboard@example.edu",
            full_name="CampusFix Reporter",
            password="test-password",
            role="student",
        )
        self.client.force_login(reporter)

        response = self.client.get(reverse("home:home"))

        self.assertNotContains(response, 'id="btnAdminDashboard"')
