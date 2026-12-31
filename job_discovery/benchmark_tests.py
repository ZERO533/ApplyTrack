
from time import perf_counter
import tracemalloc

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

        # Create 100 active profiles.
        profiles = [
            JobSearchProfile(
                user=cls.user,
                profile_name=f"Benchmark Profile {number}",
            )
            for number in range(1, 501)
        ]

        JobSearchProfile.objects.bulk_create(profiles)

        # Create 1,000 active job listings.
        jobs = [
            JobListing(
                title=f"Python Developer {number}",
                company_name=f"Company {number}",
                description="Python Django PostgreSQL developer",
                location="Kolkata",
                job_url=f"https://example.com/jobs/{number}",
                source="benchmark",
            )
            for number in range(1, 1001)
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

        tracemalloc.start()

        start_time = perf_counter()

        with connection.execute_wrapper(count_queries):
            result = operation()

        elapsed_time = perf_counter() - start_time

        current_memory, peak_memory = tracemalloc.get_traced_memory()

        tracemalloc.stop()

        peak_memory_mb = peak_memory / (1024 * 1024)

        print(f"\n{operation_name}")
        print(f"Execution time: {elapsed_time:.4f} seconds")
        print(f"Database queries: {query_count}")
        print(f"Peak Python memory: {peak_memory_mb:.2f} MB")

        return result

    def measure_update_performance(self, matching_results):

        # First measurement: execution time without tracemalloc.
        start_time = perf_counter()

        updated_count = update_existing_matches(matching_results)

        elapsed_time = perf_counter() - start_time

        print("\nUpdate existing matches (without memory tracking)")
        print(f"Execution time: {elapsed_time:.4f} seconds")
        print(f"Updated records: {updated_count}")

        # Second measurement: memory without using its timing.
        tracemalloc.start()

        update_existing_matches(matching_results)

        current_memory, peak_memory = tracemalloc.get_traced_memory()

        tracemalloc.stop()

        peak_memory_mb = peak_memory / (1024 * 1024)

        print("\nUpdate existing matches (memory measurement)")
        print(f"Peak Python memory: {peak_memory_mb:.2f} MB")

        return updated_count



    def test_matching_performance_level_3(self):

        print("\n========== LEVEL 3 BENCHMARK ==========")
        print("Profiles: 500")
        print("Jobs: 1,000")
        print("Total combinations: 500,000")

        # Step 1: Calculate all matches.
        matching_results = self.measure_operation(
            "Calculate all matches",
            calculate_all_matches,
        )

        self.assertEqual(len(matching_results), 500000)

        # Step 2: Create new match records.
        created_count = self.measure_operation(
            "Save new matches",
            lambda: save_new_matches(matching_results),
        )

        self.assertEqual(created_count, 500000)

        # Step 3: Update existing matches.
        updated_count = self.measure_update_performance(
            matching_results
        )

        self.assertEqual(updated_count, 500000)

        # Step 4: Make one profile inactive.
        profile_to_deactivate = JobSearchProfile.objects.first()

        profile_to_deactivate.is_active = False
        profile_to_deactivate.save(update_fields=["is_active"])

        # Step 5: Mark its matches as ineligible.
        ineligible_count = self.measure_operation(
            "Mark ineligible matches",
            mark_ineligible_matches,
        )

        self.assertEqual(ineligible_count, 1000)
