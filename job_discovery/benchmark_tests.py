
from time import perf_counter

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase

from profiles.models import JobSearchProfile

from .models import JobListing
from .matching_service import (
    calculate_all_matches,
    save_new_matches,
    update_existing_matches,
    mark_ineligible_matches,
)


class MatchingPerformanceBenchmark(TestCase):

    @classmethod
    def setUpTestData(cls):

        User = get_user_model()

        cls.user = User.objects.create_user(
            username="benchmark_user",
            password="benchmark-password",
        )

        # Create 10 active profiles.
        profiles = [
            JobSearchProfile(
                user=cls.user,
                profile_name=f"Benchmark Profile {number}",
            )
            for number in range(1, 11)
        ]

        JobSearchProfile.objects.bulk_create(profiles)

        # Create 500 active job listings.
        jobs = [
            JobListing(
                title=f"Python Developer {number}",
                company_name=f"Company {number}",
                description="Python Django PostgreSQL developer",
                location="Kolkata",
                job_url=f"https://example.com/jobs/{number}",
                source="benchmark",
            )
            for number in range(1, 501)
        ]

        JobListing.objects.bulk_create(jobs)

    def measure_operation(self, operation_name, operation):

        query_count = 0

        def count_queries(execute, sql, params, many, context):

            nonlocal query_count

            query_count += 1

            return execute(
                sql,
                params,
                many,
                context,
            )

        start_time = perf_counter()

        with connection.execute_wrapper(count_queries):
            result = operation()

        elapsed_time = perf_counter() - start_time

        print(f"\n{operation_name}")
        print(f"Execution time: {elapsed_time:.4f} seconds")
        print(f"Database queries: {query_count}")

        return result

    def test_matching_performance_level_1(self):

        print("\n========== LEVEL 1 BENCHMARK ==========")
        print("Profiles: 10")
        print("Jobs: 500")
        print("Total combinations: 5,000")

        # Step 1: Calculate matches.
        matching_results = self.measure_operation(
            "Calculate all matches",
            calculate_all_matches,
        )

        self.assertEqual(len(matching_results), 5000)

        # Step 2: Create new match records.
        created_count = self.measure_operation(
            "Save new matches",
            lambda: save_new_matches(matching_results),
        )

        self.assertEqual(created_count, 5000)

        # Step 3: Update existing matches.
        updated_count = self.measure_operation(
            "Update existing matches",
            lambda: update_existing_matches(matching_results),
        )

        self.assertEqual(updated_count, 5000)

        # Step 4: Make one profile inactive.
        profile_to_deactivate = JobSearchProfile.objects.first()

        profile_to_deactivate.is_active = False
        profile_to_deactivate.save(update_fields=["is_active"])

        ineligible_count = self.measure_operation(
            "Mark ineligible matches",
            mark_ineligible_matches,
        )

        self.assertEqual(ineligible_count, 500)
