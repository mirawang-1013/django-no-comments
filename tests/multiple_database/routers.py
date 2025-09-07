from django.db import DEFAULT_DB_ALIAS





class TestRouter:

    



    def db_for_read(self, model, instance=None, **hints):

        if instance:

            return instance._state.db or "other"

        return "other"



    def db_for_write(self, model, **hints):

        return DEFAULT_DB_ALIAS



    def allow_relation(self, obj1, obj2, **hints):

        return obj1._state.db in ("default", "other") and obj2._state.db in (

            "default",

            "other",

        )



    def allow_migrate(self, db, app_label, **hints):

        return True





class AuthRouter:

    



    def db_for_read(self, model, **hints):

        

        if model._meta.app_label == "auth":

                                                                      

                                                                         

            return "default"

        return None



    def db_for_write(self, model, **hints):

        

        if model._meta.app_label == "auth":

            return "other"

        return None



    def allow_relation(self, obj1, obj2, **hints):

        

        return obj1._meta.app_label == "auth" or obj2._meta.app_label == "auth" or None



    def allow_migrate(self, db, app_label, **hints):

        

        if app_label == "auth":

            return db == "other"

        return None





class WriteRouter:

                                                       

    def db_for_write(self, model, **hints):

        return "writer"

