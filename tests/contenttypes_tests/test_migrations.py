from importlib import import_module



from django.apps import apps

from django.contrib.auth.models import Permission

from django.contrib.contenttypes.models import ContentType

from django.db import DEFAULT_DB_ALIAS, connections

from django.test import TransactionTestCase



remove_content_type_name = import_module(

    "django.contrib.contenttypes.migrations.0002_remove_content_type_name"

)





class MultiDBRemoveContentTypeNameTests(TransactionTestCase):

    databases = {"default", "other"}

    available_apps = ["django.contrib.auth", "django.contrib.contenttypes"]



    def test_add_legacy_name_other_database(self):

                                                                              

                                                                             

                                               

        Permission.objects.all().delete()

        ContentType.objects.all().delete()

                                                                             

                                                                      

        with self.assertRaises(AttributeError):

            with connections["other"].schema_editor() as editor:

                remove_content_type_name.add_legacy_name(apps, editor)

                                                             

        with connections[DEFAULT_DB_ALIAS].schema_editor() as editor:

            remove_content_type_name.add_legacy_name(apps, editor)

