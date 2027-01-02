
from time import perf_counter
import tracemalloc

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase

from profiles.models import JobSearchProfile

from .incremental_processor import process_pending_matches
from .models import (
    JobListing,
    PendingJobMatch,
    PendingProfileMatch,
    ProfileJobMatch,
)


class IncrementalMatchingBenchmark(TestCase):

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()

        cls.user = User.objects.create_user(
            username="incremental_benchmark_user",
            password="benchmark-password",
        )

        profiles = [
            JobSearchProfile(
                user=cls.user,
                profile_name=f"Benchmark Profile {number}",
                required_keyword_match=True,
            )
            for number in range(1, 501)
        ]

        cls.profiles = JobSearchProfile.objects.bulk_create(profiles)

        jobs = [
            JobListing(
                title=f"Python Developer {number}",
                company_name=f"Company {number}",
                description="Python Django PostgreSQL developer",
                location="Kolkata",
                job_url=f"https://example.com/benchmark-jobs/{number}",
                source="INCREMENTAL_BENCHMARK",
            )
            for number in range(1, 1001)
        ]

        cls.jobs = JobListing.objects.bulk_create(jobs)

    def measure_operation(self, operation_name, operation):
        query_count = 0

        def count_queries(execute, sql, params, many, context):
            nonlocal query_count
            query_count += 1
            return execute(sql, params, many, context)

        tracemalloc.start()
        start_time = perf_counter()

        try:
            with connection.execute_wrapper(count_queries):
                result = operation()

            elapsed_time = perf_counter() - start_time
            _, peak_memory = tracemalloc.get_traced_memory()

        finally:
            tracemalloc.stop()

        peak_memory_mb = peak_memory / (1024 * 1024)

        print(f"\n{operation_name}")
        print(f"Execution time: {elapsed_time:.2f} seconds")
        print(f"Database queries: {query_count}")
        print(f"Peak Python memory: {peak_memory_mb:.2f} MB")

        return result

    def test_one_profile_against_1000_jobs(self):
        profile = self.profiles[0]

        PendingProfileMatch.objects.create(profile=profile)

        result = self.measure_operation(
            "One profile against 1000 jobs",
            lambda: process_pending_matches(
                batch_size=100,
                max_items=1,
            ),
        )

        self.assertEqual(result["profiles_processed"], 1)
        self.assertEqual(result["jobs_processed"], 0)
        self.assertEqual(result["total_processed"], 1)

        self.assertEqual(
            ProfileJobMatch.objects.filter(profile=profile).count(),
            1000,
        )

    def test_one_job_against_500_profiles(self):
        job = self.jobs[0]

        PendingJobMatch.objects.create(job_listing=job)

        result = self.measure_operation(
            "One job against 500 profiles",
            lambda: process_pending_matches(
                batch_size=100,
                max_items=1,
            ),
        )

        self.assertEqual(result["profiles_processed"], 0)
        self.assertEqual(result["jobs_processed"], 1)
        self.assertEqual(result["total_processed"], 1)

        self.assertEqual(
            ProfileJobMatch.objects.filter(job_listing=job).count(),
            500,
        )
