"""BoltAPI entrypoint for the Lightning Admin demo project."""

from django_bolt import BoltAPI

api = BoltAPI()
api.mount_django("/")
