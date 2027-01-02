
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from profiles.models import JobSearchProfile

from .incremental_processor import process_profile_job_batch
from .models import JobListing, ProfileJobMatch


User = get_user_model()


class IncrementalEligibilityEdgeTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="eligibility_edge_tester",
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
            job_url="https://example.com/eligibility-edges",
            source="TEST",
        )

    def run_matching(self, score):
        with patch(
            "job_discovery.incremental_processor.calculate_job_match"
        ) as mock_calculate:
            mock_calculate.return_value = {
                "matched": True,
                "score": score,
                "reasons": ["Test matching result"],
            }

            return process_profile_job_batch(
                self.profile,
                [self.job],
            )

    def test_score_39_is_ineligible(self):
        self.run_matching(39)

        match = ProfileJobMatch.objects.get(
            profile=self.profile,
            job_listing=self.job,
        )

        self.assertEqual(match.match_score, 39)
        self.assertFalse(match.is_eligible)

    def test_score_40_is_eligible(self):
        self.run_matching(40)

        match = ProfileJobMatch.objects.get(
            profile=self.profile,
            job_listing=self.job,
        )

        self.assertEqual(match.match_score, 40)
        self.assertTrue(match.is_eligible)

    def test_score_41_is_eligible(self):
        self.run_matching(41)

        match = ProfileJobMatch.objects.get(
            profile=self.profile,
            job_listing=self.job,
        )

        self.assertEqual(match.match_score, 41)
        self.assertTrue(match.is_eligible)

    def test_saved_status_is_preserved_when_match_becomes_ineligible(self):
        match = ProfileJobMatch.objects.create(
            profile=self.profile,
            job_listing=self.job,
            match_score=70,
            match_reasons=["Previously strong match"],
            status="SAVED",
            is_eligible=True,
        )

        self.run_matching(39)

        match.refresh_from_db()

        self.assertEqual(match.match_score, 39)
        self.assertFalse(match.is_eligible)
        self.assertEqual(match.status, "SAVED")

    def test_dismissed_status_is_preserved_when_match_becomes_eligible(self):
        match = ProfileJobMatch.objects.create(
            profile=self.profile,
            job_listing=self.job,
            match_score=30,
            match_reasons=["Previously weak match"],
            status="DISMISSED",
            is_eligible=False,
        )

        self.run_matching(60)

        match.refresh_from_db()

        self.assertEqual(match.match_score, 60)
        self.assertTrue(match.is_eligible)
        self.assertEqual(match.status, "DISMISSED")

