from django.apps import AppConfig


class TeamboardappConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'TeamBoardApp'

    def ready(self):
        import TeamBoardApp.signals
