
import time

from django.core.management.base import BaseCommand, CommandError

from job_discovery.incremental_processor import process_pending_matches


class Command(BaseCommand):
    help = "Process pending profile and job matching tasks."

    def add_arguments(self, parser):
        parser.add_argument(
            "--batch-size",
            type=int,
            default=100,
        )

        parser.add_argument(
            "--max-items",
            type=int,
            default=100,
        )

        parser.add_argument(
            "--loop",
            action="store_true",
            help="Keep processing pending tasks continuously.",
        )

        parser.add_argument(
            "--interval",
            type=int,
            default=5,
            help="Seconds to wait between processing cycles.",
        )

    def handle(self, *args, **options):
        batch_size = options["batch_size"]
        max_items = options["max_items"]
        loop = options["loop"]
        interval = options["interval"]

        if batch_size <= 0 or max_items <= 0 or interval <= 0:
            raise CommandError(
                "Batch size, max items, and interval must be positive."
            )

        self.stdout.write("Job matching worker started.")

        while True:
            result = process_pending_matches(
                batch_size=batch_size,
                max_items=max_items,
            )

            self.stdout.write(
                f"Processed: {result['total_processed']} | "
                f"Profiles: {result['profiles_processed']} | "
                f"Jobs: {result['jobs_processed']} | "
                f"Created: {result['created']} | "
                f"Updated: {result['updated']} | "
                f"Ineligible: {result['became_ineligible']}"
            )

            if not loop:
                break

            time.sleep(interval)

        self.stdout.write(
            self.style.SUCCESS("Processing cycle completed.")
        )
