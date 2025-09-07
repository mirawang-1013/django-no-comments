from django.core.management import call_command

from django.test import TestCase, TransactionTestCase



from .models import Book





class MigrationDataPersistenceTestCase(TransactionTestCase):

    



    available_apps = ["migration_test_data_persistence"]

    serialized_rollback = True



    def test_persistence(self):

        self.assertEqual(

            Book.objects.count(),

            1,

        )





class MigrationDataPersistenceClassSetup(TransactionTestCase):

    



    available_apps = ["migration_test_data_persistence"]

    serialized_rollback = True



    @classmethod

    def setUpClass(cls):

                                                                     

        call_command("flush", verbosity=0, interactive=False, allow_cascade=True)

        super().setUpClass()

        cls.book = Book.objects.first()



    def test_data_available_in_class_setup(self):

        self.assertIsInstance(self.book, Book)





class MigrationDataNormalPersistenceTestCase(TestCase):

    



    def test_persistence(self):

        self.assertEqual(

            Book.objects.count(),

            1,

        )

