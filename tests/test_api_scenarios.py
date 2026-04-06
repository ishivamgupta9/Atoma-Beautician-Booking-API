import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import application


class BookingApiTests(unittest.TestCase):
    db_file = Path("/Users/shivam/Documents/Cuatro AI labs/atoma_booking.db")

    def setUp(self) -> None:
        if self.db_file.exists():
            self.db_file.unlink()
        self.test_client = TestClient(application)
        self.client = self.test_client.__enter__()
        self.email_count = 0

    def tearDown(self) -> None:
        self.test_client.__exit__(None, None, None)
        if self.db_file.exists():
            self.db_file.unlink()

    def test_full_booking_flow(self) -> None:
        user_token = self.signup("Riya Sharma", "user")
        beautician_token = self.signup("Maya Kapoor", "beautician")
        admin_token = self.signup("Admin Person", "admin")

        profile_response = self.client.post(
            "/beauticians/profile",
            headers=self.auth_header(beautician_token),
            json={
                "bio": "Certified home beauty professional",
                "city_name": "Mumbai",
                "current_latitude": 19.076,
                "current_longitude": 72.8777,
                "offered_services": ["facial", "hair spa", "facial"],
            },
        )
        self.assertEqual(profile_response.status_code, 200)
        self.assertEqual(
            profile_response.json()["offered_services"],
            ["facial", "hair spa"],
        )

        availability_response = self.client.post(
            "/beauticians/availability",
            headers=self.auth_header(beautician_token),
            json={
                "slot_start_time": "2026-04-08T10:00:00",
                "slot_end_time": "2026-04-08T11:00:00",
            },
        )
        self.assertEqual(availability_response.status_code, 200)

        booking_response = self.client.post(
            "/bookings",
            headers=self.auth_header(user_token),
            json={
                "requested_service_name": "facial",
                "requested_start_time": "2026-04-08T10:00:00",
                "requested_end_time": "2026-04-08T11:00:00",
                "customer_latitude": 19.082,
                "customer_longitude": 72.881,
            },
        )
        self.assertEqual(booking_response.status_code, 200)
        booking_id = booking_response.json()["id"]

        accept_response = self.client.patch(
            f"/bookings/{booking_id}/status",
            headers=self.auth_header(beautician_token),
            json={"status": "accepted"},
        )
        self.assertEqual(accept_response.status_code, 200)
        self.assertEqual(accept_response.json()["status"], "accepted")

        admin_response = self.client.get(
            "/admin/bookings?status=accepted",
            headers=self.auth_header(admin_token),
        )
        self.assertEqual(admin_response.status_code, 200)
        self.assertEqual(len(admin_response.json()), 1)

    def test_duplicate_booking_returns_conflict(self) -> None:
        first_user_token = self.signup("User One", "user")
        second_user_token = self.signup("User Two", "user")
        beautician_token = self.signup("Beautician One", "beautician")

        self.add_profile_and_slot(beautician_token)

        first_booking = self.client.post(
            "/bookings",
            headers=self.auth_header(first_user_token),
            json=self.booking_payload(),
        )
        self.assertEqual(first_booking.status_code, 200)

        second_booking = self.client.post(
            "/bookings",
            headers=self.auth_header(second_user_token),
            json=self.booking_payload(),
        )
        self.assertEqual(second_booking.status_code, 409)
        self.assertEqual(
            second_booking.json()["detail"],
            "This slot has already been booked. Please choose another time.",
        )

    def test_overlapping_availability_is_blocked(self) -> None:
        beautician_token = self.signup("Overlap Artist", "beautician")

        self.client.post(
            "/beauticians/profile",
            headers=self.auth_header(beautician_token),
            json={
                "bio": "Home salon expert",
                "city_name": "Mumbai",
                "current_latitude": 19.076,
                "current_longitude": 72.8777,
                "offered_services": ["facial"],
            },
        )

        first_slot = self.client.post(
            "/beauticians/availability",
            headers=self.auth_header(beautician_token),
            json={
                "slot_start_time": "2026-04-08T10:00:00",
                "slot_end_time": "2026-04-08T11:00:00",
            },
        )
        self.assertEqual(first_slot.status_code, 200)

        overlapping_slot = self.client.post(
            "/beauticians/availability",
            headers=self.auth_header(beautician_token),
            json={
                "slot_start_time": "2026-04-08T10:30:00",
                "slot_end_time": "2026-04-08T11:30:00",
            },
        )
        self.assertEqual(overlapping_slot.status_code, 409)

    def test_user_cannot_accept_booking(self) -> None:
        user_token = self.signup("Riya Sharma", "user")
        beautician_token = self.signup("Maya Kapoor", "beautician")

        self.add_profile_and_slot(beautician_token)

        booking_response = self.client.post(
            "/bookings",
            headers=self.auth_header(user_token),
            json=self.booking_payload(),
        )
        booking_id = booking_response.json()["id"]

        invalid_update = self.client.patch(
            f"/bookings/{booking_id}/status",
            headers=self.auth_header(user_token),
            json={"status": "accepted"},
        )
        self.assertEqual(invalid_update.status_code, 403)

    def test_invalid_status_transition_is_blocked(self) -> None:
        user_token = self.signup("Riya Sharma", "user")
        beautician_token = self.signup("Maya Kapoor", "beautician")

        self.add_profile_and_slot(beautician_token)

        booking_response = self.client.post(
            "/bookings",
            headers=self.auth_header(user_token),
            json=self.booking_payload(),
        )
        booking_id = booking_response.json()["id"]

        invalid_transition = self.client.patch(
            f"/bookings/{booking_id}/status",
            headers=self.auth_header(beautician_token),
            json={"status": "completed"},
        )
        self.assertEqual(invalid_transition.status_code, 400)

    def test_non_admin_cannot_open_admin_bookings(self) -> None:
        user_token = self.signup("Riya Sharma", "user")

        response = self.client.get(
            "/admin/bookings",
            headers=self.auth_header(user_token),
        )
        self.assertEqual(response.status_code, 403)

    def test_login_works_with_registered_user(self) -> None:
        self.signup("Riya Sharma", "user")

        response = self.client.post(
            "/auth/login",
            json={
                "email_address": "user1@example.com",
                "password": "secret123",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["role"], "user")

    def test_cancelled_booking_opens_slot_again(self) -> None:
        first_user_token = self.signup("User One", "user")
        second_user_token = self.signup("User Two", "user")
        beautician_token = self.signup("Beautician One", "beautician")

        self.add_profile_and_slot(beautician_token)

        first_booking = self.client.post(
            "/bookings",
            headers=self.auth_header(first_user_token),
            json=self.booking_payload(),
        )
        self.assertEqual(first_booking.status_code, 200)
        booking_id = first_booking.json()["id"]

        cancel_response = self.client.patch(
            f"/bookings/{booking_id}/status",
            headers=self.auth_header(first_user_token),
            json={"status": "cancelled"},
        )
        self.assertEqual(cancel_response.status_code, 200)
        self.assertEqual(cancel_response.json()["status"], "cancelled")

        second_booking = self.client.post(
            "/bookings",
            headers=self.auth_header(second_user_token),
            json=self.booking_payload(),
        )
        self.assertEqual(second_booking.status_code, 200)

    def signup(self, full_name: str, role: str) -> str:
        self.email_count += 1
        email = f"{role}{self.email_count}@example.com"
        response = self.client.post(
            "/auth/signup",
            json={
                "full_name": full_name,
                "email_address": email,
                "password": "secret123",
                "role": role,
            },
        )
        self.assertEqual(response.status_code, 200)
        return response.json()["access_token"]

    def auth_header(self, token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def booking_payload(self) -> dict[str, object]:
        return {
            "requested_service_name": "facial",
            "requested_start_time": "2026-04-08T10:00:00",
            "requested_end_time": "2026-04-08T11:00:00",
            "customer_latitude": 19.082,
            "customer_longitude": 72.881,
        }

    def add_profile_and_slot(self, beautician_token: str) -> None:
        profile_response = self.client.post(
            "/beauticians/profile",
            headers=self.auth_header(beautician_token),
            json={
                "bio": "Certified home beauty professional",
                "city_name": "Mumbai",
                "current_latitude": 19.076,
                "current_longitude": 72.8777,
                "offered_services": ["facial", "hair spa"],
            },
        )
        self.assertEqual(profile_response.status_code, 200)

        availability_response = self.client.post(
            "/beauticians/availability",
            headers=self.auth_header(beautician_token),
            json={
                "slot_start_time": "2026-04-08T10:00:00",
                "slot_end_time": "2026-04-08T11:00:00",
            },
        )
        self.assertEqual(availability_response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
