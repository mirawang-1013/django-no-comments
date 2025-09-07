from django.contrib.admin.tests import AdminSeleniumTestCase

from django.contrib.auth.models import User

from django.test import override_settings

from django.urls import reverse



from .models import CamelCaseModel





@override_settings(ROOT_URLCONF="admin_views.urls")

class SeleniumTests(AdminSeleniumTestCase):

    available_apps = ["admin_views"] + AdminSeleniumTestCase.available_apps



    def setUp(self):

        self.superuser = User.objects.create_superuser(

            username="super", password="secret", email="super@example.com"

        )

        self.admin_login(

            username="super", password="secret", login_url=reverse("admin:index")

        )



    def test_related_object_link_images_attributes(self):

        from selenium.webdriver.common.by import By



        album_add_url = reverse("admin:admin_views_album_add")

        self.selenium.get(self.live_server_url + album_add_url)



        tests = [

            "add_id_owner",

            "change_id_owner",

            "delete_id_owner",

            "view_id_owner",

        ]

        for link_id in tests:

            with self.subTest(link_id):

                link_image = self.selenium.find_element(

                    By.XPATH, f'//*[@id="{link_id}"]/img'

                )

                self.assertEqual(link_image.get_attribute("alt"), "")

                self.assertEqual(link_image.get_attribute("width"), "24")

                self.assertEqual(link_image.get_attribute("height"), "24")



    def test_related_object_lookup_link_initial_state(self):

        from selenium.webdriver.common.by import By



        album_add_url = reverse("admin:admin_views_album_add")

        self.selenium.get(self.live_server_url + album_add_url)



        tests = [

            "change_id_owner",

            "delete_id_owner",

            "view_id_owner",

        ]

        for link_id in tests:

            with self.subTest(link_id):

                link = self.selenium.find_element(By.XPATH, f'//*[@id="{link_id}"]')

                self.assertEqual(link.get_attribute("aria-disabled"), "true")



    def test_related_object_lookup_link_enabled(self):

        from selenium.webdriver.common.by import By

        from selenium.webdriver.support.select import Select



        album_add_url = reverse("admin:admin_views_album_add")

        self.selenium.get(self.live_server_url + album_add_url)



        select_element = self.selenium.find_element(By.XPATH, '//*[@id="id_owner"]')

        option = Select(select_element).options[-1]

        self.assertEqual(option.text, "super")

        select_element.click()

        option.click()



        tests = [

            "add_id_owner",

            "change_id_owner",

            "delete_id_owner",

            "view_id_owner",

        ]

        for link_id in tests:

            with self.subTest(link_id):

                link = self.selenium.find_element(By.XPATH, f'//*[@id="{link_id}"]')

                self.assertIsNone(link.get_attribute("aria-disabled"))



    def test_related_object_update_with_camel_casing(self):

        from selenium.webdriver.common.by import By



        add_url = reverse("admin:admin_views_camelcaserelatedmodel_add")

        self.selenium.get(self.live_server_url + add_url)

        interesting_name = "A test name"



                                                                             

        self.selenium.find_element(By.ID, "add_id_fk").click()



                                         

        self.wait_for_and_switch_to_popup()



                                                                            

        self.selenium.find_element(By.ID, "id_interesting_name").send_keys(

            interesting_name

        )

        self.selenium.find_element(By.NAME, "_save").click()



                                    

        self.wait_until(lambda d: len(d.window_handles) == 1, 1)

        self.selenium.switch_to.window(self.selenium.window_handles[0])



        id_value = CamelCaseModel.objects.get(interesting_name=interesting_name).id



                                                                           

                                                          

        fk_dropdown = self.selenium.find_element(By.ID, "id_fk")

        self.assertHTMLEqual(

            fk_dropdown.get_attribute("innerHTML"),

            f"""
            <option value="" selected="">---------</option>
            <option value="{id_value}" selected>{interesting_name}</option>
            """,

        )

                                                                           

        m2m_to = self.selenium.find_element(By.ID, "id_m2m_to")

        self.assertHTMLEqual(m2m_to.get_attribute("innerHTML"), "")

        m2m_box = self.selenium.find_element(By.ID, "id_m2m_from")

        self.assertHTMLEqual(

            m2m_box.get_attribute("innerHTML"),

            f"""
            <option title="{interesting_name}" value="{id_value}">
            {interesting_name}</option>
            """,

        )



    def test_related_object_add_js_actions(self):

        from selenium.webdriver.common.by import By



        add_url = reverse("admin:admin_views_camelcaserelatedmodel_add")

        self.selenium.get(self.live_server_url + add_url)

        m2m_to = self.selenium.find_element(By.ID, "id_m2m_to")

        m2m_box = self.selenium.find_element(By.ID, "id_m2m_from")

        fk_dropdown = self.selenium.find_element(By.ID, "id_fk")



                                        

        name = "Bergeron"

        self.selenium.find_element(By.ID, "add_id_m2m").click()

        self.wait_for_and_switch_to_popup()

        self.selenium.find_element(By.ID, "id_interesting_name").send_keys(name)

        self.selenium.find_element(By.NAME, "_save").click()

        self.wait_until(lambda d: len(d.window_handles) == 1, 1)

        self.selenium.switch_to.window(self.selenium.window_handles[0])



        id_value = CamelCaseModel.objects.get(interesting_name=name).id



                                                                

        self.assertHTMLEqual(

            m2m_to.get_attribute("innerHTML"),

            f"""<option title="{name}" value="{id_value}">{name}</option>""",

        )

        self.assertHTMLEqual(m2m_box.get_attribute("innerHTML"), "")

        self.assertHTMLEqual(

            fk_dropdown.get_attribute("innerHTML"),

            f"""
            <option value="" selected>---------</option>
            <option value="{id_value}">{name}</option>
            """,

        )



                                             

        self.selenium.find_element(By.XPATH, "//*[@id='id_m2m_to']/option").click()

        self.selenium.find_element(By.XPATH, "//*[@id='id_m2m_remove']").click()



        self.assertHTMLEqual(

            m2m_box.get_attribute("innerHTML"),

            f"""<option title="{name}" value="{id_value}">{name}</option>""",

        )

        self.assertHTMLEqual(m2m_to.get_attribute("innerHTML"), "")



                                           

        self.selenium.find_element(By.XPATH, "//*[@id='id_m2m_from']/option").click()

        self.selenium.find_element(By.XPATH, "//*[@id='id_m2m_add']").click()



        self.assertHTMLEqual(m2m_box.get_attribute("innerHTML"), "")

        self.assertHTMLEqual(

            m2m_to.get_attribute("innerHTML"),

            f"""<option title="{name}" value="{id_value}">{name}</option>""",

        )

