from django.apps import AppConfig


class GrapheneTraceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'graphene_trace'
    label = 'graphene_trace_core'

    def ready(self):
        from graphene_trace import sqlite  # noqa: F401
