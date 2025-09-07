from unittest import mock



from django.db import connections

from django.test import TestCase, TransactionTestCase, override_settings

from django.test.testcases import DatabaseOperationForbidden



from .models import Car, Person





class TestSerializedRollbackInhibitsPostMigrate(TransactionTestCase):

    



    available_apps = ["test_utils"]

    serialized_rollback = True



    def setUp(self):

                                                                          

                    

        self.available_apps = None



    def tearDown(self):

        self.available_apps = ["test_utils"]



    @mock.patch("django.test.testcases.call_command")

    def test(self, call_command):

                                                                     

        self._fixture_teardown()

        call_command.assert_called_with(

            "flush",

            interactive=False,

            allow_cascade=False,

            reset_sequences=False,

            inhibit_post_migrate=True,

            database="default",

            verbosity=0,

        )





@override_settings(DEBUG=True)                                                 

class TransactionTestCaseDatabasesTests(TestCase):

    available_apps = []

    databases = {"default", "other"}



    def test_queries_cleared(self):

        

        for alias in self.databases:

            self.assertEqual(

                len(connections[alias].queries_log), 0, "Failed for alias %s" % alias

            )





class DisallowedDatabaseQueriesTests(TransactionTestCase):

    available_apps = ["test_utils"]



    def test_disallowed_database_queries(self):

        message = (

            "Database queries to 'other' are not allowed in this test. "

            "Add 'other' to test_utils.test_transactiontestcase."

            "DisallowedDatabaseQueriesTests.databases to ensure proper test "

            "isolation and silence this failure."

        )

        with self.assertRaisesMessage(DatabaseOperationForbidden, message):

            Car.objects.using("other").get()





class FixtureAvailableInSetUpClassTest(TransactionTestCase):

    available_apps = ["test_utils"]

    fixtures = ["person.json"]



    @classmethod

    def setUpClass(cls):

        super().setUpClass()

        cls.elvis = Person.objects.get(name="Elvis Presley")



    def test_fixture_loaded_during_class_setup(self):

        self.assertIsInstance(self.elvis, Person)

