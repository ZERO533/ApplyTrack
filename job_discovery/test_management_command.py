
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase


class ProcessJobMatchesCommandTests(SimpleTestCase):

    @patch(
        "job_discovery.management.commands.process_job_matches.process_pending_matches"
    )
    def test_command_processes_pending_matches_once(self, mock_processor):
        mock_processor.return_value = {
            "total_processed": 3,
            "profiles_processed": 2,
            "jobs_processed": 1,
            "created": 2,
            "updated": 1,
            "became_ineligible": 0,
        }

        output = StringIO()

        call_command(
            "process_job_matches",
            batch_size=50,
            max_items=20,
            stdout=output,
        )

        mock_processor.assert_called_once_with(
            batch_size=50,
            max_items=20,
        )

        self.assertIn("Processed: 3", output.getvalue())
        self.assertIn("Processing cycle completed.", output.getvalue())

    def test_command_rejects_invalid_batch_size(self):
        with self.assertRaises(CommandError):
            call_command(
                "process_job_matches",
                batch_size=0,
            )
