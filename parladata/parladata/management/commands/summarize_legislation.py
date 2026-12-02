from django.core.management.base import BaseCommand

from parladata.summary import *


class Command(BaseCommand):
    help = "Set summary for legislation"


    def handle(self, *args, **options):
        self.stdout.write("Start summarizing legislation")

        seed()
