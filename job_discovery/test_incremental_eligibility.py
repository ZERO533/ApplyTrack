
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from profiles.models import JobSearchProfile

from .incremental_processor import (
    process_job_profile_batch,
    process_profile_job_batch,
)
from .models import JobListing, ProfileJobMatch


User = get_user_model()


class IncrementalEligibilityTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="incremental_eligibility",
            password="test-password",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Backend Developer",
            required_keyword_match=True,
        )

        self.job = JobListing.objects.create(
            title="Python Developer",
            company_name="Example Company",
            description="Python and Django development",
            location="Remote",
            job_url="https://example.com/eligibility",
            source="TEST",
        )

    def create_match(self, score, is_eligible):
        return ProfileJobMatch.objects.create(
            profile=self.profile,
            job_listing=self.job,
            match_score=score,
            match_reasons=["Python matched"],
            is_eligible=is_eligible,
        )

    @patch("job_discovery.incremental_processor.calculate_job_match")
    def test_new_match_below_threshold_is_ineligible(
        self,
        mock_calculate,
    ):
        mock_calculate.return_value = {
            "matched": True,
            "score": 35,
            "reasons": ["Python matched"],
        }

        result = process_profile_job_batch(
            self.profile,
            [self.job],
        )

        match = ProfileJobMatch.objects.get(
            profile=self.profile,
            job_listing=self.job,
        )

        self.assertEqual(result["created"], 1)
        self.assertEqual(match.match_score, 35)
        self.assertFalse(match.is_eligible)

    @patch("job_discovery.incremental_processor.calculate_job_match")
    def test_new_match_at_threshold_is_eligible(
        self,
        mock_calculate,
    ):
        mock_calculate.return_value = {
            "matched": True,
            "score": 40,
            "reasons": ["Python matched"],
        }

        result = process_profile_job_batch(
            self.profile,
            [self.job],
        )

        match = ProfileJobMatch.objects.get(
            profile=self.profile,
            job_listing=self.job,
        )

        self.assertEqual(result["created"], 1)
        self.assertTrue(match.is_eligible)

    @patch("job_discovery.incremental_processor.calculate_job_match")
    def test_existing_match_becomes_ineligible_below_threshold(
        self,
        mock_calculate,
    ):
        match = self.create_match(
            score=60,
            is_eligible=True,
        )

        mock_calculate.return_value = {
            "matched": True,
            "score": 35,
            "reasons": ["Metadata mismatch"],
        }

        result = process_profile_job_batch(
            self.profile,
            [self.job],
        )

        match.refresh_from_db()

        self.assertEqual(result["updated"], 1)
        self.assertEqual(match.match_score, 35)
        self.assertFalse(match.is_eligible)

    @patch("job_discovery.incremental_processor.calculate_job_match")
    def test_existing_match_becomes_eligible_again(
        self,
        mock_calculate,
    ):
        match = self.create_match(
            score=35,
            is_eligible=False,
        )

        mock_calculate.return_value = {
            "matched": True,
            "score": 65,
            "reasons": ["Strong match"],
        }

        result = process_profile_job_batch(
            self.profile,
            [self.job],
        )

        match.refresh_from_db()

        self.assertEqual(result["updated"], 1)
        self.assertEqual(match.match_score, 65)
        self.assertTrue(match.is_eligible)

    @patch("job_discovery.incremental_processor.calculate_job_match")
    def test_job_batch_uses_same_eligibility_threshold(
        self,
        mock_calculate,
    ):
        mock_calculate.return_value = {
            "matched": True,
            "score": 25,
            "reasons": ["Weak match"],
        }

        result = process_job_profile_batch(
            self.job,
            [self.profile],
        )

        match = ProfileJobMatch.objects.get(
            profile=self.profile,
            job_listing=self.job,
        )

        self.assertEqual(result["created"], 1)
        self.assertFalse(match.is_eligible)
