class DefaultOtherRouter:

    def allow_migrate(self, db, app_label, model_name=None, **hints):

        return db in {"default", "other"}





class TestRouter:

    def allow_migrate(self, db, app_label, model_name=None, **hints):

        

        if model_name == "tribble":

            return db == "other"

        elif db != "default":

            return False

