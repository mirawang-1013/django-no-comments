from django.contrib.auth import authenticate

from django.contrib.auth.context_processors import PermLookupDict, PermWrapper

from django.contrib.auth.models import Permission, User

from django.contrib.contenttypes.models import ContentType

from django.db.models import Q

from django.test import SimpleTestCase, TestCase, override_settings



from .settings import AUTH_MIDDLEWARE, AUTH_TEMPLATES





class MockUser:

    def __repr__(self):

        return "MockUser()"



    def has_module_perms(self, perm):

        return perm == "mockapp"



    def has_perm(self, perm, obj=None):

        return perm == "mockapp.someperm"





class PermWrapperTests(SimpleTestCase):

    



    class EQLimiterObject:

        



        def __init__(self):

            self.eq_calls = 0



        def __eq__(self, other):

            if self.eq_calls > 0:

                return True

            self.eq_calls += 1

            return False



    def test_repr(self):

        perms = PermWrapper(MockUser())

        self.assertEqual(repr(perms), "PermWrapper(MockUser())")



    def test_permwrapper_in(self):

        

        perms = PermWrapper(MockUser())

                                                 

        self.assertIn("mockapp", perms)

        self.assertNotIn("nonexistent", perms)

        self.assertIn("mockapp.someperm", perms)

        self.assertNotIn("mockapp.nonexistent", perms)



    def test_permlookupdict_in(self):

        

        pldict = PermLookupDict(MockUser(), "mockapp")

        with self.assertRaises(TypeError):

            self.EQLimiterObject() in pldict



    def test_iter(self):

        with self.assertRaisesMessage(TypeError, "PermWrapper is not iterable."):

            iter(PermWrapper(MockUser()))





@override_settings(ROOT_URLCONF="auth_tests.urls", TEMPLATES=AUTH_TEMPLATES)

class AuthContextProcessorTests(TestCase):

    



    @classmethod

    def setUpTestData(cls):

        cls.superuser = User.objects.create_superuser(

            username="super", password="secret", email="super@example.com"

        )



    @override_settings(MIDDLEWARE=AUTH_MIDDLEWARE)

    def test_session_not_accessed(self):

        

        response = self.client.get("/auth_processor_no_attr_access/")

        self.assertContains(response, "Session not accessed")



    @override_settings(MIDDLEWARE=AUTH_MIDDLEWARE)

    def test_session_is_accessed(self):

        

        response = self.client.get("/auth_processor_attr_access/")

        self.assertContains(response, "Session accessed")



    def test_perms_attrs(self):

        u = User.objects.create_user(username="normal", password="secret")

        u.user_permissions.add(

            Permission.objects.get(

                content_type=ContentType.objects.get_for_model(Permission),

                codename="add_permission",

            )

        )

        self.client.force_login(u)

        response = self.client.get("/auth_processor_perms/")

        self.assertContains(response, "Has auth permissions")

        self.assertContains(response, "Has auth.add_permission permissions")

        self.assertNotContains(response, "nonexistent")



    def test_perm_in_perms_attrs(self):

        u = User.objects.create_user(username="normal", password="secret")

        u.user_permissions.add(

            Permission.objects.get(

                content_type=ContentType.objects.get_for_model(Permission),

                codename="add_permission",

            )

        )

        self.client.login(username="normal", password="secret")

        response = self.client.get("/auth_processor_perm_in_perms/")

        self.assertContains(response, "Has auth permissions")

        self.assertContains(response, "Has auth.add_permission permissions")

        self.assertNotContains(response, "nonexistent")



    def test_message_attrs(self):

        self.client.force_login(self.superuser)

        response = self.client.get("/auth_processor_messages/")

        self.assertContains(response, "Message 1")



    def test_user_attrs(self):

        

                                                                         

                                                                            

                

        self.client.login(username="super", password="secret")

        user = authenticate(username="super", password="secret")

        response = self.client.get("/auth_processor_user/")

        self.assertContains(response, "unicode: super")

        self.assertContains(response, "id: %d" % self.superuser.pk)

        self.assertContains(response, "username: super")

                                                                

        self.assertContains(response, "url: /userpage/super/")



                                                                      

                   

        Q(user=response.context["user"]) & Q(someflag=True)



                                                                    

                                           

                        

        self.assertEqual(response.context["user"], user)

        self.assertEqual(user, response.context["user"])

