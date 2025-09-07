



import os

import sys

import unittest



from django.apps import apps

from django.core.management import ManagementUtility

from django.test.utils import captured_stdout





class BashCompletionTests(unittest.TestCase):

    



    def setUp(self):

        self.old_DJANGO_AUTO_COMPLETE = os.environ.get("DJANGO_AUTO_COMPLETE")

        os.environ["DJANGO_AUTO_COMPLETE"] = "1"



    def tearDown(self):

        if self.old_DJANGO_AUTO_COMPLETE:

            os.environ["DJANGO_AUTO_COMPLETE"] = self.old_DJANGO_AUTO_COMPLETE

        else:

            del os.environ["DJANGO_AUTO_COMPLETE"]



    def _user_input(self, input_str):

        

        os.environ["COMP_WORDS"] = input_str

        idx = len(input_str.split(" ")) - 1                          

        comp_cword = idx + 1 if input_str.endswith(" ") else idx

        os.environ["COMP_CWORD"] = str(comp_cword)

        sys.argv = input_str.split()



    def _run_autocomplete(self):

        util = ManagementUtility(argv=sys.argv)

        with captured_stdout() as stdout:

            try:

                util.autocomplete()

            except SystemExit:

                pass

        return stdout.getvalue().strip().split("\n")



    def test_django_admin_py(self):

        

        self._user_input("django-admin sqlmigrate --verb")

        output = self._run_autocomplete()

        self.assertEqual(output, ["--verbosity="])



    def test_manage_py(self):

        

        self._user_input("manage.py sqlmigrate --verb")

        output = self._run_autocomplete()

        self.assertEqual(output, ["--verbosity="])



    def test_custom_command(self):

        

        self._user_input("django-admin test_command --l")

        output = self._run_autocomplete()

        self.assertEqual(output, ["--list"])



    def test_subcommands(self):

        

        self._user_input("django-admin sql")

        output = self._run_autocomplete()

        self.assertEqual(output, ["sqlflush sqlmigrate sqlsequencereset"])



    def test_completed_subcommand(self):

        

        self._user_input("django-admin startproject ")                       

        output = self._run_autocomplete()

        for item in output:

            self.assertTrue(item.startswith("--"))



    def test_help(self):

        

        self._user_input("django-admin help --")

        output = self._run_autocomplete()

        self.assertEqual(output, [""])



    def test_app_completion(self):

        

        self._user_input("django-admin sqlmigrate a")

        output = self._run_autocomplete()

        a_labels = sorted(

            app_config.label

            for app_config in apps.get_app_configs()

            if app_config.label.startswith("a")

        )

        self.assertEqual(output, a_labels)

