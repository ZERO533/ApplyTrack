
import threading

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connections
from django.test import TransactionTestCase

from profiles.models import JobSearchProfile

from .models import JobListing
from .queue_services import (
    claim_pending_profiles,
    claim_pending_jobs,
)


User = get_user_model()


class QueueConcurrencyTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "queue_concurrency_user"},
            password="testpass123",
        )

        self.profile_one = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Python Developer",
            required_keyword_match=True,
            is_active=True,
        )

        self.profile_two = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Django Developer",
            required_keyword_match=True,
            is_active=True,
        )

    def test_two_workers_claim_different_profiles(self):
        barrier = threading.Barrier(2)
        results = []
        errors = []

        def worker():
            close_old_connections()

            try:
                barrier.wait(timeout=10)

                claimed = claim_pending_profiles(limit=1)
                results.append(claimed)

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

        self.assertEqual(errors, [])
        self.assertEqual(len(results), 2)
        self.assertEqual(len(results[0]), 1)
        self.assertEqual(len(results[1]), 1)

        claimed_profile_ids = {
            results[0][0]["profile_id"],
            results[1][0]["profile_id"],
        }

        self.assertEqual(
            claimed_profile_ids,
            {
                self.profile_one.id,
                self.profile_two.id,
            },
        )

    def test_two_workers_claim_different_jobs(self):
        job_one = JobListing.objects.create(
            title="Python Developer",
            company_name="Company One",
            job_url="https://example.com/jobs/python",
            source="test",
        )

        job_two = JobListing.objects.create(
            title="Django Developer",
            company_name="Company Two",
            job_url="https://example.com/jobs/django",
            source="test",
        )

        barrier = threading.Barrier(2)
        results = []
        errors = []

        def worker():
            close_old_connections()

            try:
                barrier.wait(timeout=10)

                claimed = claim_pending_jobs(limit=1)
                results.append(claimed)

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

        self.assertEqual(errors, [])
        self.assertEqual(len(results), 2)
        self.assertEqual(len(results[0]), 1)
        self.assertEqual(len(results[1]), 1)

        claimed_job_ids = {
            results[0][0]["job_id"],
            results[1][0]["job_id"],
        }

        self.assertEqual(
            claimed_job_ids,
            {job_one.id, job_two.id},
        )
