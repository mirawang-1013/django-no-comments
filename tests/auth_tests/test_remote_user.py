from datetime import UTC, datetime



from django.conf import settings

from django.contrib.auth import aauthenticate, authenticate

from django.contrib.auth.backends import RemoteUserBackend

from django.contrib.auth.middleware import RemoteUserMiddleware

from django.contrib.auth.models import User

from django.middleware.csrf import _get_new_csrf_string, _mask_cipher_secret

from django.test import (

    AsyncClient,

    Client,

    TestCase,

    modify_settings,

    override_settings,

)

from django.utils.deprecation import RemovedInDjango61Warning





@override_settings(ROOT_URLCONF="auth_tests.urls")

class RemoteUserTest(TestCase):

    middleware = "django.contrib.auth.middleware.RemoteUserMiddleware"

    backend = "django.contrib.auth.backends.RemoteUserBackend"

    header = "REMOTE_USER"

    email_header = "REMOTE_EMAIL"



                                                                              

    known_user = "knownuser"

    known_user2 = "knownuser2"



    @classmethod

    def setUpClass(cls):

        cls.enterClassContext(

            modify_settings(

                AUTHENTICATION_BACKENDS={"append": cls.backend},

                MIDDLEWARE={"append": cls.middleware},

            )

        )

        super().setUpClass()



    def test_passing_explicit_none(self):

        msg = "get_response must be provided."

        with self.assertRaisesMessage(ValueError, msg):

            RemoteUserMiddleware(None)



    def test_no_remote_user(self):

        

        num_users = User.objects.count()



        response = self.client.get("/remote_user/")

        self.assertTrue(response.context["user"].is_anonymous)

        self.assertEqual(User.objects.count(), num_users)



        response = self.client.get("/remote_user/", **{self.header: None})

        self.assertTrue(response.context["user"].is_anonymous)

        self.assertEqual(User.objects.count(), num_users)



        response = self.client.get("/remote_user/", **{self.header: ""})

        self.assertTrue(response.context["user"].is_anonymous)

        self.assertEqual(User.objects.count(), num_users)



    async def test_no_remote_user_async(self):

        

        num_users = await User.objects.acount()



        response = await self.async_client.get("/remote_user/")

        self.assertTrue(response.context["user"].is_anonymous)

        self.assertEqual(await User.objects.acount(), num_users)



        response = await self.async_client.get("/remote_user/", **{self.header: ""})

        self.assertTrue(response.context["user"].is_anonymous)

        self.assertEqual(await User.objects.acount(), num_users)



    def test_csrf_validation_passes_after_process_request_login(self):

        

        csrf_client = Client(enforce_csrf_checks=True)

        csrf_secret = _get_new_csrf_string()

        csrf_token = _mask_cipher_secret(csrf_secret)

        csrf_token_form = _mask_cipher_secret(csrf_secret)

        headers = {self.header: "fakeuser"}

        data = {"csrfmiddlewaretoken": csrf_token_form}



                                                     

        csrf_client.cookies.load({settings.CSRF_COOKIE_NAME: csrf_token})

        response = csrf_client.post("/remote_user/", **headers)

        self.assertEqual(response.status_code, 403)

        self.assertIn(b"CSRF verification failed.", response.content)



                                                                            

                                                                          

                                                                          

                                                                             

                                                                               

                                                              

        csrf_client.cookies.load({settings.CSRF_COOKIE_NAME: csrf_token})

        response = csrf_client.post("/remote_user/", data, **headers)

        self.assertEqual(response.status_code, 200)



    async def test_csrf_validation_passes_after_process_request_login_async(self):

        

        csrf_client = AsyncClient(enforce_csrf_checks=True)

        csrf_secret = _get_new_csrf_string()

        csrf_token = _mask_cipher_secret(csrf_secret)

        csrf_token_form = _mask_cipher_secret(csrf_secret)

        headers = {self.header: "fakeuser"}

        data = {"csrfmiddlewaretoken": csrf_token_form}



                                                     

        csrf_client.cookies.load({settings.CSRF_COOKIE_NAME: csrf_token})

        response = await csrf_client.post("/remote_user/", **headers)

        self.assertEqual(response.status_code, 403)

        self.assertIn(b"CSRF verification failed.", response.content)



                                                                             

                                                                          

                                                                          

                                                                             

                                                                               

                                                              

        csrf_client.cookies.load({settings.CSRF_COOKIE_NAME: csrf_token})

        response = await csrf_client.post("/remote_user/", data, **headers)

        self.assertEqual(response.status_code, 200)



    def test_unknown_user(self):

        

        num_users = User.objects.count()

        response = self.client.get("/remote_user/", **{self.header: "newuser"})

        self.assertEqual(response.context["user"].username, "newuser")

        self.assertEqual(User.objects.count(), num_users + 1)

        User.objects.get(username="newuser")



                                                                         

        response = self.client.get("/remote_user/", **{self.header: "newuser"})

        self.assertEqual(User.objects.count(), num_users + 1)



    async def test_unknown_user_async(self):

        

        num_users = await User.objects.acount()

        response = await self.async_client.get(

            "/remote_user/", **{self.header: "newuser"}

        )

        self.assertEqual(response.context["user"].username, "newuser")

        self.assertEqual(await User.objects.acount(), num_users + 1)

        await User.objects.aget(username="newuser")



                                                                         

        response = await self.async_client.get(

            "/remote_user/", **{self.header: "newuser"}

        )

        self.assertEqual(await User.objects.acount(), num_users + 1)



    def test_known_user(self):

        

        User.objects.create(username="knownuser")

        User.objects.create(username="knownuser2")

        num_users = User.objects.count()

        response = self.client.get("/remote_user/", **{self.header: self.known_user})

        self.assertEqual(response.context["user"].username, "knownuser")

        self.assertEqual(User.objects.count(), num_users)

                                                                    

                          

        response = self.client.get("/remote_user/", **{self.header: self.known_user2})

        self.assertEqual(response.context["user"].username, "knownuser2")

        self.assertEqual(User.objects.count(), num_users)



    async def test_known_user_async(self):

        

        await User.objects.acreate(username="knownuser")

        await User.objects.acreate(username="knownuser2")

        num_users = await User.objects.acount()

        response = await self.async_client.get(

            "/remote_user/", **{self.header: self.known_user}

        )

        self.assertEqual(response.context["user"].username, "knownuser")

        self.assertEqual(await User.objects.acount(), num_users)

                                                                    

                          

        response = await self.async_client.get(

            "/remote_user/", **{self.header: self.known_user2}

        )

        self.assertEqual(response.context["user"].username, "knownuser2")

        self.assertEqual(await User.objects.acount(), num_users)



    def test_last_login(self):

        

        user = User.objects.create(username="knownuser")

                                                                        

        default_login = datetime(2000, 1, 1)

        if settings.USE_TZ:

            default_login = default_login.replace(tzinfo=UTC)

        user.last_login = default_login

        user.save()



        response = self.client.get("/remote_user/", **{self.header: self.known_user})

        self.assertNotEqual(default_login, response.context["user"].last_login)



        user = User.objects.get(username="knownuser")

        user.last_login = default_login

        user.save()

        response = self.client.get("/remote_user/", **{self.header: self.known_user})

        self.assertEqual(default_login, response.context["user"].last_login)



    async def test_last_login_async(self):

        

        user = await User.objects.acreate(username="knownuser")

                                                                        

        default_login = datetime(2000, 1, 1)

        if settings.USE_TZ:

            default_login = default_login.replace(tzinfo=UTC)

        user.last_login = default_login

        await user.asave()



        response = await self.async_client.get(

            "/remote_user/", **{self.header: self.known_user}

        )

        self.assertNotEqual(default_login, response.context["user"].last_login)



        user = await User.objects.aget(username="knownuser")

        user.last_login = default_login

        await user.asave()

        response = await self.async_client.get(

            "/remote_user/", **{self.header: self.known_user}

        )

        self.assertEqual(default_login, response.context["user"].last_login)



    def test_header_disappears(self):

        

        User.objects.create(username="knownuser")

                                  

        response = self.client.get("/remote_user/", **{self.header: self.known_user})

        self.assertEqual(response.context["user"].username, "knownuser")

                                                                               

                 

        response = self.client.get("/remote_user/")

        self.assertTrue(response.context["user"].is_anonymous)

                                                                 

                                           

        User.objects.create_user(username="modeluser", password="foo")

        self.client.login(username="modeluser", password="foo")

        authenticate(username="modeluser", password="foo")

        response = self.client.get("/remote_user/")

        self.assertEqual(response.context["user"].username, "modeluser")



    async def test_header_disappears_async(self):

        

        await User.objects.acreate(username="knownuser")

                                  

        response = await self.async_client.get(

            "/remote_user/", **{self.header: self.known_user}

        )

        self.assertEqual(response.context["user"].username, "knownuser")

                                                                               

                 

        response = await self.async_client.get("/remote_user/")

        self.assertTrue(response.context["user"].is_anonymous)

                                                                 

                                           

        await User.objects.acreate_user(username="modeluser", password="foo")

        await self.async_client.alogin(username="modeluser", password="foo")

        await aauthenticate(username="modeluser", password="foo")

        response = await self.async_client.get("/remote_user/")

        self.assertEqual(response.context["user"].username, "modeluser")



    def test_user_switch_forces_new_login(self):

        

        User.objects.create(username="knownuser")

                                  

        response = self.client.get("/remote_user/", **{self.header: self.known_user})

        self.assertEqual(response.context["user"].username, "knownuser")

                                                                          

        response = self.client.get("/remote_user/", **{self.header: "newnewuser"})

                                                        

                                                                      

                                                                             

        self.assertNotEqual(response.context["user"].username, "knownuser")



    async def test_user_switch_forces_new_login_async(self):

        

        await User.objects.acreate(username="knownuser")

                                  

        response = await self.async_client.get(

            "/remote_user/", **{self.header: self.known_user}

        )

        self.assertEqual(response.context["user"].username, "knownuser")

                                                                          

        response = await self.async_client.get(

            "/remote_user/", **{self.header: "newnewuser"}

        )

                                                        

                                                                      

                                                                             

        self.assertNotEqual(response.context["user"].username, "knownuser")



    def test_inactive_user(self):

        User.objects.create(username="knownuser", is_active=False)

        response = self.client.get("/remote_user/", **{self.header: "knownuser"})

        self.assertTrue(response.context["user"].is_anonymous)



    async def test_inactive_user_async(self):

        await User.objects.acreate(username="knownuser", is_active=False)

        response = await self.async_client.get(

            "/remote_user/", **{self.header: "knownuser"}

        )

        self.assertTrue(response.context["user"].is_anonymous)





class RemoteUserNoCreateBackend(RemoteUserBackend):

    



    create_unknown_user = False





class RemoteUserNoCreateTest(RemoteUserTest):

    



    backend = "auth_tests.test_remote_user.RemoteUserNoCreateBackend"



    def test_unknown_user(self):

        num_users = User.objects.count()

        response = self.client.get("/remote_user/", **{self.header: "newuser"})

        self.assertTrue(response.context["user"].is_anonymous)

        self.assertEqual(User.objects.count(), num_users)



    async def test_unknown_user_async(self):

        num_users = await User.objects.acount()

        response = await self.async_client.get(

            "/remote_user/", **{self.header: "newuser"}

        )

        self.assertTrue(response.context["user"].is_anonymous)

        self.assertEqual(await User.objects.acount(), num_users)





class AllowAllUsersRemoteUserBackendTest(RemoteUserTest):

    



    backend = "django.contrib.auth.backends.AllowAllUsersRemoteUserBackend"



    def test_inactive_user(self):

        user = User.objects.create(username="knownuser", is_active=False)

        response = self.client.get("/remote_user/", **{self.header: self.known_user})

        self.assertEqual(response.context["user"].username, user.username)



    async def test_inactive_user_async(self):

        user = await User.objects.acreate(username="knownuser", is_active=False)

        response = await self.async_client.get(

            "/remote_user/", **{self.header: self.known_user}

        )

        self.assertEqual(response.context["user"].username, user.username)





class CustomRemoteUserBackend(RemoteUserBackend):

    



    def clean_username(self, username):

        

        return username.split("@")[0]



    def configure_user(self, request, user, created=True):

        

        user.email = request.META.get(RemoteUserTest.email_header, "")

        if not created:

            user.last_name = user.username

        user.save()

        return user





class RemoteUserCustomTest(RemoteUserTest):

    



    backend = "auth_tests.test_remote_user.CustomRemoteUserBackend"

                                                                        

            

    known_user = "knownuser@example.com"

    known_user2 = "knownuser2@example.com"



    def test_known_user(self):

        

        super().test_known_user()

        knownuser = User.objects.get(username="knownuser")

        knownuser2 = User.objects.get(username="knownuser2")

        self.assertEqual(knownuser.email, "")

        self.assertEqual(knownuser2.email, "")

        self.assertEqual(knownuser.last_name, "knownuser")

        self.assertEqual(knownuser2.last_name, "knownuser2")



    def test_unknown_user(self):

        

        num_users = User.objects.count()

        response = self.client.get(

            "/remote_user/",

            **{

                self.header: "newuser",

                self.email_header: "user@example.com",

            },

        )

        self.assertEqual(response.context["user"].username, "newuser")

        self.assertEqual(response.context["user"].email, "user@example.com")

        self.assertEqual(response.context["user"].last_name, "")

        self.assertEqual(User.objects.count(), num_users + 1)

        newuser = User.objects.get(username="newuser")

        self.assertEqual(newuser.email, "user@example.com")





class CustomHeaderMiddleware(RemoteUserMiddleware):

    



    header = "HTTP_AUTHUSER"





class CustomHeaderRemoteUserTest(RemoteUserTest):

    



    middleware = "auth_tests.test_remote_user.CustomHeaderMiddleware"

    header = "HTTP_AUTHUSER"





class PersistentRemoteUserTest(RemoteUserTest):

    



    middleware = "django.contrib.auth.middleware.PersistentRemoteUserMiddleware"

    require_header = False



    def test_header_disappears(self):

        

        User.objects.create(username="knownuser")

                                  

        response = self.client.get("/remote_user/", **{self.header: self.known_user})

        self.assertEqual(response.context["user"].username, "knownuser")

                                                                     

        response = self.client.get("/remote_user/")

        self.assertFalse(response.context["user"].is_anonymous)

        self.assertEqual(response.context["user"].username, "knownuser")



    async def test_header_disappears_async(self):

        

        await User.objects.acreate(username="knownuser")

                                  

        response = await self.async_client.get(

            "/remote_user/", **{self.header: self.known_user}

        )

        self.assertEqual(response.context["user"].username, "knownuser")

                                                                     

        response = await self.async_client.get("/remote_user/")

        self.assertFalse(response.context["user"].is_anonymous)

        self.assertEqual(response.context["user"].username, "knownuser")





                           

class CustomProcessRequestMiddlewareSyncOnly(RemoteUserMiddleware):

    def process_request(self, request):

        raise NotImplementedError("process_request has not been implemented.")





                           

class CustomProcessRequestMiddleware(RemoteUserMiddleware):

    def process_request(self, request):

        raise NotImplementedError("process_request has not been implemented.")



    async def aprocess_request(self, request):

        raise NotImplementedError("aprocess_request has not been implemented.")





                           

@override_settings(ROOT_URLCONF="auth_tests.urls")

class CustomProcessRequestMiddlewareTest(TestCase):

    @modify_settings(

        MIDDLEWARE={

            "append": "auth_tests.test_remote_user."

            "CustomProcessRequestMiddlewareSyncOnly"

        }

    )

    async def test_async_warns_sync_only_middleware(self):

        deprecation_msg = (

            "Support for subclasses of RemoteUserMiddleware that override "

            "process_request() without overriding aprocess_request() is "

            "deprecated."

        )

        error_msg = "process_request has not been implemented."

        with (

            self.assertWarnsMessage(RemovedInDjango61Warning, deprecation_msg),

            self.assertRaisesMessage(NotImplementedError, error_msg),

        ):

            await self.async_client.get("/remote_user/")



    @modify_settings(

        MIDDLEWARE={

            "append": "auth_tests.test_remote_user.CustomProcessRequestMiddleware"

        }

    )

    async def test_async_no_warning_sync_and_async_middleware(self):

        error_msg = "aprocess_request has not been implemented."

        with self.assertRaisesMessage(NotImplementedError, error_msg):

            await self.async_client.get("/remote_user/")

