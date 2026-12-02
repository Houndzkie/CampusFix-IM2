from datetime import timedelta
from django.test import TestCase
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import formats
from django.utils import timezone
from io import BytesIO
from PIL import Image

from apps.home.models import (
	Building,
	Notification,
	RepairRequest,
	RequestComment,
	RequestPhoto,
	Room,
	User,
)
from apps.tickets.views import active_reporters_queryset


class TicketWorkflowTests(TestCase):
	def issue_photo(self, name="issue.jpg"):
		stream = BytesIO()
		Image.new("RGB", (20, 20), "white").save(stream, format="JPEG")
		return SimpleUploadedFile(name, stream.getvalue(), content_type="image/jpeg")

	def setUp(self):
		self.reporter = User.objects.create_user(
			school_id="student-1",
			email="student@example.edu",
			full_name="Test Student",
			password="test-password",
			role="student",
		)
		self.other_reporter = User.objects.create_user(
			school_id="student-2",
			email="other@example.edu",
			full_name="Other Student",
			password="test-password",
			role="student",
		)
		self.staff = User.objects.create_user(
			school_id="staff-1",
			email="staff@example.edu",
			full_name="Test Staff",
			password="test-password",
			role="maintenance_staff",
			is_staff=True,
		)
		self.building = Building.objects.create(
			building_code="ENG",
			building_name="Engineering",
			total_floors=4,
		)
		self.other_building = Building.objects.create(
			building_code="LIB",
			building_name="Library",
			total_floors=3,
		)
		self.room = Room.objects.create(
			building=self.building,
			room_name="101",
			floor_number=1,
		)

	def create_priority_requests(self):
		requests = (
			("Urgent oldest", "urgent", 7),
			("Urgent newer", "urgent", 2),
			("High priority", "high", 20),
			("Medium priority", "medium", 30),
			("Low priority", "low", 365),
		)
		for title, priority, days_ago in requests:
			ticket = RepairRequest.objects.create(
				reporter=self.reporter,
				room=self.room,
				title=title,
				description="Issue details",
				priority=priority,
				status="pending",
			)
			RepairRequest.objects.filter(pk=ticket.pk).update(
				created_at=timezone.now() - timedelta(days=days_ago),
			)

	def test_primary_navigation_is_available_from_profile(self):
		self.client.force_login(self.reporter)

		response = self.client.get(reverse("profile:profile"))

		self.assertEqual(response.status_code, 200)
		for route_name in (
			"home:home",
			"tickets:ticket_list",
			"tickets:ticket_create",
			"tickets:notifications",
			"profile:profile",
			"user_settings:settings",
		):
			self.assertContains(response, f'href="{reverse(route_name)}"')
		self.assertContains(response, 'aria-current="page"')
		self.assertNotContains(response, f'href="{reverse("tickets:active_reporters")}"')

	def test_active_reporters_report_uses_subquery_and_shows_matching_users(self):
		for title, status in (
			("Pending issue", "pending"),
			("In progress issue", "in_progress"),
		):
			RepairRequest.objects.create(
				reporter=self.reporter,
				room=self.room,
				title=title,
				description="Issue details",
				priority="medium",
				status=status,
			)
		RepairRequest.objects.create(
			reporter=self.other_reporter,
			room=self.room,
			title="Closed issue",
			description="Issue details",
			priority="medium",
			status="finished",
		)

		self.assertIn("IN (SELECT", str(active_reporters_queryset().query).upper())
		self.client.force_login(self.staff)
		response = self.client.get(reverse("tickets:active_reporters"))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, f"<td>{self.reporter.school_id}</td>", html=True)
		self.assertContains(response, "<td>2</td>", html=True)
		self.assertNotContains(response, self.other_reporter.school_id)
		self.assertContains(response, "Reports")

	def test_reporter_cannot_access_active_reporters_report(self):
		self.client.force_login(self.reporter)

		response = self.client.get(reverse("tickets:active_reporters"))

		self.assertRedirects(response, reverse("tickets:ticket_list"))

	def test_create_rejects_room_from_another_building(self):
		self.client.force_login(self.reporter)

		response = self.client.post(reverse("tickets:ticket_create"), {
			"title": "Broken light",
			"description": "The room light is out.",
			"priority": "medium",
			"building_id": self.other_building.pk,
			"room_id": self.room.pk,
			"photos": [self.issue_photo()],
		})

		self.assertEqual(response.status_code, 200)
		self.assertEqual(RepairRequest.objects.count(), 0)
		self.assertContains(response, "does not belong to that building")

	def test_create_requires_building_even_when_room_is_provided(self):
		self.client.force_login(self.reporter)

		response = self.client.post(reverse("tickets:ticket_create"), {
			"title": "Broken light",
			"description": "The room light is out.",
			"priority": "medium",
			"room_id": self.room.pk,
			"photos": [self.issue_photo()],
		})

		self.assertEqual(response.status_code, 200)
		self.assertEqual(RepairRequest.objects.count(), 0)
		self.assertContains(response, "Please select a building and room.")

	def test_create_records_initial_status_history(self):
		self.client.force_login(self.reporter)

		response = self.client.post(reverse("tickets:ticket_create"), {
			"title": "Broken light",
			"description": "The room light is out.",
			"priority": "medium",
			"building_id": self.building.pk,
			"room_id": self.room.pk,
			"photos": [self.issue_photo()],
		})

		ticket = RepairRequest.objects.get()
		self.assertRedirects(
			response,
			reverse("tickets:ticket_detail", kwargs={"pk": ticket.request_id}),
		)
		self.assertEqual(ticket.status_history.count(), 1)
		self.assertEqual(ticket.status_history.get().new_status, "pending")
		self.assertTrue(ticket.photos.filter(photo_type="issue").exists())

	def test_create_rejects_more_than_five_issue_photos(self):
		self.client.force_login(self.reporter)

		response = self.client.post(reverse("tickets:ticket_create"), {
			"title": "Broken light",
			"description": "The room light is out.",
			"priority": "medium",
			"building_id": self.building.pk,
			"room_id": self.room.pk,
			"photos": [self.issue_photo(f"issue-{index}.jpg") for index in range(6)],
		})

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "You can upload up to 5 photos.")
		self.assertEqual(RepairRequest.objects.count(), 0)

	def test_ticket_list_renders_status_label(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Work in progress",
			description="Issue details",
			priority="medium",
			status="in_progress",
		)
		self.client.force_login(self.reporter)

		response = self.client.get(reverse("tickets:ticket_list"))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "In Progress")
		self.assertContains(response, f"{self.building.building_name} / {self.room.room_name}")
		self.assertContains(response, f'href="{reverse("tickets:ticket_detail", kwargs={"pk": ticket.request_id})}" class="btn btn-primary btn-sm"')
		self.assertContains(response, formats.date_format(ticket.created_at, "M d, Y, g:i A"))
		self.assertNotContains(response, 'class="ticket-title-link"')
		self.assertNotContains(response, "Category")

	def test_ticket_list_sorts_priority_then_oldest_first(self):
		self.create_priority_requests()
		self.client.force_login(self.reporter)

		response = self.client.get(reverse("tickets:ticket_list"))

		self.assertEqual(
			list(response.context["tickets"].values_list("title", flat=True)),
			[
				"Urgent oldest",
				"Urgent newer",
				"High priority",
				"Medium priority",
				"Low priority",
			],
		)

	def test_maintenance_home_queue_sorts_priority_then_oldest_first(self):
		self.create_priority_requests()
		self.client.force_login(self.staff)

		response = self.client.get(reverse("home:home"))

		self.assertEqual(
			list(response.context["available_requests"].values_list("title", flat=True)),
			[
				"Urgent oldest",
				"Urgent newer",
				"High priority",
				"Medium priority",
				"Low priority",
			],
		)

	def test_admin_ticket_list_sorts_priority_then_oldest_first(self):
		self.create_priority_requests()
		admin_user = User.objects.create_superuser(
			school_id="admin-sort",
			email="admin-sort@example.edu",
			full_name="Admin Sort",
			password="test-password",
		)
		self.client.force_login(admin_user)

		response = self.client.get(reverse("admin:home_repairrequest_changelist"))

		self.assertEqual(response.status_code, 200)
		self.assertEqual(
			[ticket.title for ticket in response.context["cl"].result_list],
			[
				"Urgent oldest",
				"Urgent newer",
				"High priority",
				"Medium priority",
				"Low priority",
			],
		)

	def test_maintenance_staff_cannot_create_requests_or_see_new_ticket_links(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Available repair",
			description="Waiting for maintenance.",
			priority="medium",
			status="pending",
		)
		self.client.force_login(self.staff)
		create_url = reverse("tickets:ticket_create")

		for url in (
			reverse("home:home"),
			reverse("tickets:ticket_list"),
			reverse("tickets:ticket_detail", kwargs={"pk": ticket.request_id}),
		):
			response = self.client.get(url)
			self.assertEqual(response.status_code, 200)
			self.assertNotContains(response, f'href="{create_url}"')

		response = self.client.post(
			create_url,
			{
				"title": "Staff-created request",
				"description": "A maintenance staff member should not submit this.",
				"priority": "medium",
				"building_id": self.building.pk,
				"room_id": self.room.pk,
			},
			follow=True,
		)

		self.assertContains(response, "Maintenance staff cannot submit repair requests.")
		self.assertEqual(RepairRequest.objects.count(), 1)

	def test_maintenance_staff_ticket_list_shows_only_unclaimed_pending_requests(self):
		available_ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Available repair",
			description="Waiting for maintenance.",
			priority="high",
			status="pending",
		)
		RepairRequest.objects.create(
			reporter=self.other_reporter,
			assigned_staff=self.staff,
			room=self.room,
			title="Claimed repair",
			description="Already assigned.",
			priority="medium",
			status="in_progress",
		)
		RepairRequest.objects.create(
			reporter=self.other_reporter,
			room=self.room,
			title="Unclaimed in-progress repair",
			description="Active but not yet assigned.",
			priority="medium",
			status="in_progress",
		)
		RepairRequest.objects.create(
			reporter=self.other_reporter,
			room=self.room,
			title="Finished repair",
			description="Already finished.",
			priority="low",
			status="finished",
		)
		self.client.force_login(self.staff)

		response = self.client.get(reverse("tickets:ticket_list"))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "Available repair")
		self.assertContains(response, "Unclaimed in-progress repair")
		self.assertContains(response, "View")
		self.assertNotContains(response, "Take Request")
		self.assertContains(response, f'href="{reverse("tickets:ticket_detail", kwargs={"pk": available_ticket.request_id})}" class="btn btn-primary btn-sm"')
		self.assertContains(response, formats.date_format(available_ticket.created_at, "M d, Y, g:i A"))
		self.assertContains(response, self.reporter.full_name)
		self.assertNotContains(response, "Claimed repair")
		self.assertNotContains(response, "Finished repair")

	def test_maintenance_staff_tabs_show_available_active_and_finished_requests(self):
		other_staff = User.objects.create_user(
			school_id="staff-2",
			email="staff-2@example.edu",
			full_name="Other Staff",
			password="test-password",
			role="maintenance_staff",
			is_staff=True,
		)
		available = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Available for anyone",
			description="Not yet taken.",
			priority="medium",
			status="pending",
		)
		active = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Taken by me",
			description="Assigned to this staff member.",
			priority="medium",
			status="pending",
		)
		finished = RepairRequest.objects.create(
			reporter=self.reporter,
			assigned_staff=self.staff,
			room=self.room,
			title="Finished by me",
			description="Completed by this staff member.",
			priority="medium",
			status="finished",
		)
		RepairRequest.objects.create(
			reporter=self.other_reporter,
			assigned_staff=other_staff,
			room=self.room,
			title="Taken by other staff",
			description="Assigned to someone else.",
			priority="medium",
			status="in_progress",
		)
		RepairRequest.objects.create(
			reporter=self.other_reporter,
			assigned_staff=other_staff,
			room=self.room,
			title="Finished by other staff",
			description="Completed by someone else.",
			priority="medium",
			status="finished",
		)
		self.client.force_login(self.staff)
		take_response = self.client.post(
			reverse("tickets:take_ticket", kwargs={"pk": active.request_id})
		)
		self.assertRedirects(
			take_response,
			reverse("tickets:ticket_detail", kwargs={"pk": active.request_id}),
		)
		active.refresh_from_db()
		self.assertEqual(active.assigned_staff, self.staff)
		self.assertEqual(active.status, "in_progress")

		active_response = self.client.get(
			reverse("tickets:ticket_list"),
			{"tab": "active"},
		)
		self.assertEqual(active_response.status_code, 200)
		self.assertContains(active_response, "css/tickets/tickets.css?v=2")
		self.assertContains(active_response, "Taken by me")
		self.assertContains(
			active_response,
			reverse("tickets:ticket_detail", kwargs={"pk": active.request_id}),
		)
		self.assertContains(active_response, "View")
		self.assertContains(active_response, "In Progress")
		self.assertNotContains(active_response, "Available for anyone")
		self.assertNotContains(active_response, "Finished by me")
		self.assertNotContains(active_response, "Taken by other staff")

		finished_response = self.client.get(
			reverse("tickets:ticket_list"),
			{"tab": "finished"},
		)
		self.assertEqual(finished_response.status_code, 200)
		self.assertContains(finished_response, "Finished by me")
		self.assertContains(finished_response, "View")
		self.assertNotContains(finished_response, "Taken by me")
		self.assertNotContains(finished_response, "Finished by other staff")

		available_response = self.client.get(reverse("tickets:ticket_list"))
		self.assertEqual(available_response.status_code, 200)
		self.assertContains(available_response, "Available for anyone")
		self.assertNotContains(available_response, "Taken by me")
		self.assertNotContains(available_response, "Finished by me")

	def test_reporter_comment_notifies_staff_when_ticket_is_unassigned(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Unassigned ticket",
			description="Issue details",
			priority="medium",
			status="pending",
		)
		self.client.force_login(self.reporter)

		response = self.client.post(
			reverse("tickets:post_comment", kwargs={"pk": ticket.request_id}),
			{"body": "Adding more details"},
		)

		self.assertEqual(response.status_code, 302)
		self.assertEqual(RequestComment.objects.filter(request=ticket).count(), 1)
		self.assertTrue(Notification.objects.filter(user=self.staff, request=ticket).exists())

	def test_reporter_cannot_comment_on_another_users_ticket(self):
		ticket = RepairRequest.objects.create(
			reporter=self.other_reporter,
			room=self.room,
			title="Private ticket",
			description="Issue details",
			priority="medium",
			status="pending",
		)
		self.client.force_login(self.reporter)

		response = self.client.post(
			reverse("tickets:post_comment", kwargs={"pk": ticket.request_id}),
			{"body": "Unauthorized comment"},
		)

		self.assertEqual(response.status_code, 302)
		self.assertEqual(response["Location"], reverse("tickets:ticket_list"))
		self.assertEqual(RequestComment.objects.count(), 0)

	def test_maintenance_staff_can_take_pending_ticket(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Pending repair",
			description="Issue details",
			priority="medium",
			status="pending",
		)
		self.client.force_login(self.staff)

		response = self.client.post(
			reverse("tickets:take_ticket", kwargs={"pk": ticket.request_id})
		)

		ticket.refresh_from_db()
		self.assertRedirects(response, reverse("tickets:ticket_detail", kwargs={"pk": ticket.request_id}))
		self.assertEqual(ticket.assigned_staff, self.staff)
		self.assertEqual(ticket.status, "in_progress")
		detail_response = self.client.get(
			reverse("tickets:ticket_detail", kwargs={"pk": ticket.request_id})
		)
		self.assertContains(detail_response, 'id="formUpdateStatus"')
		self.assertContains(detail_response, "Finish Request")
		self.assertNotContains(detail_response, "Assign To")

	def test_pending_ticket_cannot_be_finished_before_staff_takes_it(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Pending repair",
			description="Issue details",
			priority="medium",
			status="pending",
		)
		self.client.force_login(self.staff)
		detail_url = reverse("tickets:ticket_detail", kwargs={"pk": ticket.request_id})

		detail_response = self.client.get(detail_url)
		self.assertContains(detail_response, "Take Request")
		self.assertNotContains(detail_response, 'id="formUpdateStatus"')

		response = self.client.post(
			reverse("tickets:update_status", kwargs={"pk": ticket.request_id}),
			{"new_status": "finished"},
			follow=True,
		)

		ticket.refresh_from_db()
		self.assertContains(response, "You must take this request before finishing it.")
		self.assertEqual(ticket.status, "pending")
		self.assertIsNone(ticket.assigned_staff)

	def test_only_assigned_staff_can_finish_an_in_progress_ticket(self):
		other_staff = User.objects.create_user(
			school_id="staff-other",
			email="staff-other@example.edu",
			full_name="Other Staff",
			password="test-password",
			role="maintenance_staff",
			is_staff=True,
		)
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			assigned_staff=other_staff,
			room=self.room,
			title="Assigned repair",
			description="Issue details",
			priority="medium",
			status="in_progress",
		)
		self.client.force_login(self.staff)

		response = self.client.post(
			reverse("tickets:update_status", kwargs={"pk": ticket.request_id}),
			{
				"new_status": "finished",
				"proof_photos": [self.issue_photo("proof.jpg")],
			},
			follow=True,
		)

		ticket.refresh_from_db()
		self.assertContains(response, "You must take this request before finishing it.")
		self.assertEqual(ticket.status, "in_progress")
		self.assertEqual(ticket.assigned_staff, other_staff)
		self.assertFalse(ticket.photos.filter(photo_type="proof").exists())

	def test_maintenance_staff_cannot_take_a_request_that_is_not_pending_and_unassigned(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Finished repair",
			description="Already finished.",
			priority="medium",
			status="finished",
		)
		self.client.force_login(self.staff)

		response = self.client.post(
			reverse("tickets:take_ticket", kwargs={"pk": ticket.request_id})
		)

		ticket.refresh_from_db()
		self.assertRedirects(
			response,
			reverse("tickets:ticket_detail", kwargs={"pk": ticket.request_id}),
		)
		self.assertIsNone(ticket.assigned_staff)
		self.assertEqual(ticket.status, "finished")

	def test_maintenance_staff_can_take_an_unassigned_in_progress_request(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Unassigned active repair",
			description="Active, but no staff member has taken it.",
			priority="medium",
			status="in_progress",
		)
		self.client.force_login(self.staff)

		response = self.client.post(
			reverse("tickets:take_ticket", kwargs={"pk": ticket.request_id})
		)

		ticket.refresh_from_db()
		self.assertRedirects(
			response,
			reverse("tickets:ticket_detail", kwargs={"pk": ticket.request_id}),
		)
		self.assertEqual(ticket.assigned_staff, self.staff)
		self.assertEqual(ticket.status, "in_progress")
		self.assertEqual(
			ticket.status_history.latest("changed_at").old_status,
			"in_progress",
		)

	def test_finished_status_requires_proof_photo(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Repair to finish",
			description="Issue details",
			priority="medium",
			status="in_progress",
			assigned_staff=self.staff,
		)
		self.client.force_login(self.staff)

		response = self.client.post(
			reverse("tickets:update_status", kwargs={"pk": ticket.request_id}),
			{"new_status": "finished"},
			follow=True,
		)

		ticket.refresh_from_db()
		self.assertEqual(ticket.status, "in_progress")
		self.assertContains(response, "At least one proof photo is required")

	def test_assigned_staff_sees_finish_button_and_required_proof_upload(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Repair in progress",
			description="Issue details",
			priority="medium",
			status="in_progress",
			assigned_staff=self.staff,
		)
		self.client.force_login(self.staff)

		response = self.client.get(
			reverse("tickets:ticket_detail", kwargs={"pk": ticket.request_id})
		)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'id="formUpdateStatus"')
		self.assertContains(response, "Finish Request")
		self.assertContains(response, 'data-photo-max="5"')
		self.assertContains(response, 'data-photo-existing="0"')
		self.assertNotContains(response, "Assign To")
		self.assertNotContains(response, 'id="selectNewStatus"')

	def test_proof_upload_is_rejected_unless_marking_request_finished(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Repair in progress",
			description="Issue details",
			priority="medium",
			status="in_progress",
			assigned_staff=self.staff,
		)
		self.client.force_login(self.staff)

		response = self.client.post(
			reverse("tickets:update_status", kwargs={"pk": ticket.request_id}),
			{
				"new_status": "in_progress",
				"proof_photos": [self.issue_photo("proof.jpg")],
			},
			follow=True,
		)

		ticket.refresh_from_db()
		self.assertContains(
			response,
			"Only the Finish Request action can update this ticket.",
		)
		self.assertEqual(ticket.status, "in_progress")
		self.assertFalse(ticket.photos.filter(photo_type="proof").exists())

	def test_finished_request_is_viewable_but_read_only(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Finished repair",
			description="Repair is complete.",
			priority="medium",
			status="finished",
			assigned_staff=self.staff,
		)
		RequestPhoto.objects.create(
			request=ticket,
			photo_url="/media/proof_photos/finished.jpg",
			photo_type="proof",
		)
		self.client.force_login(self.staff)

		response = self.client.get(
			reverse("tickets:ticket_detail", kwargs={"pk": ticket.request_id})
		)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "Finished repair")
		self.assertContains(response, 'src="/media/proof_photos/finished.jpg"')
		self.assertNotContains(response, 'id="panelStatusUpdate"')
		self.assertNotContains(response, 'id="formUpdateStatus"')
		self.assertNotContains(response, 'id="formPostComment"')

		status_response = self.client.post(
			reverse("tickets:update_status", kwargs={"pk": ticket.request_id}),
			{"new_status": "in_progress"},
			follow=True,
		)
		comment_response = self.client.post(
			reverse("tickets:post_comment", kwargs={"pk": ticket.request_id}),
			{"body": "Attempt to edit a finished request."},
			follow=True,
		)

		ticket.refresh_from_db()
		self.assertContains(status_response, "Finished requests are read-only.")
		self.assertContains(comment_response, "Finished requests are read-only.")
		self.assertEqual(ticket.status, "finished")
		self.assertFalse(ticket.comments.exists())

	def test_finished_status_accepts_up_to_five_proof_photos(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Repair completed",
			description="Issue details",
			priority="medium",
			status="in_progress",
			assigned_staff=self.staff,
		)
		for index in range(3):
			RequestPhoto.objects.create(
				request=ticket,
				photo_url=f"/media/proof_photos/existing-{index}.jpg",
				photo_type="proof",
			)
		self.client.force_login(self.staff)

		response = self.client.post(
			reverse("tickets:update_status", kwargs={"pk": ticket.request_id}),
			{
				"new_status": "finished",
				"proof_photos": [self.issue_photo("proof-1.jpg"), self.issue_photo("proof-2.jpg")],
			},
		)

		ticket.refresh_from_db()
		self.assertRedirects(response, reverse("tickets:ticket_detail", kwargs={"pk": ticket.request_id}))
		self.assertEqual(ticket.status, "finished")
		self.assertEqual(ticket.photos.filter(photo_type="proof").count(), 5)

	def test_proof_upload_rejects_files_that_exceed_the_total_photo_limit(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Repair in progress",
			description="Issue details",
			priority="medium",
			status="in_progress",
			assigned_staff=self.staff,
		)
		for index in range(4):
			RequestPhoto.objects.create(
				request=ticket,
				photo_url=f"/media/proof_photos/existing-{index}.jpg",
				photo_type="proof",
			)
		self.client.force_login(self.staff)

		response = self.client.post(
			reverse("tickets:update_status", kwargs={"pk": ticket.request_id}),
			{
				"new_status": "finished",
				"proof_photos": [
					self.issue_photo("proof-new-1.jpg"),
					self.issue_photo("proof-new-2.jpg"),
				],
			},
			follow=True,
		)

		ticket.refresh_from_db()
		self.assertContains(response, "A ticket can have no more than 5 proof photos.")
		self.assertEqual(ticket.status, "in_progress")
		self.assertEqual(ticket.photos.filter(photo_type="proof").count(), 4)

	def test_reporter_can_edit_unassigned_pending_ticket(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Original title",
			description="Original details",
			priority="medium",
			status="pending",
		)
		self.client.force_login(self.reporter)

		response = self.client.post(
			reverse("tickets:edit_ticket", kwargs={"pk": ticket.request_id}),
			{
				"title": "Updated title",
				"description": "Updated details",
				"priority": "high",
				"building_id": str(self.building.building_id),
				"room_id": str(self.room.room_id),
			},
		)

		ticket.refresh_from_db()
		self.assertRedirects(response, reverse("tickets:ticket_detail", kwargs={"pk": ticket.request_id}))
		self.assertEqual(ticket.title, "Updated title")
		self.assertEqual(ticket.description, "Updated details")
		self.assertEqual(ticket.priority, "high")

	def test_editing_ticket_appends_issue_photos_without_replacing_existing_photos(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			room=self.room,
			title="Original title",
			description="Original details",
			priority="medium",
			status="pending",
		)
		RequestPhoto.objects.create(
			request=ticket,
			photo_url="/media/request_photos/existing.jpg",
			photo_type="issue",
		)
		self.client.force_login(self.reporter)
		edit_url = reverse("tickets:edit_ticket", kwargs={"pk": ticket.request_id})

		edit_response = self.client.get(edit_url)

		self.assertEqual(edit_response.status_code, 200)
		self.assertContains(edit_response, "Saved issue photos are kept.")
		self.assertContains(edit_response, 'data-photo-existing="1"')

		response = self.client.post(
			edit_url,
			{
				"title": "Updated title",
				"description": "Updated details",
				"priority": "high",
				"building_id": str(self.building.building_id),
				"room_id": str(self.room.room_id),
				"photos": [self.issue_photo("new-issue.jpg")],
			},
		)

		self.assertRedirects(
			response,
			reverse("tickets:ticket_detail", kwargs={"pk": ticket.request_id}),
		)
		self.assertEqual(ticket.photos.filter(photo_type="issue").count(), 2)

	def test_reporter_cannot_edit_ticket_after_maintenance_staff_takes_it(self):
		ticket = RepairRequest.objects.create(
			reporter=self.reporter,
			assigned_staff=self.staff,
			room=self.room,
			title="Assigned repair",
			description="Issue details",
			priority="medium",
			status="in_progress",
		)
		self.client.force_login(self.reporter)

		response = self.client.post(
			reverse("tickets:edit_ticket", kwargs={"pk": ticket.request_id}),
			{
				"title": "Changed title",
				"description": "Changed details",
				"priority": "low",
				"building_id": str(self.building.building_id),
				"room_id": str(self.room.room_id),
			},
		)

		ticket.refresh_from_db()
		self.assertRedirects(response, reverse("tickets:ticket_detail", kwargs={"pk": ticket.request_id}))
		self.assertEqual(ticket.title, "Assigned repair")
