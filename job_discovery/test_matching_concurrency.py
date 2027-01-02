
import threading

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connections
from django.test import TransactionTestCase

from profiles.models import JobSearchProfile

from .models import JobListing, ProfileJobMatch
from .matching_service import save_new_matches


User = get_user_model()


class MatchingConcurrencyTests(TransactionTestCase):

    reset_sequences = True

    def setUp(self):

        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "concurrency_user"},
            password="testpass123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Python Developer",
            required_keyword_match=True,
            is_active=True,
        )

        self.job = JobListing.objects.create(
            title="Python Backend Developer",
            company_name="Test Company",
            job_url="https://example.com/concurrency-test",
            source="test",
        )

        self.results = [{
            "profile": self.profile,
            "job": self.job,
            "score": 90,
            "reasons": ["Python skill matched"],
        }]

    def test_two_workers_create_same_match_concurrently(self):

        barrier = threading.Barrier(2)

        results = []
        errors = []

        def worker():

            close_old_connections()

            try:
                barrier.wait(timeout=10)

                created = save_new_matches(self.results)

                results.append(created)

            except Exception as error:
                errors.append(error)

            finally:
                connections.close_all()

        thread_one = threading.Thread(target=worker)
        thread_two = threading.Thread(target=worker)

        thread_one.start()
        thread_two.start()

        thread_one.join(timeout=30)
        thread_two.join(timeout=30)

        self.assertFalse(
            thread_one.is_alive(),
            "Worker one did not finish.",
        )

        self.assertFalse(
            thread_two.is_alive(),
            "Worker two did not finish.",
        )

        self.assertEqual(
            errors,
            [],
            f"Worker errors: {errors}",
        )

        self.assertEqual(
            sorted(results),
            [0, 1],
        )

        self.assertEqual(
            ProfileJobMatch.objects.filter(
                profile=self.profile,
                job_listing=self.job,
            ).count(),
            1,
        )
