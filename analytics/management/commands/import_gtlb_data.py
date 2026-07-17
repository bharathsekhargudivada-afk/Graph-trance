from django.conf import settings
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = 'Import all CSV files from GTLB-Data directory'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Re-import even if session already exists',
        )

    def handle(self, *args, **options):
        skip_existing = not options['force']
        data_dir = settings.GTLB_DATA_DIR
        csv_files = sorted(data_dir.glob('*.csv'))
        self.stdout.write(f'Importing {len(csv_files)} files from {data_dir}...')
        sessions = []
        for index, csv_path in enumerate(csv_files, start=1):
            self.stdout.write(f'[{index}/{len(csv_files)}] {csv_path.name}...')
            from analytics.services import import_csv_file
            session = import_csv_file(csv_path, skip_existing=skip_existing)
            sessions.append(session)
            self.stdout.write(f'  -> {session.frame_count} frames')
        total_frames = sum(s.frame_count for s in sessions)
        self.stdout.write(self.style.SUCCESS(
            f'Imported {len(sessions)} sessions, {total_frames} total frames'
        ))
