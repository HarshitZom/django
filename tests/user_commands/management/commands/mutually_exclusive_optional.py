from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        # Non-required mutually exclusive group
        group = parser.add_mutually_exclusive_group(required=False)
        group.add_argument('--list', action='store_const', dest='format', const='list', default='list')
        group.add_argument('--plan', action='store_const', dest='format', const='plan')

    def handle(self, *args, **options):
        self.stdout.write('format=%s' % options['format'])
