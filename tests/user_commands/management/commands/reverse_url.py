from django.core.management.base import BaseCommand

from django.urls import reverse





class Command(BaseCommand):

    



    def handle(self, *args, **options):

        return reverse("some_url")

