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
        self.count = 0

    def tearDown(self) -> None:
        self.test_client.__exit__(None, None, None)
        if self.db_file.exists():
            self.db_file.unlink()

    def test_signup_and_login(self) -> None:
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

    def test_user_can_create_booking(self) -> None:
        user_token = self.signup("Riya Sharma", "user")
        beautician_token = self.signup("Maya Kapoor", "beautician")

        self.add_profile(beautician_token)
        self.add_slot(beautician_token)

        response = self.client.post(
            "/bookings",
            headers=self.auth_header(user_token),
            json=self.booking_data(),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "requested")

    def test_same_slot_cannot_be_booked_twice(self) -> None:
        first_user_token = self.signup("Riya Sharma", "user")
        second_user_token = self.signup("Aman Verma", "user")
        beautician_token = self.signup("Maya Kapoor", "beautician")

        self.add_profile(beautician_token)
        self.add_slot(beautician_token)

        first_response = self.client.post(
            "/bookings",
            headers=self.auth_header(first_user_token),
            json=self.booking_data(),
        )
        second_response = self.client.post(
            "/bookings",
            headers=self.auth_header(second_user_token),
            json=self.booking_data(),
        )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 409)

    def signup(self, full_name: str, role: str) -> str:
        self.count += 1
        email = f"{role}{self.count}@example.com"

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

    def add_profile(self, beautician_token: str) -> None:
        response = self.client.post(
            "/beauticians/profile",
            headers=self.auth_header(beautician_token),
            json={
                "bio": "Home beauty expert",
                "city_name": "Mumbai",
                "current_latitude": 19.076,
                "current_longitude": 72.8777,
                "offered_services": ["facial"],
            },
        )

        self.assertEqual(response.status_code, 200)

    def add_slot(self, beautician_token: str) -> None:
        response = self.client.post(
            "/beauticians/availability",
            headers=self.auth_header(beautician_token),
            json={
                "slot_start_time": "2026-04-08T10:00:00",
                "slot_end_time": "2026-04-08T11:00:00",
            },
        )

        self.assertEqual(response.status_code, 200)

    def booking_data(self) -> dict[str, object]:
        return {
            "requested_service_name": "facial",
            "requested_start_time": "2026-04-08T10:00:00",
            "requested_end_time": "2026-04-08T11:00:00",
            "customer_latitude": 19.082,
            "customer_longitude": 72.881,
        }

    def auth_header(self, token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}


if __name__ == "__main__":
    unittest.main()
