from django.test import SimpleTestCase, override_settings





@override_settings(ROOT_URLCONF="view_tests.generic_urls")

class URLHandling(SimpleTestCase):

    



    redirect_target = "/%E4%B8%AD%E6%96%87/target/"



    def test_nonascii_redirect(self):

        

        response = self.client.get("/nonascii_redirect/")

        self.assertRedirects(response, self.redirect_target)



    def test_permanent_nonascii_redirect(self):

        

        response = self.client.get("/permanent_nonascii_redirect/")

        self.assertRedirects(response, self.redirect_target, status_code=301)

