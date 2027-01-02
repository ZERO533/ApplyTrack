
import uuid
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model

from profiles.models import JobSearchProfile

from .models import (
    JobListing,
    PendingJobMatch,
    PendingProfileMatch,
)

from .queue_services import (
    claim_pending_profiles,
    claim_pending_jobs,
)


User = get_user_model()


class QueueClaimingTestCase(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "claim_test_user"},
            password="testpass123",
        )

        self.profile = self.create_profile(
            "Python Developer Profile"
        )

        self.job = self.create_job(
            "Python Backend Developer"
        )

        self.pending_profile = PendingProfileMatch.objects.get(
            profile=self.profile
        )

        self.pending_job = PendingJobMatch.objects.get(
            job_listing=self.job
        )

    def create_profile(self, name):
        return JobSearchProfile.objects.create(
            user=self.user,
            profile_name=name,
            required_keyword_match=True,
            is_active=True,
        )

    def create_job(self, title):
        return JobListing.objects.create(
            title=title,
            company_name="Test Company",
            job_url=f"https://example.com/jobs/{title.lower().replace(' ', '-')}",
            source="test",
        )


class PendingProfileClaimTests(QueueClaimingTestCase):

    def test_unclaimed_profile_can_be_claimed(self):
        claimed = claim_pending_profiles()

        self.assertEqual(len(claimed), 1)
        self.assertEqual(
            claimed[0]["profile_id"],
            self.profile.id,
        )

        self.pending_profile.refresh_from_db()

        self.assertIsNotNone(self.pending_profile.claimed_at)
        self.assertEqual(
            self.pending_profile.claim_token,
            claimed[0]["claim_token"],
        )

    def test_claimed_profile_cannot_be_claimed_again(self):
        first_claim = claim_pending_profiles()

        second_claim = claim_pending_profiles()

        self.assertEqual(len(first_claim), 1)
        self.assertEqual(len(second_claim), 0)

    def test_expired_profile_claim_can_be_reclaimed(self):
        first_claim = claim_pending_profiles()

        self.pending_profile.refresh_from_db()

        self.pending_profile.claimed_at = (
            timezone.now() - timedelta(minutes=10)
        )
        self.pending_profile.save(update_fields=["claimed_at"])

        second_claim = claim_pending_profiles()

        self.assertEqual(len(second_claim), 1)

        self.assertNotEqual(
            first_claim[0]["claim_token"],
            second_claim[0]["claim_token"],
        )

    def test_profile_claim_respects_limit(self):
        self.create_profile("Django Developer Profile")
        self.create_profile("FastAPI Developer Profile")

        claimed = claim_pending_profiles(limit=2)

        self.assertEqual(len(claimed), 2)

    def test_profile_claim_contains_required_information(self):
        claimed = claim_pending_profiles()

        self.assertEqual(len(claimed), 1)

        self.assertIn("id", claimed[0])
        self.assertIn("profile_id", claimed[0])
        self.assertIn("generation", claimed[0])
        self.assertIn("claim_token", claimed[0])

        self.assertIsInstance(
            claimed[0]["claim_token"],
            uuid.UUID,
        )


class PendingJobClaimTests(QueueClaimingTestCase):

    def test_unclaimed_job_can_be_claimed(self):
        claimed = claim_pending_jobs()

        self.assertEqual(len(claimed), 1)
        self.assertEqual(
            claimed[0]["job_id"],
            self.job.id,
        )

        self.pending_job.refresh_from_db()

        self.assertIsNotNone(self.pending_job.claimed_at)
        self.assertEqual(
            self.pending_job.claim_token,
            claimed[0]["claim_token"],
        )

    def test_claimed_job_cannot_be_claimed_again(self):
        first_claim = claim_pending_jobs()

        second_claim = claim_pending_jobs()

        self.assertEqual(len(first_claim), 1)
        self.assertEqual(len(second_claim), 0)

    def test_expired_job_claim_can_be_reclaimed(self):
        first_claim = claim_pending_jobs()

        self.pending_job.refresh_from_db()

        self.pending_job.claimed_at = (
            timezone.now() - timedelta(minutes=10)
        )
        self.pending_job.save(update_fields=["claimed_at"])

        second_claim = claim_pending_jobs()

        self.assertEqual(len(second_claim), 1)

        self.assertNotEqual(
            first_claim[0]["claim_token"],
            second_claim[0]["claim_token"],
        )

    def test_job_claim_respects_limit(self):
        self.create_job("Django Backend Developer")
        self.create_job("FastAPI Backend Developer")

        claimed = claim_pending_jobs(limit=2)

        self.assertEqual(len(claimed), 2)

    def test_job_claim_contains_required_information(self):
        claimed = claim_pending_jobs()

        self.assertEqual(len(claimed), 1)

        self.assertIn("id", claimed[0])
        self.assertIn("job_id", claimed[0])
        self.assertIn("generation", claimed[0])
        self.assertIn("claim_token", claimed[0])

        self.assertIsInstance(
            claimed[0]["claim_token"],
            uuid.UUID,
        )
