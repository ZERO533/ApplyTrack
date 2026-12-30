
from django.test import TestCase
from django.db import IntegrityError, transaction
from .services import (validate_job_data,normalize_job_data,prepare_job_data,import_job,JobImportError)
from .models import JobListing, ProfileJobMatch
from .matching import match_keywords,match_job_titles,match_locations,match_career_fields,calculate_job_match
from profiles.models import JobSearchProfile, ProfileKeyword ,Skill , ProfileJobTitle, ProfileLocation,ProfileCareerField
from django.contrib.auth import get_user_model
from .matching_service import (
    get_active_profiles,
    get_active_jobs,
    calculate_all_matches,
    save_new_matches,
    update_existing_matches,
    mark_ineligible_matches,
    run_matching,
)


class JobListingTests(TestCase):

    def test_duplicate_job_from_same_source_is_rejected(self):

        JobListing.objects.create(
            title="Python Developer Intern",
            company_name="ABC Technologies",
            job_url="https://example.com/job/123",
            source="API_A",
            external_id="123"
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                JobListing.objects.create(
                    title="Python Developer Intern",
                    company_name="ABC Technologies",
                    job_url="https://example.com/job/123",
                    source="API_A",
                    external_id="123"
                )

    def test_same_external_id_from_different_sources_is_allowed(self):

        JobListing.objects.create(
            title="Python Developer",
            company_name="Company A",
            job_url="https://example.com/job/1",
            source="API_A",
            external_id="123"
        )

        JobListing.objects.create(
            title="Python Developer",
            company_name="Company B",
            job_url="https://example.com/job/2",
            source="API_B",
            external_id="123"
        )

        self.assertEqual(JobListing.objects.count(), 2)

    def test_jobs_without_external_id_are_allowed(self):

        JobListing.objects.create(
            title="Django Developer",
            company_name="Company A",
            job_url="https://example.com/job/1",
            source="API_A"
        )

        JobListing.objects.create(
            title="Django Developer",
            company_name="Company B",
            job_url="https://example.com/job/2",
            source="API_A"
        )

        self.assertEqual(JobListing.objects.count(), 2)

    def test_jobs_with_empty_external_id_are_allowed(self):

        JobListing.objects.create(
            title="Python Developer",
            company_name="Company A",
            job_url="https://example.com/job/1",
            source="API_A",
            external_id=""
        )

        JobListing.objects.create(
            title="Python Developer",
            company_name="Company B",
            job_url="https://example.com/job/2",
            source="API_A",
            external_id=""
        )

        self.assertEqual(JobListing.objects.count(), 2)

    def test_job_is_active_by_default(self):

        job = JobListing.objects.create(
            title="Django Developer",
            company_name="Company A",
            job_url="https://example.com/job/1",
            source="API_A"
        )

        self.assertTrue(job.is_active)

    def test_discovered_at_is_set_automatically(self):

        job = JobListing.objects.create(
            title="Python Developer",
            company_name="Company A",
            job_url="https://example.com/job/1",
            source="API_A"
        )

        self.assertIsNotNone(job.discovered_at)

    def test_optional_fields_can_be_empty(self):

        job = JobListing.objects.create(
            title="Python Developer",
            company_name="Company A",
            job_url="https://example.com/job/1",
            source="API_A"
        )

        self.assertEqual(job.description, "")
        self.assertEqual(job.location, "")
        self.assertIsNone(job.posted_at)
        self.assertIsNone(job.expires_at)

    def test_job_string_representation(self):

        job = JobListing.objects.create(
            title="Django Developer",
            company_name="ABC Technologies",
            job_url="https://example.com/job/1",
            source="API_A"
        )

        self.assertEqual(
            str(job),
            "Django Developer - ABC Technologies"
        )

    def test_expired_job_can_be_marked_inactive(self):

        job = JobListing.objects.create(
            title="Python Developer",
            company_name="Company A",
            job_url="https://example.com/job/1",
            source="API_A"
        )

        job.is_active = False
        job.save()

        job.refresh_from_db()

        self.assertFalse(job.is_active)
        self.assertEqual(JobListing.objects.count(), 1)

class JobImportValidationTests(TestCase):

    def test_valid_job_data_is_accepted(self):

        job_data = {
            "title": "Python Developer Intern",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
        }

        self.assertTrue(validate_job_data(job_data))

    def test_missing_title_is_rejected(self):

        job_data = {
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
        }

        with self.assertRaises(JobImportError):
            validate_job_data(job_data)

    def test_empty_company_name_is_rejected(self):

        job_data = {
            "title": "Python Developer",
            "company_name": " ",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
        }

        with self.assertRaises(JobImportError):
            validate_job_data(job_data)

    def test_invalid_url_is_rejected(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "not-a-valid-url",
            "source": "API_A",
        }

        with self.assertRaises(JobImportError):
            validate_job_data(job_data)

    def test_non_dictionary_data_is_rejected(self):

        with self.assertRaises(JobImportError):
            validate_job_data("Python Developer")

    def test_long_company_name_is_rejected(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "A" * 256,
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
        }

        with self.assertRaises(JobImportError):
            validate_job_data(job_data)

    def test_long_job_title_is_rejected(self):

        job_data = {
            "title": "A" * 256,
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
        }

        with self.assertRaises(JobImportError):
            validate_job_data(job_data)

    def test_numeric_location_is_rejected(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
            "location": 12345,
        }

        with self.assertRaises(JobImportError):
            validate_job_data(job_data)

    def test_long_external_id_is_rejected(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
            "external_id": "A" * 256,
        }

        with self.assertRaises(JobImportError):
            validate_job_data(job_data)

    def test_long_description_is_allowed(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
            "description": "A" * 5000,
        }

        self.assertTrue(validate_job_data(job_data))



class JobDataNormalizationTests(TestCase):

    def test_unnecessary_spaces_are_removed(self):

        job_data = {
            "title": " Python Developer ",
            "company_name": " ABC Technologies ",
            "job_url": " https://example.com/jobs/123 ",
            "source": " API_A ",
            "location": " Kolkata ",
            "external_id": " 123 ",
        }

        result = normalize_job_data(job_data)

        self.assertEqual(result["title"], "Python Developer")
        self.assertEqual(result["company_name"], "ABC Technologies")
        self.assertEqual(result["source"], "API_A")
        self.assertEqual(result["location"], "Kolkata")
        self.assertEqual(result["external_id"], "123")

    def test_original_dictionary_is_not_modified(self):

        job_data = {
            "title": " Python Developer ",
            "company_name": " ABC Technologies ",
            "job_url": " https://example.com/jobs/123 ",
            "source": " API_A ",
        }

        normalize_job_data(job_data)

        self.assertEqual(job_data["title"], " Python Developer ")
        self.assertEqual(job_data["source"], " API_A ")

    def test_optional_none_values_are_preserved(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
            "external_id": None,
        }

        result = normalize_job_data(job_data)

        self.assertIsNone(result["external_id"])


class JobDataPreparationTests(TestCase):

    def test_valid_data_is_normalized_and_returned(self):

        job_data = {
            "title": " Python Developer ",
            "company_name": " ABC Technologies ",
            "job_url": " https://example.com/jobs/123 ",
            "source": " API_A ",
            "location": " Kolkata ",
            "external_id": " 123 ",
        }

        result = prepare_job_data(job_data)

        self.assertEqual(result["title"], "Python Developer")
        self.assertEqual(result["company_name"], "ABC Technologies")
        self.assertEqual(result["source"], "API_A")
        self.assertEqual(result["location"], "Kolkata")
        self.assertEqual(result["external_id"], "123")

    def test_invalid_data_is_rejected_after_normalization(self):

        job_data = {
            "title": "   ",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
        }

        with self.assertRaises(JobImportError):
            prepare_job_data(job_data)

    def test_original_data_remains_unchanged(self):

        job_data = {
            "title": " Python Developer ",
            "company_name": " ABC Technologies ",
            "job_url": " https://example.com/jobs/123 ",
            "source": " API_A ",
        }

        prepare_job_data(job_data)

        self.assertEqual(job_data["title"], " Python Developer ")
        self.assertEqual(job_data["source"], " API_A ")


class JobImportTests(TestCase):

    def test_import_creates_new_job(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "description": "Looking for a Python developer.",
            "location": "Kolkata",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
            "external_id": "123",
        }

        job = import_job(job_data)

        self.assertEqual(JobListing.objects.count(), 1)
        self.assertEqual(job.title, "Python Developer")
        self.assertEqual(job.company_name, "ABC Technologies")
        self.assertEqual(job.source, "API_A")
        self.assertEqual(job.external_id, "123")

    def test_import_updates_existing_job(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
            "external_id": "123",
        }

        import_job(job_data)

        updated_data = job_data.copy()
        updated_data["title"] = "Senior Python Developer"

        job = import_job(updated_data)

        self.assertEqual(JobListing.objects.count(), 1)
        self.assertEqual(job.title, "Senior Python Developer")

    def test_import_updates_job_without_external_id(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/456",
            "source": "API_A",
        }

        import_job(job_data)

        updated_data = job_data.copy()
        updated_data["title"] = "Django Developer"

        job = import_job(updated_data)

        self.assertEqual(JobListing.objects.count(), 1)
        self.assertEqual(job.title, "Django Developer")



    def test_invalid_job_data_is_not_saved(self):

        job_data = {
            "title": "",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
        }

        with self.assertRaises(JobImportError):
            import_job(job_data)

        self.assertEqual(JobListing.objects.count(), 0)




    # Test 5: Same external ID from different sources
    def test_same_external_id_from_different_sources_creates_separate_jobs(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
            "external_id": "123",
        }

        import_job(job_data)

        second_job_data = job_data.copy()
        second_job_data["source"] = "API_B"
        second_job_data["job_url"] = "https://example.org/jobs/123"

        import_job(second_job_data)

        self.assertEqual(JobListing.objects.count(), 2)


    # Test 6: Same URL from different sources
    def test_same_url_from_different_sources_creates_separate_jobs(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
        }

        import_job(job_data)

        second_job_data = job_data.copy()
        second_job_data["source"] = "API_B"

        import_job(second_job_data)

        self.assertEqual(JobListing.objects.count(), 2)


    # Test 7: Missing optional fields
    def test_import_succeeds_with_missing_optional_fields(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
        }

        job = import_job(job_data)

        self.assertEqual(JobListing.objects.count(), 1)
        self.assertEqual(job.title, "Python Developer")
        self.assertEqual(job.external_id, None)


    # Test 8: Re-importing unchanged job
    def test_reimporting_unchanged_job_does_not_create_duplicate(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
            "external_id": "123",
        }

        first_job = import_job(job_data)
        second_job = import_job(job_data)

        self.assertEqual(JobListing.objects.count(), 1)
        self.assertEqual(first_job.pk, second_job.pk)


    # Test 9: Update company name and location
    def test_import_updates_company_and_location(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "location": "Kolkata",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
            "external_id": "123",
        }

        import_job(job_data)

        updated_data = job_data.copy()
        updated_data["company_name"] = "XYZ Technologies"
        updated_data["location"] = "Bengaluru"

        job = import_job(updated_data)

        self.assertEqual(JobListing.objects.count(), 1)
        self.assertEqual(job.company_name, "XYZ Technologies")
        self.assertEqual(job.location, "Bengaluru")


    # Test 10: Explicit None external ID
    def test_import_with_none_external_id(self):

        job_data = {
            "title": "Python Developer",
            "company_name": "ABC Technologies",
            "job_url": "https://example.com/jobs/123",
            "source": "API_A",
            "external_id": None,
        }

        job = import_job(job_data)

        self.assertEqual(JobListing.objects.count(), 1)
        self.assertIsNone(job.external_id)


class KeywordMatchingTests(TestCase):

    def setUp(self):

        User = get_user_model()

        self.user = User.objects.create_user(
            username="testuser",
            password="testpassword123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Python Developer",
        )

    def test_required_keyword_matches(self):

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Python",
            keyword_type="REQUIRED",
        )

        result = match_keywords(
            self.profile,
            "We are looking for a Python developer.",
        )

        self.assertTrue(result["matched"])
        self.assertIn("Required keyword matched: Python", result["reasons"])

    def test_missing_required_keyword_rejects_job(self):

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Python",
            keyword_type="REQUIRED",
        )

        result = match_keywords(
            self.profile,
            "We are looking for a Java developer.",
        )

        self.assertFalse(result["matched"])
        self.assertEqual(result["score"], 0)

    def test_excluded_keyword_rejects_job(self):

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Senior",
            keyword_type="EXCLUDED",
        )

        result = match_keywords(
            self.profile,
            "Senior Python Developer required.",
        )

        self.assertFalse(result["matched"])

    def test_preferred_keyword_adds_score(self):

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Django",
            keyword_type="PREFERRED",
        )

        result = match_keywords(
            self.profile,
            "Python and Django developer required.",
        )

        self.assertTrue(result["matched"])
        self.assertEqual(result["score"], 30)
    def test_all_required_keywords_must_match(self):

        self.profile.required_keyword_match = "ALL"
        self.profile.save()

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Python",
            keyword_type="REQUIRED",
        )

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Django",
            keyword_type="REQUIRED",
        )

        result = match_keywords(
            self.profile,
            "Python developer required.",
        )

        self.assertFalse(result["matched"])

    def test_any_required_keyword_can_match(self):

        self.profile.required_keyword_match = "ANY"
        self.profile.save()

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Python",
            keyword_type="REQUIRED",
        )

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Django",
            keyword_type="REQUIRED",
        )

        result = match_keywords(
            self.profile,
            "Python developer required.",
        )

        self.assertTrue(result["matched"])

    def test_required_and_preferred_keywords_have_separate_scores(self):

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Python",
            keyword_type="REQUIRED",
        )

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Django",
            keyword_type="PREFERRED",
        )

        result = match_keywords(
            self.profile,
            "Python developer required.",
        )

        self.assertTrue(result["matched"])
        self.assertEqual(result["score"], 20)

    def test_any_required_keyword_gets_proportional_score(self):

        self.profile.required_keyword_match = "ANY"
        self.profile.save()

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Python",
            keyword_type="REQUIRED",
        )

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Django",
            keyword_type="REQUIRED",
        )

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="PostgreSQL",
            keyword_type="PREFERRED",
        )

        result = match_keywords(
            self.profile,
            "Python developer required.",
        )

        self.assertTrue(result["matched"])
        self.assertEqual(result["score"], 10)




class SkillMatchingTests(TestCase):

    def setUp(self):

        User = get_user_model()

        self.user = User.objects.create_user(
            username="skilluser",
            password="testpassword123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Backend Developer",
        )

        Skill.objects.create(
            user=self.user,
            name="Python",
        )

        Skill.objects.create(
            user=self.user,
            name="Django",
        )

        self.profile.skills.set(
            Skill.objects.filter(user=self.user)
        )

    def test_matching_skills_are_detected(self):

        from .matching import match_skills

        result = match_skills(
            self.profile,
            "Python and Django developer required.",
        )

        self.assertEqual(
            result["matched_skills"],
            ["Python", "Django"],
        )

        self.assertEqual(result["score"], 30)

    def test_unmatched_skills_are_not_counted(self):

        from .matching import match_skills

        result = match_skills(
            self.profile,
            "Java developer required.",
        )

        self.assertEqual(result["matched_skills"], [])
        self.assertEqual(result["score"], 0)


class JobTitleMatchingTests(TestCase):

    def setUp(self):

        User = get_user_model()

        self.user = User.objects.create_user(
            username="titleuser",
            password="testpassword123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Python Developer",
        )

    def test_matching_job_title_is_detected(self):

        ProfileJobTitle.objects.create(
            profile=self.profile,
            title="Python Developer",
        )

        result = match_job_titles(
            self.profile,
            "Python Developer",
        )

        self.assertTrue(result["matched"])
        self.assertEqual(result["score"], 20)
        self.assertIn("Python Developer", result["matched_titles"])

    def test_non_matching_job_title_does_not_reject_job(self):

        result = match_job_titles(
            self.profile,
            "Frontend Developer",
        )

        self.assertTrue(result["matched"])
        self.assertEqual(result["score"], 0)
        self.assertEqual(result["reasons"], [])

    def test_empty_target_titles_do_not_reject_job(self):

        result = match_job_titles(
            self.profile,
            "Java Developer",
        )

        self.assertTrue(result["matched"])
        self.assertEqual(result["score"], 0)


class LocationMatchingTests(TestCase):

    def setUp(self):

        User = get_user_model()

        self.user = User.objects.create_user(
            username="locationuser",
            password="testpassword123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Backend Developer",
        )

    def test_matching_city_and_country(self):

        ProfileLocation.objects.create(
            profile=self.profile,
            city="Kolkata",
            country="India",
        )

        result = match_locations(
            self.profile,
            "Kolkata, India",
        )

        self.assertTrue(result["matched"])
        self.assertEqual(result["score"], 10)

    def test_non_matching_location_is_rejected(self):

        ProfileLocation.objects.create(
            profile=self.profile,
            city="Kolkata",
            country="India",
        )

        result = match_locations(
            self.profile,
            "London, United Kingdom",
        )

        self.assertFalse(result["matched"])

    def test_empty_location_preferences_accept_job(self):

        result = match_locations(
            self.profile,
            "London, United Kingdom",
        )

        self.assertTrue(result["matched"])

    def test_missing_job_location_does_not_reject_job(self):

        ProfileLocation.objects.create(
            profile=self.profile,
            city="Kolkata",
            country="India",
        )

        result = match_locations(
            self.profile,
            "",
        )

        self.assertTrue(result["matched"])

    def test_remote_preference_matches_remote_job(self):

        ProfileLocation.objects.create(
            profile=self.profile,
            city="",
            country="India",
            is_remote=True,
        )

        result = match_locations(
            self.profile,
            "Remote, India",
        )

        self.assertTrue(result["matched"])
        self.assertEqual(result["score"], 10)

    def test_international_remote_accepts_other_country(self):

        ProfileLocation.objects.create(
            profile=self.profile,
            city="",
            country="India",
            is_remote=True,
            is_international=True,
        )

        result = match_locations(
            self.profile,
            "Remote, United States",
        )

        self.assertTrue(result["matched"])




class CareerFieldMatchingTests(TestCase):

    def setUp(self):

        User = get_user_model()

        self.user = User.objects.create_user(
            username="careeruser",
            password="testpassword123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Backend Developer",
        )

    def test_matching_career_field_is_detected(self):

        ProfileCareerField.objects.create(
            profile=self.profile,
            field_name="Backend Development",
        )

        result = match_career_fields(
            self.profile,
            "We need a Backend Development engineer.",
        )

        self.assertTrue(result["matched"])
        self.assertEqual(result["score"], 10)
        self.assertIn(
            "Backend Development",
            result["matched_fields"],
        )

    def test_non_matching_career_field_does_not_reject_job(self):

        ProfileCareerField.objects.create(
            profile=self.profile,
            field_name="Backend Development",
        )

        result = match_career_fields(
            self.profile,
            "We need a Graphic Designer.",
        )

        self.assertTrue(result["matched"])
        self.assertEqual(result["score"], 0)

    def test_empty_career_fields_do_not_reject_job(self):

        result = match_career_fields(
            self.profile,
            "We need a Graphic Designer.",
        )

        self.assertTrue(result["matched"])
        self.assertEqual(result["score"], 0)


class CalculateJobMatchTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            username="calculateuser",
            password="testpassword123",
        )

        self.profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Python Developer",
        )

        self.job = JobListing.objects.create(
            title="Python Developer Intern",
            company_name="ABC Technologies",
            description="",
            location="",
            job_url="https://example.com/calculate-job/1",
            source="TEST",
        )

    def test_no_preferences_returns_zero_score(self):

        result = calculate_job_match(
            self.profile,
            self.job,
        )

        self.assertTrue(result["matched"])
        self.assertEqual(result["score"], 0)

    def test_all_matching_preferences_return_100(self):

        # Add skills.
        python_skill = Skill.objects.create(
            user=self.user,
            name="Python",
        )
        self.profile.skills.add(python_skill)

        # Add keywords.
        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Django",
            keyword_type="REQUIRED",
        )

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="REST API",
            keyword_type="PREFERRED",
        )

        # Add target job title.
        ProfileJobTitle.objects.create(
            profile=self.profile,
            title="Python Developer",
        )

        # Add location.
        ProfileLocation.objects.create(
            profile=self.profile,
            city="Durgapur",
            country="India",
        )

        # Add career field.
        ProfileCareerField.objects.create(
            profile=self.profile,
            field_name="Software Development",
        )

        # Update job information.
        self.job.description = (
            "Python Django REST API Software Development"
        )
        self.job.location = "Durgapur, India"
        self.job.save()

        result = calculate_job_match(
            self.profile,
            self.job,
        )

        self.assertTrue(result["matched"])
        self.assertEqual(result["score"], 100)

    def test_missing_required_keyword_rejects_job(self):

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Django",
            keyword_type="REQUIRED",
        )

        self.job.description = "Python backend programming"
        self.job.save()

        result = calculate_job_match(
            self.profile,
            self.job,
        )

        self.assertFalse(result["matched"])
        self.assertEqual(result["score"], 0)

    def test_excluded_keyword_rejects_job(self):

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Recruitment agency",
            keyword_type="EXCLUDED",
        )

        self.job.description = (
            "Python Developer role through a Recruitment agency"
        )
        self.job.save()

        result = calculate_job_match(
            self.profile,
            self.job,
        )

        self.assertFalse(result["matched"])
        self.assertEqual(result["score"], 0)

    def test_location_mismatch_rejects_job(self):

        ProfileLocation.objects.create(
            profile=self.profile,
            city="Durgapur",
            country="India",
        )

        self.job.location = "London, United Kingdom"
        self.job.save()

        result = calculate_job_match(
            self.profile,
            self.job,
        )

        self.assertFalse(result["matched"])
        self.assertEqual(result["score"], 0)

    def test_missing_description_does_not_reject_job(self):

        Skill.objects.create(
            user=self.user,
            name="Python",
        )

        ProfileKeyword.objects.create(
            profile=self.profile,
            keyword="Django",
            keyword_type="REQUIRED",
        )

        ProfileCareerField.objects.create(
            profile=self.profile,
            field_name="Software Development",
        )

        ProfileJobTitle.objects.create(
            profile=self.profile,
            title="Python Developer",
        )

        self.job.description = ""
        self.job.title = "Python Developer Intern"
        self.job.save()

        result = calculate_job_match(
            self.profile,
            self.job,
        )

        self.assertTrue(result["matched"])
        self.assertEqual(result["score"], 100)




class MatchingServiceQueryTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user(
            username="serviceuser",
            password="testpassword123",
        )

        self.active_profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Python Developer",
            is_active=True,
        )

        self.inactive_profile = JobSearchProfile.objects.create(
            user=self.user,
            profile_name="Django Developer",
            is_active=False,
        )

        self.active_job = JobListing.objects.create(
            title="Python Developer",
            company_name="ABC Technologies",
            job_url="https://example.com/active-job/",
            source="TEST",
            is_active=True,
        )

        self.inactive_job = JobListing.objects.create(
            title="Django Developer",
            company_name="XYZ Technologies",
            job_url="https://example.com/inactive-job/",
            source="TEST",
            is_active=False,
        )

    def test_only_active_profiles_are_returned(self):

        profiles = get_active_profiles()

        self.assertIn(self.active_profile, profiles)
        self.assertNotIn(self.inactive_profile, profiles)

    def test_only_active_jobs_are_returned(self):

        jobs = get_active_jobs()

        self.assertIn(self.active_job, jobs)
        self.assertNotIn(self.inactive_job, jobs)


    def test_calculate_all_matches_returns_matching_jobs(self):

        self.active_profile.job_titles.create(
            title="Python Developer"
        )

        results = calculate_all_matches()

        self.assertEqual(len(results), 1)
        self.assertEqual(
            results[0]["profile"],
            self.active_profile,
        )
        self.assertEqual(
            results[0]["job"],
            self.active_job,
        )


    def test_inactive_profiles_and_jobs_are_not_matched(self):

        self.active_profile.job_titles.create(
            title="Python Developer"
        )

        self.inactive_profile.job_titles.create(
            title="Django Developer"
        )

        results = calculate_all_matches()

        for result in results:
            self.assertTrue(result["profile"].is_active)
            self.assertTrue(result["job"].is_active)


    def test_new_matches_are_saved_to_database(self):

        self.active_profile.job_titles.create(
            title="Python Developer"
        )

        results = calculate_all_matches()

        created_count = save_new_matches(results)

        self.assertEqual(created_count, 1)

        match = ProfileJobMatch.objects.get(
            profile=self.active_profile,
            job_listing=self.active_job,
        )

        self.assertEqual(match.status, "NEW")
        self.assertEqual(match.match_score, 100)


    def test_existing_matches_are_not_duplicated(self):

        self.active_profile.job_titles.create(
            title="Python Developer"
        )

        results = calculate_all_matches()

        first_count = save_new_matches(results)
        second_count = save_new_matches(results)

        self.assertEqual(first_count, 1)
        self.assertEqual(second_count, 0)

        self.assertEqual(
            ProfileJobMatch.objects.filter(
                profile=self.active_profile,
                job_listing=self.active_job,
            ).count(),
            1,
        )

    def test_existing_match_score_is_updated(self):

        existing_match = ProfileJobMatch.objects.create(
            profile=self.active_profile,
            job_listing=self.active_job,
            match_score=40,
            match_reasons=["Old reason"],
            status="NEW",
        )

        results = [{
            "profile": self.active_profile,
            "job": self.active_job,
            "score": 90,
            "reasons": ["Python skill matched"],
        }]

        updated_count = update_existing_matches(results)

        existing_match.refresh_from_db()

        self.assertEqual(updated_count, 1)
        self.assertEqual(existing_match.match_score, 90)
        self.assertEqual(
            existing_match.match_reasons,
            ["Python skill matched"],
        )


    def test_updating_match_preserves_user_status(self):

        existing_match = ProfileJobMatch.objects.create(
            profile=self.active_profile,
            job_listing=self.active_job,
            match_score=40,
            match_reasons=["Old reason"],
            status="SAVED",
        )

        results = [{
            "profile": self.active_profile,
            "job": self.active_job,
            "score": 85,
            "reasons": ["Python matched"],
        }]

        update_existing_matches(results)

        existing_match.refresh_from_db()

        self.assertEqual(existing_match.match_score, 85)
        self.assertEqual(existing_match.status, "SAVED")

    def test_rejected_existing_match_becomes_ineligible(self):

        existing_match = ProfileJobMatch.objects.create(
            profile=self.active_profile,
            job_listing=self.active_job,
            match_score=85,
            match_reasons=["Python matched"],
            status="SAVED",
        )

        ProfileKeyword.objects.create(
            profile=self.active_profile,
            keyword="Django",
            keyword_type="REQUIRED",
        )

        self.active_job.description = "Python backend programming"
        self.active_job.save()

        updated_count = mark_ineligible_matches()

        existing_match.refresh_from_db()

        self.assertEqual(updated_count, 1)
        self.assertFalse(existing_match.is_eligible)
        self.assertEqual(existing_match.status, "SAVED")
        self.assertEqual(existing_match.match_score, 85)


    def test_previously_ineligible_match_becomes_eligible_again(self):

        existing_match = ProfileJobMatch.objects.create(
            profile=self.active_profile,
            job_listing=self.active_job,
            match_score=40,
            match_reasons=["Old reason"],
            status="SAVED",
            is_eligible=False,
        )

        results = [{
            "profile": self.active_profile,
            "job": self.active_job,
            "score": 90,
            "reasons": ["Python matched"],
        }]

        update_existing_matches(results)

        existing_match.refresh_from_db()

        self.assertTrue(existing_match.is_eligible)
        self.assertEqual(existing_match.match_score, 90)
        self.assertEqual(existing_match.status, "SAVED")

    def test_run_matching_creates_new_match(self):

        self.active_profile.job_titles.create(
            title="Python Developer"
        )

        result = run_matching()

        self.assertEqual(result["total_matches"], 1)
        self.assertEqual(result["created"], 1)
        self.assertEqual(result["updated"], 0)

        match = ProfileJobMatch.objects.get(
            profile=self.active_profile,
            job_listing=self.active_job,
        )

        self.assertEqual(match.status, "NEW")
        self.assertTrue(match.is_eligible)

    def test_inactive_profile_matches_become_ineligible(self):

        match = ProfileJobMatch.objects.create(
            profile=self.active_profile,
            job_listing=self.active_job,
            match_score=85,
            status="SAVED",
        )

        self.active_profile.is_active = False
        self.active_profile.save()

        updated_count = mark_ineligible_matches()

        match.refresh_from_db()

        self.assertEqual(updated_count, 1)
        self.assertFalse(match.is_eligible)
        self.assertEqual(match.status, "SAVED")


    def test_inactive_job_matches_become_ineligible(self):

        match = ProfileJobMatch.objects.create(
            profile=self.active_profile,
            job_listing=self.active_job,
            match_score=85,
            status="SAVED",
        )

        self.active_job.is_active = False
        self.active_job.save()

        updated_count = mark_ineligible_matches()

        match.refresh_from_db()

        self.assertEqual(updated_count, 1)
        self.assertFalse(match.is_eligible)
        self.assertEqual(match.status, "SAVED")


    def test_repeated_matching_runs_do_not_create_duplicates(self):

        self.active_profile.job_titles.create(
            title="Python Developer"
        )

        first_result = run_matching()
        second_result = run_matching()

        self.assertEqual(first_result["created"], 1)
        self.assertEqual(second_result["created"], 0)

        self.assertEqual(
            ProfileJobMatch.objects.filter(
                profile=self.active_profile,
                job_listing=self.active_job,
            ).count(),
            1,
        )


    def test_repeated_matching_runs_preserve_saved_status(self):

        self.active_profile.job_titles.create(
            title="Python Developer"
        )

        match = ProfileJobMatch.objects.create(
            profile=self.active_profile,
            job_listing=self.active_job,
            match_score=50,
            match_reasons=["Old reason"],
            status="SAVED",
        )

        run_matching()
        run_matching()

        match.refresh_from_db()

        self.assertEqual(match.status, "SAVED")
        self.assertTrue(match.is_eligible)
        self.assertEqual(match.match_score, 100)