



import os

from urllib.request import urlopen



from django.contrib.staticfiles.testing import StaticLiveServerTestCase

from django.core.exceptions import ImproperlyConfigured

from django.test import modify_settings, override_settings



TEST_ROOT = os.path.dirname(__file__)

TEST_SETTINGS = {

    "MEDIA_URL": "media/",

    "STATIC_URL": "static/",

    "MEDIA_ROOT": os.path.join(TEST_ROOT, "project", "site_media", "media"),

    "STATIC_ROOT": os.path.join(TEST_ROOT, "project", "site_media", "static"),

}





class LiveServerBase(StaticLiveServerTestCase):

    available_apps = []



    @classmethod

    def setUpClass(cls):

        cls.enterClassContext(override_settings(**TEST_SETTINGS))

        super().setUpClass()





class StaticLiveServerChecks(LiveServerBase):

    @classmethod

    def setUpClass(cls):

                                                                         

                                              

        old_STATIC_URL = TEST_SETTINGS["STATIC_URL"]

        TEST_SETTINGS["STATIC_URL"] = None

        try:

            cls.raises_exception()

        finally:

            TEST_SETTINGS["STATIC_URL"] = old_STATIC_URL



    @classmethod

    def tearDownClass(cls):

                                                               

        pass



    @classmethod

    def raises_exception(cls):

        try:

            super().setUpClass()

        except ImproperlyConfigured:

                                                                            

                                                                       

            pass

        else:

            raise Exception("setUpClass() should have raised an exception.")



    def test_test_test(self):

                                                                         

                                                                         

        pass





class StaticLiveServerView(LiveServerBase):

    def urlopen(self, url):

        return urlopen(self.live_server_url + url)



                                                                           

    @modify_settings(INSTALLED_APPS={"append": "staticfiles_tests.apps.test"})

    def test_collectstatic_emulation(self):

        

        with self.urlopen("/static/test/file.txt") as f:

            self.assertEqual(f.read().rstrip(b"\r\n"), b"In static directory.")

