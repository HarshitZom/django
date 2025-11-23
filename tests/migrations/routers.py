class DefaultOtherRouter:
    def allow_migrate(self, db, app_label, model_name=None, **hints):
        return db in {'default', 'other'}


class TestRouter:
    def allow_migrate(self, db, app_label, model_name=None, **hints):
        """
        The Tribble model should be the only one to appear in the 'other' db.
        """
        # Always allow the django_migrations table to be created
        if app_label == 'migrations' and model_name is None:
            return True
        if model_name == 'tribble':
            return db == 'other'
        elif db != 'default':
            return False
