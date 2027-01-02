
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from profiles.models import JobSearchProfile

from .incremental_processor import (
    process_job,
    process_job_profile_batch,
    process_pending_matches,
    process_profile,
    process_profile_job_batch,
)
from .models import (
    JobListing,
    PendingJobMatch,
    PendingProfileMatch,
    ProfileJobMatch,
)
from .queue_services import (
    claim_pending_profiles,
    claim_pending_jobs,
)
import uuid
from django.utils import timezone

class IncrementalProcessorTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            **{User.USERNAME_FIELD: "processor_test_user"},
            password="testpass123",
        )


    def create_profile(self, is_active=True):
        profile_count = JobSearchProfile.objects.filter(
            user=self.user
        ).count()

        return JobSearchProfile.objects.create(
            user=self.user,
            profile_name=f"Python Developer Profile {profile_count + 1}",
            required_keyword_match=True,
            is_active=is_active,
        )


    def create_job(self, is_active=True):
        return JobListing.objects.create(
            title="Python Developer",
            company_name="Example Company",
            description="Python and Django development",
            location="Remote",
            job_url="https://example.com/jobs/1",
            source="TEST",
            is_active=is_active,
        )

    def create_match(
        self,
        profile,
        job,
        score=80,
        status="NEW",
        is_eligible=True,
    ):
        return ProfileJobMatch.objects.create(
            profile=profile,
            job_listing=job,
            match_score=score,
            match_reasons=["Python matched"],
            status=status,
            is_eligible=is_eligible,
        )


class ProcessProfileJobBatchTests(IncrementalProcessorTests):

    @patch("job_discovery.incremental_processor.calculate_job_match")
    def test_creates_new_matching_record(self, mock_calculate):

        profile = self.create_profile()
        job = self.create_job()

        mock_calculate.return_value = {
            "matched": True,
            "score": 85,
            "reasons": ["Python matched"],
        }

        result = process_profile_job_batch(
            profile,
            [job],
        )

        self.assertEqual(result["created"], 1)
        self.assertEqual(result["updated"], 0)
        self.assertEqual(result["became_ineligible"], 0)

        match = ProfileJobMatch.objects.get(
            profile=profile,
            job_listing=job,
        )

        self.assertEqual(match.match_score, 85)
        self.assertEqual(match.status, "NEW")
        self.assertTrue(match.is_eligible)

    @patch("job_discovery.incremental_processor.calculate_job_match")
    def test_updates_existing_matching_record(self, mock_calculate):

        profile = self.create_profile()
        job = self.create_job()

        match = self.create_match(
            profile,
            job,
            score=60,
            status="SAVED",
        )

        mock_calculate.return_value = {
            "matched": True,
            "score": 90,
            "reasons": ["Python and Django matched"],
        }

        result = process_profile_job_batch(
            profile,
            [job],
        )

        match.refresh_from_db()

        self.assertEqual(result["created"], 0)
        self.assertEqual(result["updated"], 1)
        self.assertEqual(match.match_score, 90)
        self.assertEqual(match.status, "SAVED")
        self.assertTrue(match.is_eligible)

    @patch("job_discovery.incremental_processor.calculate_job_match")
    def test_marks_previous_match_ineligible_when_no_longer_matching(
        self,
        mock_calculate,
    ):

        profile = self.create_profile()
        job = self.create_job()

        match = self.create_match(
            profile,
            job,
            is_eligible=True,
        )

        mock_calculate.return_value = {
            "matched": False,
            "score": 0,
            "reasons": [],
        }

        result = process_profile_job_batch(
            profile,
            [job],
        )

        match.refresh_from_db()

        self.assertEqual(result["created"], 0)
        self.assertEqual(result["updated"], 0)
        self.assertEqual(result["became_ineligible"], 1)
        self.assertFalse(match.is_eligible)

    @patch("job_discovery.incremental_processor.calculate_job_match")
    def test_empty_jobs_returns_zero_counts(self, mock_calculate):

        profile = self.create_profile()

        result = process_profile_job_batch(
            profile,
            [],
        )

        self.assertEqual(
            result,
            {
                "created": 0,
                "updated": 0,
                "became_ineligible": 0,
            },
        )

        mock_calculate.assert_not_called()


class ProcessJobProfileBatchTests(IncrementalProcessorTests):

    @patch("job_discovery.incremental_processor.calculate_job_match")
    def test_creates_new_matching_record(self, mock_calculate):

        profile = self.create_profile()
        job = self.create_job()

        mock_calculate.return_value = {
            "matched": True,
            "score": 75,
            "reasons": ["Python matched"],
        }

        result = process_job_profile_batch(
            job,
            [profile],
        )

        self.assertEqual(result["created"], 1)
        self.assertEqual(result["updated"], 0)
        self.assertEqual(result["became_ineligible"], 0)

        match = ProfileJobMatch.objects.get(
            profile=profile,
            job_listing=job,
        )

        self.assertEqual(match.match_score, 75)
        self.assertTrue(match.is_eligible)

    @patch("job_discovery.incremental_processor.calculate_job_match")
    def test_marks_previous_match_ineligible(self, mock_calculate):

        profile = self.create_profile()
        job = self.create_job()

        match = self.create_match(
            profile,
            job,
        )

        mock_calculate.return_value = {
            "matched": False,
            "score": 0,
            "reasons": [],
        }

        result = process_job_profile_batch(
            job,
            [profile],
        )

        match.refresh_from_db()

        self.assertEqual(result["became_ineligible"], 1)
        self.assertFalse(match.is_eligible)

    @patch("job_discovery.incremental_processor.calculate_job_match")
    def test_preserves_saved_status_when_updating(self, mock_calculate):

        profile = self.create_profile()
        job = self.create_job()

        match = self.create_match(
            profile,
            job,
            status="SAVED",
        )

        mock_calculate.return_value = {
            "matched": True,
            "score": 95,
            "reasons": ["Strong match"],
        }

        process_job_profile_batch(
            job,
            [profile],
        )

        match.refresh_from_db()

        self.assertEqual(match.status, "SAVED")
        self.assertEqual(match.match_score, 95)

    @patch("job_discovery.incremental_processor.calculate_job_match")
    def test_empty_profiles_returns_zero_counts(self, mock_calculate):

        job = self.create_job()

        result = process_job_profile_batch(
            job,
            [],
        )

        self.assertEqual(
            result,
            {
                "created": 0,
                "updated": 0,
                "became_ineligible": 0,
            },
        )

        mock_calculate.assert_not_called()


class IneligibleMatchTests(IncrementalProcessorTests):

    def test_marks_inactive_profile_matches_ineligible(self):

        profile = self.create_profile()
        job = self.create_job()

        match = self.create_match(
            profile,
            job,
        )

        from job_discovery.incremental_processor import (
            mark_profile_matches_ineligible,
        )

        count = mark_profile_matches_ineligible(profile.id)

        match.refresh_from_db()

        self.assertEqual(count, 1)
        self.assertFalse(match.is_eligible)

    def test_marks_inactive_job_matches_ineligible(self):

        profile = self.create_profile()
        job = self.create_job()

        match = self.create_match(
            profile,
            job,
        )

        from job_discovery.incremental_processor import (
            mark_job_matches_ineligible,
        )

        count = mark_job_matches_ineligible(job.id)

        match.refresh_from_db()

        self.assertEqual(count, 1)
        self.assertFalse(match.is_eligible)


class ProcessProfileTests(IncrementalProcessorTests):

    @patch("job_discovery.incremental_processor.process_profile_job_batch")
    def test_processes_active_profile(self, mock_batch):

        profile = self.create_profile()

        job1 = self.create_job()
        job2 = JobListing.objects.create(
            title="Django Developer",
            company_name="Another Company",
            description="Django development",
            location="Remote",
            job_url="https://example.com/jobs/2",
            source="TEST",
        )

        mock_batch.return_value = {
            "created": 1,
            "updated": 2,
            "became_ineligible": 0,
        }

        result = process_profile(
            profile.id,
            batch_size=1,
        )

        self.assertEqual(result["created"], 2)
        self.assertEqual(result["updated"], 4)
        self.assertEqual(result["became_ineligible"], 0)
        self.assertEqual(mock_batch.call_count, 2)

    def test_returns_zero_when_profile_does_not_exist(self):

        result = process_profile(
            999999,
            batch_size=10,
        )

        self.assertEqual(
            result,
            {
                "created": 0,
                "updated": 0,
                "became_ineligible": 0,
            },
        )

    def test_marks_matches_ineligible_for_inactive_profile(self):

        profile = self.create_profile()
        job = self.create_job()

        match = self.create_match(
            profile,
            job,
        )

        profile.is_active = False
        profile.save()

        result = process_profile(
            profile.id,
            batch_size=10,
        )

        match.refresh_from_db()

        self.assertEqual(result["became_ineligible"], 1)
        self.assertFalse(match.is_eligible)


class ProcessJobTests(IncrementalProcessorTests):

    @patch("job_discovery.incremental_processor.process_job_profile_batch")
    def test_processes_active_job(self, mock_batch):

        job = self.create_job()

        self.create_profile()
        self.create_profile()

        mock_batch.return_value = {
            "created": 1,
            "updated": 0,
            "became_ineligible": 0,
        }

        result = process_job(
            job.id,
            batch_size=1,
        )

        self.assertEqual(result["created"], 2)
        self.assertEqual(result["updated"], 0)
        self.assertEqual(mock_batch.call_count, 2)

    def test_returns_zero_when_job_does_not_exist(self):

        result = process_job(
            999999,
            batch_size=10,
        )

        self.assertEqual(
            result,
            {
                "created": 0,
                "updated": 0,
                "became_ineligible": 0,
            },
        )

    def test_marks_matches_ineligible_for_inactive_job(self):

        profile = self.create_profile()
        job = self.create_job()

        match = self.create_match(
            profile,
            job,
        )

        job.is_active = False
        job.save()

        result = process_job(
            job.id,
            batch_size=10,
        )

        match.refresh_from_db()

        self.assertEqual(result["became_ineligible"], 1)
        self.assertFalse(match.is_eligible)


class ProcessPendingMatchesTests(IncrementalProcessorTests):

    @patch("job_discovery.incremental_processor.process_profile")
    @patch("job_discovery.incremental_processor.process_job")

    def test_processes_pending_profiles_and_jobs(
        self,
        mock_process_job,
        mock_process_profile,
    ):

        profile = self.create_profile()
        job = self.create_job()

        mock_process_profile.return_value = {
            "created": 2,
            "updated": 1,
            "became_ineligible": 0,
        }

        mock_process_job.return_value = {
            "created": 3,
            "updated": 2,
            "became_ineligible": 1,
        }

        result = process_pending_matches(
            batch_size=10,
            max_items=100,
        )

        self.assertEqual(result["profiles_processed"], 1)
        self.assertEqual(result["jobs_processed"], 1)

        self.assertEqual(result["created"], 5)
        self.assertEqual(result["updated"], 3)
        self.assertEqual(result["became_ineligible"], 1)

        mock_process_profile.assert_called_once_with(
            profile.id,
            10,
        )

        mock_process_job.assert_called_once_with(
            job.id,
            10,
        )

        self.assertFalse(
            PendingProfileMatch.objects.filter(
                profile=profile,
            ).exists()
        )

        self.assertFalse(
            PendingJobMatch.objects.filter(
                job_listing=job,
            ).exists()
        )

    @patch("job_discovery.incremental_processor.process_profile")
    def test_keeps_pending_profile_if_generation_changes(
        self,
        mock_process_profile,
    ):

        profile = self.create_profile()

        pending = PendingProfileMatch.objects.get(
            profile=profile,
        )

        original_generation = pending.generation

        def process_and_increment(profile_id, batch_size):

            PendingProfileMatch.objects.filter(
                profile_id=profile_id,
            ).update(
                generation=original_generation + 1,
            )

            return {
                "created": 1,
                "updated": 0,
                "became_ineligible": 0,
            }

        mock_process_profile.side_effect = process_and_increment

        result = process_pending_matches()

        pending.refresh_from_db()

        self.assertEqual(result["profiles_processed"], 1)
        self.assertEqual(
            pending.generation,
            original_generation + 1,
        )
        self.assertIsNone(pending.claimed_at)
        self.assertIsNone(pending.claim_token)

    @patch("job_discovery.incremental_processor.process_profile")
    def test_keeps_pending_profile_when_processing_fails(
        self,
        mock_process_profile,
    ):
        profile = self.create_profile()

        mock_process_profile.side_effect = RuntimeError(
            "Processing failed",
        )

        with self.assertRaises(RuntimeError):
            process_pending_matches()

        pending = PendingProfileMatch.objects.get(
            profile=profile,
        )

        self.assertIsNotNone(pending.claimed_at)
        self.assertIsNotNone(pending.claim_token)

        # Simulate the worker lease expiring.
        pending.claimed_at = (
            pending.claimed_at - timezone.timedelta(minutes=10)
        )
        pending.save(update_fields=["claimed_at"])

        mock_process_profile.side_effect = None
        mock_process_profile.return_value = {
            "created": 1,
            "updated": 0,
            "became_ineligible": 0,
        }

        result = process_pending_matches()

        self.assertEqual(result["profiles_processed"], 1)

        self.assertEqual(
            mock_process_profile.call_count,
            2,
        )

        self.assertFalse(
            PendingProfileMatch.objects.filter(
                profile=profile,
            ).exists()
        )


    @patch("job_discovery.incremental_processor.process_job")
    def test_keeps_pending_job_when_processing_fails(
        self,
        mock_process_job,
    ):
        job = self.create_job()

        mock_process_job.side_effect = RuntimeError(
            "Processing failed",
        )

        with self.assertRaises(RuntimeError):
            process_pending_matches()

        pending = PendingJobMatch.objects.get(
            job_listing=job,
        )

        self.assertIsNotNone(pending.claimed_at)
        self.assertIsNotNone(pending.claim_token)

        # Simulate the worker lease expiring.
        pending.claimed_at = (
            pending.claimed_at - timezone.timedelta(minutes=10)
        )
        pending.save(update_fields=["claimed_at"])

        mock_process_job.side_effect = None
        mock_process_job.return_value = {
            "created": 1,
            "updated": 0,
            "became_ineligible": 0,
        }

        result = process_pending_matches()

        self.assertEqual(result["jobs_processed"], 1)

        self.assertEqual(
            mock_process_job.call_count,
            2,
        )

        self.assertFalse(
            PendingJobMatch.objects.filter(
                job_listing=job,
            ).exists()
        )

    def test_max_items_limits_pending_profiles(self):

        profiles = [
            self.create_profile()
            for _ in range(3)
        ]

        with patch(
            "job_discovery.incremental_processor.process_profile",
            return_value={
                "created": 0,
                "updated": 0,
                "became_ineligible": 0,
            },
        ) as mock_process:

            result = process_pending_matches(
                max_items=2,
            )

        self.assertEqual(result["profiles_processed"], 2)
        self.assertEqual(mock_process.call_count, 2)

    @patch("job_discovery.incremental_processor.process_profile")
    def test_recovers_expired_profile_claim(
        self,
        mock_process_profile,
    ):
        profile = self.create_profile()

        first_claim = claim_pending_profiles(
            limit=1,
            lease_seconds=1,
        )

        self.assertEqual(len(first_claim), 1)

        pending = PendingProfileMatch.objects.get(
            profile=profile,
        )

        pending.claimed_at = (
            pending.claimed_at - timezone.timedelta(minutes=5)
        )
        pending.save(update_fields=["claimed_at"])

        mock_process_profile.return_value = {
            "created": 1,
            "updated": 0,
            "became_ineligible": 0,
        }

        result = process_pending_matches()

        self.assertEqual(result["profiles_processed"], 1)

        mock_process_profile.assert_called_once_with(
            profile.id,
            100,
        )

        self.assertFalse(
            PendingProfileMatch.objects.filter(
                profile=profile,
            ).exists()
        )

        self.assertEqual(result["profiles_processed"], 1)
        mock_process_profile.assert_called_once_with(
            profile.id,
            100,
        )

        self.assertFalse(
            PendingProfileMatch.objects.filter(
                profile=profile,
            ).exists()
        )

    @patch("job_discovery.incremental_processor.process_job")
    def test_recovers_expired_job_claim(
        self,
        mock_process_job,
    ):
        job = self.create_job()

        first_claim = claim_pending_jobs(
            limit=1,
            lease_seconds=1,
        )

        self.assertEqual(len(first_claim), 1)

        pending = PendingJobMatch.objects.get(
            job_listing=job,
        )

        pending.claimed_at = (
            pending.claimed_at - timezone.timedelta(minutes=5)
        )
        pending.save(update_fields=["claimed_at"])

        mock_process_job.return_value = {
            "created": 2,
            "updated": 1,
            "became_ineligible": 0,
        }

        result = process_pending_matches()

        self.assertEqual(result["jobs_processed"], 1)

        mock_process_job.assert_called_once_with(
            job.id,
            100,
        )

        self.assertFalse(
            PendingJobMatch.objects.filter(
                job_listing=job,
            ).exists()
        )


    @patch("job_discovery.incremental_processor.process_profile")
    def test_old_worker_cannot_release_new_profile_claim(
        self,
        mock_process_profile,
    ):
        profile = self.create_profile()
        new_token = uuid.uuid4()

        def process_and_reclaim(profile_id, batch_size):
            PendingProfileMatch.objects.filter(
                profile_id=profile_id,
            ).update(
                claim_token=new_token,
                claimed_at=timezone.now(),
            )

            return {
                "created": 1,
                "updated": 0,
                "became_ineligible": 0,
            }

        mock_process_profile.side_effect = process_and_reclaim

        result = process_pending_matches()

        pending = PendingProfileMatch.objects.get(
            profile=profile,
        )

        self.assertEqual(result["profiles_processed"], 1)
        self.assertEqual(pending.claim_token, new_token)
        self.assertIsNotNone(pending.claimed_at)

    @patch("job_discovery.incremental_processor.process_job")
    def test_old_worker_cannot_release_new_job_claim(
        self,
        mock_process_job,
    ):
        job = self.create_job()
        new_token = uuid.uuid4()

        def process_and_reclaim(job_id, batch_size):
            PendingJobMatch.objects.filter(
                job_listing_id=job_id,
            ).update(
                claim_token=new_token,
                claimed_at=timezone.now(),
            )

            return {
                "created": 1,
                "updated": 0,
                "became_ineligible": 0,
            }

        mock_process_job.side_effect = process_and_reclaim

        result = process_pending_matches()

        pending = PendingJobMatch.objects.get(
            job_listing=job,
        )

        self.assertEqual(result["jobs_processed"], 1)
        self.assertEqual(pending.claim_token, new_token)
        self.assertIsNotNone(pending.claimed_at)


    @patch("job_discovery.incremental_processor.process_job")
    def test_keeps_pending_job_if_generation_changes(
        self,
        mock_process_job,
    ):
        job = self.create_job()

        pending = PendingJobMatch.objects.get(
            job_listing=job,
        )

        original_generation = pending.generation

        def process_and_increment(job_id, batch_size):
            PendingJobMatch.objects.filter(
                job_listing_id=job_id,
            ).update(
                generation=original_generation + 1,
            )

            return {
                "created": 1,
                "updated": 0,
                "became_ineligible": 0,
            }

        mock_process_job.side_effect = process_and_increment

        result = process_pending_matches()

        pending.refresh_from_db()

        self.assertEqual(result["jobs_processed"], 1)

        self.assertEqual(
            pending.generation,
            original_generation + 1,
        )

        self.assertIsNone(pending.claimed_at)
        self.assertIsNone(pending.claim_token)
