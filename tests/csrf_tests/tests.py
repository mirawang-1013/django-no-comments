import logging

import re



from django.conf import settings

from django.contrib.sessions.backends.cache import SessionStore

from django.core.exceptions import ImproperlyConfigured

from django.http import HttpRequest, HttpResponse, UnreadablePostError

from django.middleware.csrf import (

    CSRF_ALLOWED_CHARS,

    CSRF_SECRET_LENGTH,

    CSRF_SESSION_KEY,

    CSRF_TOKEN_LENGTH,

    REASON_BAD_ORIGIN,

    REASON_CSRF_TOKEN_MISSING,

    REASON_NO_CSRF_COOKIE,

    CsrfViewMiddleware,

    InvalidTokenFormat,

    RejectRequest,

    _check_token_format,

    _does_token_match,

    _mask_cipher_secret,

    _unmask_cipher_token,

    get_token,

    rotate_token,

)

from django.test import SimpleTestCase, override_settings

from django.views.decorators.csrf import csrf_exempt, requires_csrf_token



from .views import (

    ensure_csrf_cookie_view,

    ensured_and_protected_view,

    non_token_view_using_request_processor,

    post_form_view,

    protected_view,

    sandwiched_rotate_token_view,

    token_view,

)



                                                 

TEST_SECRET = "lcccccccX2kcccccccY2jcccccccssIC"

                                                          

MASKED_TEST_SECRET1 = "1bcdefghij2bcdefghij3bcdefghij4bcdefghij5bcdefghij6bcdefghijABCD"

MASKED_TEST_SECRET2 = "2JgchWvM1tpxT2lfz9aydoXW9yT1DN3NdLiejYxOOlzzV4nhBbYqmqZYbAV3V5Bf"





class CsrfFunctionTestMixin:

                                                                  

    def assertMaskedSecretCorrect(self, masked_secret, secret):

        

        self.assertEqual(len(masked_secret), CSRF_TOKEN_LENGTH)

        self.assertEqual(len(secret), CSRF_SECRET_LENGTH)

        self.assertTrue(

            set(masked_secret).issubset(set(CSRF_ALLOWED_CHARS)),

            msg=f"invalid characters in {masked_secret!r}",

        )

        actual = _unmask_cipher_token(masked_secret)

        self.assertEqual(actual, secret)



    def assertForbiddenReason(

        self, response, logger_cm, reason, levelno=logging.WARNING

    ):

        self.assertEqual(

            records_len := len(logger_cm.records),

            1,

            f"Unexpected number of records for {logger_cm=} in {levelno=} (expected 1, "

            f"got {records_len}).",

        )

        record = logger_cm.records[0]

        self.assertEqual(record.getMessage(), "Forbidden (%s): " % reason)

        self.assertEqual(record.levelno, levelno)

        self.assertEqual(record.status_code, 403)

        self.assertEqual(response.status_code, 403)





class CsrfFunctionTests(CsrfFunctionTestMixin, SimpleTestCase):

    def test_unmask_cipher_token(self):

        cases = [

            (TEST_SECRET, MASKED_TEST_SECRET1),

            (TEST_SECRET, MASKED_TEST_SECRET2),

            (

                32 * "a",

                "vFioG3XOLyGyGsPRFyB9iYUs341ufzIEvFioG3XOLyGyGsPRFyB9iYUs341ufzIE",

            ),

            (32 * "a", 64 * "a"),

            (32 * "a", 64 * "b"),

            (32 * "b", 32 * "a" + 32 * "b"),

            (32 * "b", 32 * "b" + 32 * "c"),

            (32 * "c", 32 * "a" + 32 * "c"),

        ]

        for secret, masked_secret in cases:

            with self.subTest(masked_secret=masked_secret):

                actual = _unmask_cipher_token(masked_secret)

                self.assertEqual(actual, secret)



    def test_mask_cipher_secret(self):

        cases = [

            32 * "a",

            TEST_SECRET,

            "da4SrUiHJYoJ0HYQ0vcgisoIuFOxx4ER",

        ]

        for secret in cases:

            with self.subTest(secret=secret):

                masked = _mask_cipher_secret(secret)

                self.assertMaskedSecretCorrect(masked, secret)



    def test_get_token_csrf_cookie_set(self):

        request = HttpRequest()

        request.META["CSRF_COOKIE"] = TEST_SECRET

        self.assertNotIn("CSRF_COOKIE_NEEDS_UPDATE", request.META)

        token = get_token(request)

        self.assertMaskedSecretCorrect(token, TEST_SECRET)

                                           

        self.assertEqual(request.META["CSRF_COOKIE"], TEST_SECRET)

        self.assertIs(request.META["CSRF_COOKIE_NEEDS_UPDATE"], True)



    def test_get_token_csrf_cookie_not_set(self):

        request = HttpRequest()

        self.assertNotIn("CSRF_COOKIE", request.META)

        self.assertNotIn("CSRF_COOKIE_NEEDS_UPDATE", request.META)

        token = get_token(request)

        cookie = request.META["CSRF_COOKIE"]

        self.assertMaskedSecretCorrect(token, cookie)

        self.assertIs(request.META["CSRF_COOKIE_NEEDS_UPDATE"], True)



    def test_rotate_token(self):

        request = HttpRequest()

        request.META["CSRF_COOKIE"] = TEST_SECRET

        self.assertNotIn("CSRF_COOKIE_NEEDS_UPDATE", request.META)

        rotate_token(request)

                                            

        cookie = request.META["CSRF_COOKIE"]

        self.assertEqual(len(cookie), CSRF_SECRET_LENGTH)

        self.assertNotEqual(cookie, TEST_SECRET)

        self.assertIs(request.META["CSRF_COOKIE_NEEDS_UPDATE"], True)



    def test_check_token_format_valid(self):

        cases = [

                                                   

            TEST_SECRET,

                                                  

            MASKED_TEST_SECRET1,

            64 * "a",

        ]

        for token in cases:

            with self.subTest(token=token):

                actual = _check_token_format(token)

                self.assertIsNone(actual)



    def test_check_token_format_invalid(self):

        cases = [

            (64 * "*", "has invalid characters"),

            (16 * "a", "has incorrect length"),

        ]

        for token, expected_message in cases:

            with self.subTest(token=token):

                with self.assertRaisesMessage(InvalidTokenFormat, expected_message):

                    _check_token_format(token)



    def test_does_token_match(self):

        cases = [

                                  

            ((MASKED_TEST_SECRET1, TEST_SECRET), True),

            ((MASKED_TEST_SECRET2, TEST_SECRET), True),

            ((64 * "a", _unmask_cipher_token(64 * "a")), True),

                                    

            ((TEST_SECRET, TEST_SECRET), True),

            ((32 * "a", 32 * "a"), True),

                                           

            ((32 * "a", TEST_SECRET), False),

            ((64 * "a", TEST_SECRET), False),

        ]

        for (token, secret), expected in cases:

            with self.subTest(token=token, secret=secret):

                actual = _does_token_match(token, secret)

                self.assertIs(actual, expected)



    def test_does_token_match_wrong_token_length(self):

        with self.assertRaises(AssertionError):

            _does_token_match(16 * "a", TEST_SECRET)





class TestingSessionStore(SessionStore):

    



    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

                                                                         

                                             

        self._cookies_set = []



    def __setitem__(self, key, value):

        super().__setitem__(key, value)

        self._cookies_set.append(value)





class TestingHttpRequest(HttpRequest):

    



    def __init__(self):

        super().__init__()

        self.session = TestingSessionStore()



    def is_secure(self):

        return getattr(self, "_is_secure_override", False)





class PostErrorRequest(TestingHttpRequest):

    



    post_error = None



    def _get_post(self):

        if self.post_error is not None:

            raise self.post_error

        return self._post



    def _set_post(self, post):

        self._post = post



    POST = property(_get_post, _set_post)





class CsrfViewMiddlewareTestMixin(CsrfFunctionTestMixin):

    



    _csrf_id_cookie = MASKED_TEST_SECRET1

    _csrf_id_token = MASKED_TEST_SECRET2



    def _set_csrf_cookie(self, req, cookie):

        raise NotImplementedError("This method must be implemented by a subclass.")



    def _read_csrf_cookie(self, req, resp):

        

        raise NotImplementedError("This method must be implemented by a subclass.")



    def _get_cookies_set(self, req, resp):

        

        raise NotImplementedError("This method must be implemented by a subclass.")



    def _get_request(self, method=None, cookie=None, request_class=None):

        if method is None:

            method = "GET"

        if request_class is None:

            request_class = TestingHttpRequest

        req = request_class()

        req.method = method

        if cookie is not None:

            self._set_csrf_cookie(req, cookie)

        return req



    def _get_csrf_cookie_request(

        self,

        method=None,

        cookie=None,

        post_token=None,

        meta_token=None,

        token_header=None,

        request_class=None,

    ):

        

        if cookie is None:

            cookie = self._csrf_id_cookie

        if token_header is None:

            token_header = "HTTP_X_CSRFTOKEN"

        req = self._get_request(

            method=method,

            cookie=cookie,

            request_class=request_class,

        )

        if post_token is not None:

            req.POST["csrfmiddlewaretoken"] = post_token

        if meta_token is not None:

            req.META[token_header] = meta_token

        return req



    def _get_POST_csrf_cookie_request(

        self,

        cookie=None,

        post_token=None,

        meta_token=None,

        token_header=None,

        request_class=None,

    ):

        return self._get_csrf_cookie_request(

            method="POST",

            cookie=cookie,

            post_token=post_token,

            meta_token=meta_token,

            token_header=token_header,

            request_class=request_class,

        )



    def _get_POST_request_with_token(self, cookie=None, request_class=None):

        

        return self._get_POST_csrf_cookie_request(

            cookie=cookie,

            post_token=self._csrf_id_token,

            request_class=request_class,

        )



                                                                  

    def _check_token_present(self, response, csrf_secret=None):

        if csrf_secret is None:

            csrf_secret = TEST_SECRET

        text = str(response.content, response.charset)

        match = re.search('name="csrfmiddlewaretoken" value="(.*?)"', text)

        self.assertTrue(

            match,

            f"Could not find a csrfmiddlewaretoken value in: {text}",

        )

        csrf_token = match[1]

        self.assertMaskedSecretCorrect(csrf_token, csrf_secret)



    def test_process_response_get_token_not_used(self):

        

                                                                        

                                                                             

                                           

        req = self._get_request()

                                                                               

                                                                            

                                                                               

                       

        mw = CsrfViewMiddleware(non_token_view_using_request_processor)

        mw.process_request(req)

        mw.process_view(req, non_token_view_using_request_processor, (), {})

        resp = mw(req)



        csrf_cookie = self._read_csrf_cookie(req, resp)

        self.assertIs(csrf_cookie, False)



    def _check_bad_or_missing_cookie(self, cookie, expected):

        

        req = self._get_request(method="POST", cookie=cookie)

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        with self.assertLogs("django.security.csrf", "WARNING") as cm:

            resp = mw.process_view(req, post_form_view, (), {})

        self.assertForbiddenReason(resp, cm, expected)



    def test_no_csrf_cookie(self):

        

        self._check_bad_or_missing_cookie(None, REASON_NO_CSRF_COOKIE)



    def _check_bad_or_missing_token(

        self,

        expected,

        post_token=None,

        meta_token=None,

        token_header=None,

    ):

        req = self._get_POST_csrf_cookie_request(

            post_token=post_token,

            meta_token=meta_token,

            token_header=token_header,

        )

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        with self.assertLogs("django.security.csrf", "WARNING") as cm:

            resp = mw.process_view(req, post_form_view, (), {})

        self.assertEqual(resp["Content-Type"], "text/html; charset=utf-8")

        self.assertForbiddenReason(resp, cm, expected)



    def test_csrf_cookie_bad_or_missing_token(self):

        

        cases = [

            (None, None, REASON_CSRF_TOKEN_MISSING),

            (16 * "a", None, "CSRF token from POST has incorrect length."),

            (64 * "*", None, "CSRF token from POST has invalid characters."),

            (64 * "a", None, "CSRF token from POST incorrect."),

            (

                None,

                16 * "a",

                "CSRF token from the 'X-Csrftoken' HTTP header has incorrect length.",

            ),

            (

                None,

                64 * "*",

                "CSRF token from the 'X-Csrftoken' HTTP header has invalid characters.",

            ),

            (

                None,

                64 * "a",

                "CSRF token from the 'X-Csrftoken' HTTP header incorrect.",

            ),

        ]

        for post_token, meta_token, expected in cases:

            with self.subTest(post_token=post_token, meta_token=meta_token):

                self._check_bad_or_missing_token(

                    expected,

                    post_token=post_token,

                    meta_token=meta_token,

                )



    @override_settings(CSRF_HEADER_NAME="HTTP_X_CSRFTOKEN_CUSTOMIZED")

    def test_csrf_cookie_bad_token_custom_header(self):

        

        expected = (

            "CSRF token from the 'X-Csrftoken-Customized' HTTP header has "

            "incorrect length."

        )

        self._check_bad_or_missing_token(

            expected,

            meta_token=16 * "a",

            token_header="HTTP_X_CSRFTOKEN_CUSTOMIZED",

        )



    def test_process_request_csrf_cookie_and_token(self):

        

        req = self._get_POST_request_with_token()

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        resp = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(resp)



    def test_process_request_csrf_cookie_no_token_exempt_view(self):

        

        req = self._get_POST_csrf_cookie_request()

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        resp = mw.process_view(req, csrf_exempt(post_form_view), (), {})

        self.assertIsNone(resp)



    def test_csrf_token_in_header(self):

        

        req = self._get_POST_csrf_cookie_request(meta_token=self._csrf_id_token)

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        resp = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(resp)



    @override_settings(CSRF_HEADER_NAME="HTTP_X_CSRFTOKEN_CUSTOMIZED")

    def test_csrf_token_in_header_with_customized_name(self):

        

        req = self._get_POST_csrf_cookie_request(

            meta_token=self._csrf_id_token,

            token_header="HTTP_X_CSRFTOKEN_CUSTOMIZED",

        )

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        resp = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(resp)



    def test_put_and_delete_rejected(self):

        

        req = self._get_request(method="PUT")

        mw = CsrfViewMiddleware(post_form_view)

        with self.assertLogs("django.security.csrf", "WARNING") as cm:

            resp = mw.process_view(req, post_form_view, (), {})

        self.assertForbiddenReason(resp, cm, REASON_NO_CSRF_COOKIE)



        req = self._get_request(method="DELETE")

        with self.assertLogs("django.security.csrf", "WARNING") as cm:

            resp = mw.process_view(req, post_form_view, (), {})

        self.assertForbiddenReason(resp, cm, REASON_NO_CSRF_COOKIE)



    def test_put_and_delete_allowed(self):

        

        req = self._get_csrf_cookie_request(

            method="PUT", meta_token=self._csrf_id_token

        )

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        resp = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(resp)



        req = self._get_csrf_cookie_request(

            method="DELETE", meta_token=self._csrf_id_token

        )

        mw.process_request(req)

        resp = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(resp)



    def test_rotate_token_triggers_second_reset(self):

        

        req = self._get_POST_request_with_token()

        resp = sandwiched_rotate_token_view(req)

        self.assertContains(resp, "OK")

        actual_secret = self._read_csrf_cookie(req, resp)

                                                                        

        cookies_set = self._get_cookies_set(req, resp)

                                                                              

                                                             

        self.assertEqual(cookies_set[-2:], [TEST_SECRET, actual_secret])

        self.assertNotEqual(actual_secret, TEST_SECRET)



                                       

    def test_token_node_no_csrf_cookie(self):

        

        req = self._get_request()

        resp = token_view(req)



        token = get_token(req)

        self.assertIsNotNone(token)

        csrf_secret = _unmask_cipher_token(token)

        self._check_token_present(resp, csrf_secret)



    def test_token_node_empty_csrf_cookie(self):

        

        req = self._get_request(cookie="")

        mw = CsrfViewMiddleware(token_view)

        mw.process_view(req, token_view, (), {})

        resp = token_view(req)



        token = get_token(req)

        self.assertIsNotNone(token)

        csrf_secret = _unmask_cipher_token(token)

        self._check_token_present(resp, csrf_secret)



    def test_token_node_with_csrf_cookie(self):

        

        req = self._get_csrf_cookie_request()

        mw = CsrfViewMiddleware(token_view)

        mw.process_request(req)

        mw.process_view(req, token_view, (), {})

        resp = token_view(req)

        self._check_token_present(resp)



    def test_get_token_for_exempt_view(self):

        

        req = self._get_csrf_cookie_request()

        mw = CsrfViewMiddleware(token_view)

        mw.process_request(req)

        mw.process_view(req, csrf_exempt(token_view), (), {})

        resp = token_view(req)

        self._check_token_present(resp)



    def test_get_token_for_requires_csrf_token_view(self):

        

        req = self._get_csrf_cookie_request()

        resp = requires_csrf_token(token_view)(req)

        self._check_token_present(resp)



    def test_token_node_with_new_csrf_cookie(self):

        

        req = self._get_request()

        mw = CsrfViewMiddleware(token_view)

        mw.process_view(req, token_view, (), {})

        resp = mw(req)

        csrf_cookie = self._read_csrf_cookie(req, resp)

        self._check_token_present(resp, csrf_cookie)



    def test_cookie_not_reset_on_accepted_request(self):

        

        req = self._get_POST_request_with_token()

        mw = CsrfViewMiddleware(token_view)

        mw.process_request(req)

        mw.process_view(req, token_view, (), {})

        resp = mw(req)

        csrf_cookie = self._read_csrf_cookie(req, resp)

        self.assertEqual(

            csrf_cookie,

            TEST_SECRET,

            "CSRF cookie was changed on an accepted request",

        )



    @override_settings(DEBUG=True, ALLOWED_HOSTS=["www.example.com"])

    def test_https_bad_referer(self):

        

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_HOST"] = "www.example.com"

        req.META["HTTP_REFERER"] = "https://www.evil.org/somepage"

        req.META["SERVER_PORT"] = "443"

        mw = CsrfViewMiddleware(post_form_view)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertContains(

            response,

            "Referer checking failed - https://www.evil.org/somepage does not "

            "match any trusted origins.",

            status_code=403,

        )



    def _check_referer_rejects(self, mw, req):

        with self.assertRaises(RejectRequest):

            mw._check_referer(req)



    @override_settings(DEBUG=True)

    def test_https_no_referer(self):

        

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        mw = CsrfViewMiddleware(post_form_view)

        self._check_referer_rejects(mw, req)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertContains(

            response,

            "Referer checking failed - no Referer.",

            status_code=403,

        )



    def test_https_malformed_host(self):

        

        req = self._get_request(method="POST")

        req._is_secure_override = True

        req.META["HTTP_HOST"] = "@malformed"

        req.META["HTTP_REFERER"] = "https://www.evil.org/somepage"

        req.META["SERVER_PORT"] = "443"

        mw = CsrfViewMiddleware(token_view)

        expected = (

            "Referer checking failed - https://www.evil.org/somepage does not "

            "match any trusted origins."

        )

        with self.assertRaisesMessage(RejectRequest, expected):

            mw._check_referer(req)

        response = mw.process_view(req, token_view, (), {})

        self.assertEqual(response.status_code, 403)



    def test_origin_malformed_host(self):

        req = self._get_request(method="POST")

        req._is_secure_override = True

        req.META["HTTP_HOST"] = "@malformed"

        req.META["HTTP_ORIGIN"] = "https://www.evil.org"

        mw = CsrfViewMiddleware(token_view)

        self._check_referer_rejects(mw, req)

        response = mw.process_view(req, token_view, (), {})

        self.assertEqual(response.status_code, 403)



    @override_settings(DEBUG=True)

    def test_https_malformed_referer(self):

        

        malformed_referer_msg = "Referer checking failed - Referer is malformed."

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_REFERER"] = "http://http://www.example.com/"

        mw = CsrfViewMiddleware(post_form_view)

        self._check_referer_rejects(mw, req)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertContains(

            response,

            "Referer checking failed - Referer is insecure while host is secure.",

            status_code=403,

        )

               

        req.META["HTTP_REFERER"] = ""

        self._check_referer_rejects(mw, req)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertContains(response, malformed_referer_msg, status_code=403)

                   

        req.META["HTTP_REFERER"] = "ØBöIß"

        self._check_referer_rejects(mw, req)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertContains(response, malformed_referer_msg, status_code=403)

                        

                                        

                                                                          

                      

        req.META["HTTP_REFERER"] = "//example.com/"

        self._check_referer_rejects(mw, req)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertContains(response, malformed_referer_msg, status_code=403)

                        

                                  

                                                                   

                      

        req.META["HTTP_REFERER"] = "https://"

        self._check_referer_rejects(mw, req)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertContains(response, malformed_referer_msg, status_code=403)

                     

                                   

                                      

        req.META["HTTP_REFERER"] = "https://["

        self._check_referer_rejects(mw, req)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertContains(response, malformed_referer_msg, status_code=403)



    @override_settings(ALLOWED_HOSTS=["www.example.com"])

    def test_https_good_referer(self):

        

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_HOST"] = "www.example.com"

        req.META["HTTP_REFERER"] = "https://www.example.com/somepage"

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        resp = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(resp)



    @override_settings(ALLOWED_HOSTS=["www.example.com"])

    def test_https_good_referer_2(self):

        

                           

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_HOST"] = "www.example.com"

        req.META["HTTP_REFERER"] = "https://www.example.com"

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        resp = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(resp)



    def _test_https_good_referer_behind_proxy(self):

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META.update(

            {

                "HTTP_HOST": "10.0.0.2",

                "HTTP_REFERER": "https://www.example.com/somepage",

                "SERVER_PORT": "8080",

                "HTTP_X_FORWARDED_HOST": "www.example.com",

                "HTTP_X_FORWARDED_PORT": "443",

            }

        )

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        resp = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(resp)



    @override_settings(CSRF_TRUSTED_ORIGINS=["https://dashboard.example.com"])

    def test_https_good_referer_malformed_host(self):

        

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_HOST"] = "@malformed"

        req.META["HTTP_REFERER"] = "https://dashboard.example.com/somepage"

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        resp = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(resp)



    @override_settings(

        ALLOWED_HOSTS=["www.example.com"],

        CSRF_TRUSTED_ORIGINS=["https://dashboard.example.com"],

    )

    def test_https_csrf_trusted_origin_allowed(self):

        

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_HOST"] = "www.example.com"

        req.META["HTTP_REFERER"] = "https://dashboard.example.com"

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        resp = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(resp)



    @override_settings(

        ALLOWED_HOSTS=["www.example.com"],

        CSRF_TRUSTED_ORIGINS=["https://*.example.com"],

    )

    def test_https_csrf_wildcard_trusted_origin_allowed(self):

        

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_HOST"] = "www.example.com"

        req.META["HTTP_REFERER"] = "https://dashboard.example.com"

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(response)



    def _test_https_good_referer_matches_cookie_domain(self):

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_REFERER"] = "https://foo.example.com/"

        req.META["SERVER_PORT"] = "443"

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(response)



    def _test_https_good_referer_matches_cookie_domain_with_different_port(self):

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_HOST"] = "www.example.com"

        req.META["HTTP_REFERER"] = "https://foo.example.com:4443/"

        req.META["SERVER_PORT"] = "4443"

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(response)



    def test_ensures_csrf_cookie_no_logging(self):

        

        with self.assertNoLogs("django.security.csrf", "WARNING"):

            req = self._get_request()

            ensure_csrf_cookie_view(req)



    def test_reading_post_data_raises_unreadable_post_error(self):

        

        req = self._get_POST_request_with_token()

        mw = CsrfViewMiddleware(post_form_view)

        mw.process_request(req)

        resp = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(resp)



        req = self._get_POST_request_with_token(request_class=PostErrorRequest)

        req.post_error = UnreadablePostError("Error reading input data.")

        mw.process_request(req)

        with self.assertLogs("django.security.csrf", "WARNING") as cm:

            resp = mw.process_view(req, post_form_view, (), {})

        self.assertForbiddenReason(resp, cm, REASON_CSRF_TOKEN_MISSING)



    def test_reading_post_data_raises_os_error(self):

        

        mw = CsrfViewMiddleware(post_form_view)

        req = self._get_POST_request_with_token(request_class=PostErrorRequest)

        req.post_error = OSError("Deleted directories/Missing permissions.")

        mw.process_request(req)

        with self.assertRaises(OSError):

            mw.process_view(req, post_form_view, (), {})



    @override_settings(ALLOWED_HOSTS=["www.example.com"])

    def test_bad_origin_bad_domain(self):

        

        req = self._get_POST_request_with_token()

        req.META["HTTP_HOST"] = "www.example.com"

        req.META["HTTP_ORIGIN"] = "https://www.evil.org"

        mw = CsrfViewMiddleware(post_form_view)

        self._check_referer_rejects(mw, req)

        self.assertIs(mw._origin_verified(req), False)

        with self.assertLogs("django.security.csrf", "WARNING") as cm:

            response = mw.process_view(req, post_form_view, (), {})

        msg = REASON_BAD_ORIGIN % req.META["HTTP_ORIGIN"]

        self.assertForbiddenReason(response, cm, msg)



    @override_settings(ALLOWED_HOSTS=["www.example.com"])

    def test_bad_origin_null_origin(self):

        

        req = self._get_POST_request_with_token()

        req.META["HTTP_HOST"] = "www.example.com"

        req.META["HTTP_ORIGIN"] = "null"

        mw = CsrfViewMiddleware(post_form_view)

        self._check_referer_rejects(mw, req)

        self.assertIs(mw._origin_verified(req), False)

        with self.assertLogs("django.security.csrf", "WARNING") as cm:

            response = mw.process_view(req, post_form_view, (), {})

        msg = REASON_BAD_ORIGIN % req.META["HTTP_ORIGIN"]

        self.assertForbiddenReason(response, cm, msg)



    @override_settings(ALLOWED_HOSTS=["www.example.com"])

    def test_bad_origin_bad_protocol(self):

        

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_HOST"] = "www.example.com"

        req.META["HTTP_ORIGIN"] = "http://example.com"

        mw = CsrfViewMiddleware(post_form_view)

        self._check_referer_rejects(mw, req)

        self.assertIs(mw._origin_verified(req), False)

        with self.assertLogs("django.security.csrf", "WARNING") as cm:

            response = mw.process_view(req, post_form_view, (), {})

        msg = REASON_BAD_ORIGIN % req.META["HTTP_ORIGIN"]

        self.assertForbiddenReason(response, cm, msg)



    @override_settings(

        ALLOWED_HOSTS=["www.example.com"],

        CSRF_TRUSTED_ORIGINS=[

            "http://no-match.com",

            "https://*.example.com",

            "http://*.no-match.com",

            "http://*.no-match-2.com",

        ],

    )

    def test_bad_origin_csrf_trusted_origin_bad_protocol(self):

        

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_HOST"] = "www.example.com"

        req.META["HTTP_ORIGIN"] = "http://foo.example.com"

        mw = CsrfViewMiddleware(post_form_view)

        self._check_referer_rejects(mw, req)

        self.assertIs(mw._origin_verified(req), False)

        with self.assertLogs("django.security.csrf", "WARNING") as cm:

            response = mw.process_view(req, post_form_view, (), {})

        msg = REASON_BAD_ORIGIN % req.META["HTTP_ORIGIN"]

        self.assertForbiddenReason(response, cm, msg)

        self.assertEqual(mw.allowed_origins_exact, {"http://no-match.com"})

        self.assertEqual(

            mw.allowed_origin_subdomains,

            {

                "https": [".example.com"],

                "http": [".no-match.com", ".no-match-2.com"],

            },

        )



    @override_settings(ALLOWED_HOSTS=["www.example.com"])

    def test_bad_origin_cannot_be_parsed(self):

        

        req = self._get_POST_request_with_token()

        req.META["HTTP_HOST"] = "www.example.com"

        req.META["HTTP_ORIGIN"] = "https://["

        mw = CsrfViewMiddleware(post_form_view)

        self._check_referer_rejects(mw, req)

        self.assertIs(mw._origin_verified(req), False)

        with self.assertLogs("django.security.csrf", "WARNING") as cm:

            response = mw.process_view(req, post_form_view, (), {})

        msg = REASON_BAD_ORIGIN % req.META["HTTP_ORIGIN"]

        self.assertForbiddenReason(response, cm, msg)



    @override_settings(ALLOWED_HOSTS=["www.example.com"])

    def test_good_origin_insecure(self):

        

        req = self._get_POST_request_with_token()

        req.META["HTTP_HOST"] = "www.example.com"

        req.META["HTTP_ORIGIN"] = "http://www.example.com"

        mw = CsrfViewMiddleware(post_form_view)

        self.assertIs(mw._origin_verified(req), True)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(response)



    @override_settings(ALLOWED_HOSTS=["www.example.com"])

    def test_good_origin_secure(self):

        

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_HOST"] = "www.example.com"

        req.META["HTTP_ORIGIN"] = "https://www.example.com"

        mw = CsrfViewMiddleware(post_form_view)

        self.assertIs(mw._origin_verified(req), True)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(response)



    @override_settings(

        ALLOWED_HOSTS=["www.example.com"],

        CSRF_TRUSTED_ORIGINS=["https://dashboard.example.com"],

    )

    def test_good_origin_csrf_trusted_origin_allowed(self):

        

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_HOST"] = "www.example.com"

        req.META["HTTP_ORIGIN"] = "https://dashboard.example.com"

        mw = CsrfViewMiddleware(post_form_view)

        self.assertIs(mw._origin_verified(req), True)

        resp = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(resp)

        self.assertEqual(mw.allowed_origins_exact, {"https://dashboard.example.com"})

        self.assertEqual(mw.allowed_origin_subdomains, {})



    @override_settings(

        ALLOWED_HOSTS=["www.example.com"],

        CSRF_TRUSTED_ORIGINS=["https://*.example.com"],

    )

    def test_good_origin_wildcard_csrf_trusted_origin_allowed(self):

        

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_HOST"] = "www.example.com"

        req.META["HTTP_ORIGIN"] = "https://foo.example.com"

        mw = CsrfViewMiddleware(post_form_view)

        self.assertIs(mw._origin_verified(req), True)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertIsNone(response)

        self.assertEqual(mw.allowed_origins_exact, set())

        self.assertEqual(mw.allowed_origin_subdomains, {"https": [".example.com"]})





class CsrfViewMiddlewareTests(CsrfViewMiddlewareTestMixin, SimpleTestCase):

    def _set_csrf_cookie(self, req, cookie):

        req.COOKIES[settings.CSRF_COOKIE_NAME] = cookie



    def _read_csrf_cookie(self, req, resp):

        

        if settings.CSRF_COOKIE_NAME not in resp.cookies:

            return False

        csrf_cookie = resp.cookies[settings.CSRF_COOKIE_NAME]

        return csrf_cookie.value



    def _get_cookies_set(self, req, resp):

        return resp._cookies_set



    def test_ensures_csrf_cookie_no_middleware(self):

        

        req = self._get_request()

        resp = ensure_csrf_cookie_view(req)

        csrf_cookie = self._read_csrf_cookie(req, resp)

        self.assertTrue(csrf_cookie)

        self.assertIn("Cookie", resp.get("Vary", ""))



    def test_ensures_csrf_cookie_with_middleware(self):

        

        req = self._get_request()

        mw = CsrfViewMiddleware(ensure_csrf_cookie_view)

        mw.process_view(req, ensure_csrf_cookie_view, (), {})

        resp = mw(req)

        csrf_cookie = self._read_csrf_cookie(req, resp)

        self.assertTrue(csrf_cookie)

        self.assertIn("Cookie", resp.get("Vary", ""))



    def test_csrf_cookie_age(self):

        

        req = self._get_request()



        MAX_AGE = 123

        with self.settings(

            CSRF_COOKIE_NAME="csrfcookie",

            CSRF_COOKIE_DOMAIN=".example.com",

            CSRF_COOKIE_AGE=MAX_AGE,

            CSRF_COOKIE_PATH="/test/",

            CSRF_COOKIE_SECURE=True,

            CSRF_COOKIE_HTTPONLY=True,

        ):

                                                     

            mw = CsrfViewMiddleware(token_view)

            mw.process_view(req, token_view, (), {})

            resp = mw(req)

            max_age = resp.cookies.get("csrfcookie").get("max-age")

            self.assertEqual(max_age, MAX_AGE)



    def test_csrf_cookie_age_none(self):

        

        req = self._get_request()



        MAX_AGE = None

        with self.settings(

            CSRF_COOKIE_NAME="csrfcookie",

            CSRF_COOKIE_DOMAIN=".example.com",

            CSRF_COOKIE_AGE=MAX_AGE,

            CSRF_COOKIE_PATH="/test/",

            CSRF_COOKIE_SECURE=True,

            CSRF_COOKIE_HTTPONLY=True,

        ):

                                                     

            mw = CsrfViewMiddleware(token_view)

            mw.process_view(req, token_view, (), {})

            resp = mw(req)

            max_age = resp.cookies.get("csrfcookie").get("max-age")

            self.assertEqual(max_age, "")



    def test_csrf_cookie_samesite(self):

        req = self._get_request()

        with self.settings(

            CSRF_COOKIE_NAME="csrfcookie", CSRF_COOKIE_SAMESITE="Strict"

        ):

            mw = CsrfViewMiddleware(token_view)

            mw.process_view(req, token_view, (), {})

            resp = mw(req)

            self.assertEqual(resp.cookies["csrfcookie"]["samesite"], "Strict")



    def test_bad_csrf_cookie_characters(self):

        

        self._check_bad_or_missing_cookie(

            64 * "*", "CSRF cookie has invalid characters."

        )



    def test_bad_csrf_cookie_length(self):

        

        self._check_bad_or_missing_cookie(16 * "a", "CSRF cookie has incorrect length.")



    def test_process_view_token_too_long(self):

        

        req = self._get_request(cookie="x" * 100000)

        mw = CsrfViewMiddleware(token_view)

        mw.process_view(req, token_view, (), {})

        resp = mw(req)

        csrf_cookie = self._read_csrf_cookie(req, resp)

        self.assertEqual(len(csrf_cookie), CSRF_SECRET_LENGTH)



    def test_process_view_token_invalid_chars(self):

        

        token = ("!@#" + self._csrf_id_token)[:CSRF_TOKEN_LENGTH]

        req = self._get_request(cookie=token)

        mw = CsrfViewMiddleware(token_view)

        mw.process_view(req, token_view, (), {})

        resp = mw(req)

        csrf_cookie = self._read_csrf_cookie(req, resp)

        self.assertEqual(len(csrf_cookie), CSRF_SECRET_LENGTH)

        self.assertNotEqual(csrf_cookie, token)



    def test_masked_unmasked_combinations(self):

        

        cases = [

            (TEST_SECRET, TEST_SECRET, None),

            (TEST_SECRET, MASKED_TEST_SECRET2, None),

            (TEST_SECRET, None, TEST_SECRET),

            (TEST_SECRET, None, MASKED_TEST_SECRET2),

            (MASKED_TEST_SECRET1, TEST_SECRET, None),

            (MASKED_TEST_SECRET1, MASKED_TEST_SECRET2, None),

            (MASKED_TEST_SECRET1, None, TEST_SECRET),

            (MASKED_TEST_SECRET1, None, MASKED_TEST_SECRET2),

        ]

        for args in cases:

            with self.subTest(args=args):

                cookie, post_token, meta_token = args

                req = self._get_POST_csrf_cookie_request(

                    cookie=cookie,

                    post_token=post_token,

                    meta_token=meta_token,

                )

                mw = CsrfViewMiddleware(token_view)

                mw.process_request(req)

                resp = mw.process_view(req, token_view, (), {})

                self.assertIsNone(resp)



    def test_set_cookie_called_only_once(self):

        

        req = self._get_POST_request_with_token()

        resp = ensured_and_protected_view(req)

        self.assertContains(resp, "OK")

        csrf_cookie = self._read_csrf_cookie(req, resp)

        self.assertEqual(csrf_cookie, TEST_SECRET)

                                                                         

        cookies_set = self._get_cookies_set(req, resp)

        self.assertEqual(cookies_set, [TEST_SECRET])



    def test_invalid_cookie_replaced_on_GET(self):

        

        req = self._get_request(cookie="badvalue")

        resp = protected_view(req)

        self.assertContains(resp, "OK")

        csrf_cookie = self._read_csrf_cookie(req, resp)

        self.assertTrue(csrf_cookie, msg="No CSRF cookie was sent.")

        self.assertEqual(len(csrf_cookie), CSRF_SECRET_LENGTH)



    def test_valid_secret_not_replaced_on_GET(self):

        

        cases = [

            TEST_SECRET,

            MASKED_TEST_SECRET1,

        ]

        for cookie in cases:

            with self.subTest(cookie=cookie):

                req = self._get_request(cookie=cookie)

                resp = protected_view(req)

                self.assertContains(resp, "OK")

                csrf_cookie = self._read_csrf_cookie(req, resp)

                self.assertFalse(csrf_cookie, msg="A CSRF cookie was sent.")



    def test_masked_secret_accepted_and_replaced(self):

        

        req = self._get_POST_request_with_token(cookie=MASKED_TEST_SECRET1)

        mw = CsrfViewMiddleware(token_view)

        mw.process_request(req)

        resp = mw.process_view(req, token_view, (), {})

        self.assertIsNone(resp)

        resp = mw(req)

        csrf_cookie = self._read_csrf_cookie(req, resp)

        self.assertEqual(csrf_cookie, TEST_SECRET)

        self._check_token_present(resp, csrf_cookie)



    def test_bare_secret_accepted_and_not_replaced(self):

        

        req = self._get_POST_request_with_token(cookie=TEST_SECRET)

        mw = CsrfViewMiddleware(token_view)

        mw.process_request(req)

        resp = mw.process_view(req, token_view, (), {})

        self.assertIsNone(resp)

        resp = mw(req)

        csrf_cookie = self._read_csrf_cookie(req, resp)

        self.assertEqual(csrf_cookie, TEST_SECRET)

        self._check_token_present(resp, csrf_cookie)



    @override_settings(

        ALLOWED_HOSTS=["www.example.com"],

        CSRF_COOKIE_DOMAIN=".example.com",

        USE_X_FORWARDED_PORT=True,

    )

    def test_https_good_referer_behind_proxy(self):

        

        self._test_https_good_referer_behind_proxy()



    @override_settings(

        ALLOWED_HOSTS=["www.example.com"], CSRF_COOKIE_DOMAIN=".example.com"

    )

    def test_https_good_referer_matches_cookie_domain(self):

        

        self._test_https_good_referer_matches_cookie_domain()



    @override_settings(

        ALLOWED_HOSTS=["www.example.com"], CSRF_COOKIE_DOMAIN=".example.com"

    )

    def test_https_good_referer_matches_cookie_domain_with_different_port(self):

        

        self._test_https_good_referer_matches_cookie_domain_with_different_port()



    @override_settings(CSRF_COOKIE_DOMAIN=".example.com", DEBUG=True)

    def test_https_reject_insecure_referer(self):

        

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_REFERER"] = "http://example.com/"

        req.META["SERVER_PORT"] = "443"

        mw = CsrfViewMiddleware(post_form_view)

        self._check_referer_rejects(mw, req)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertContains(

            response,

            "Referer checking failed - Referer is insecure while host is secure.",

            status_code=403,

        )





@override_settings(CSRF_USE_SESSIONS=True, CSRF_COOKIE_DOMAIN=None)

class CsrfViewMiddlewareUseSessionsTests(CsrfViewMiddlewareTestMixin, SimpleTestCase):

    



    def _set_csrf_cookie(self, req, cookie):

        req.session[CSRF_SESSION_KEY] = cookie



    def _read_csrf_cookie(self, req, resp=None):

        

        if CSRF_SESSION_KEY not in req.session:

            return False

        return req.session[CSRF_SESSION_KEY]



    def _get_cookies_set(self, req, resp):

        return req.session._cookies_set



    def test_no_session_on_request(self):

        msg = (

            "CSRF_USE_SESSIONS is enabled, but request.session is not set. "

            "SessionMiddleware must appear before CsrfViewMiddleware in MIDDLEWARE."

        )

        with self.assertRaisesMessage(ImproperlyConfigured, msg):

            mw = CsrfViewMiddleware(lambda req: HttpResponse())

            mw.process_request(HttpRequest())



    def test_masked_unmasked_combinations(self):

        

        cases = [

                                                                       

            (MASKED_TEST_SECRET1, TEST_SECRET, None),

            (MASKED_TEST_SECRET1, MASKED_TEST_SECRET2, None),

            (MASKED_TEST_SECRET1, None, TEST_SECRET),

            (MASKED_TEST_SECRET1, None, MASKED_TEST_SECRET2),

        ]

        for args in cases:

            with self.subTest(args=args):

                cookie, post_token, meta_token = args

                req = self._get_POST_csrf_cookie_request(

                    cookie=cookie,

                    post_token=post_token,

                    meta_token=meta_token,

                )

                mw = CsrfViewMiddleware(token_view)

                mw.process_request(req)

                resp = mw.process_view(req, token_view, (), {})

                self.assertIsNone(resp)



    def test_process_response_get_token_used(self):

        

        req = self._get_request()

        ensure_csrf_cookie_view(req)

        csrf_cookie = self._read_csrf_cookie(req)

        self.assertTrue(csrf_cookie)



    def test_session_modify(self):

        

        req = self._get_request()

        mw = CsrfViewMiddleware(ensure_csrf_cookie_view)

        mw.process_view(req, ensure_csrf_cookie_view, (), {})

        mw(req)

        csrf_cookie = self._read_csrf_cookie(req)

        self.assertTrue(csrf_cookie)

        req.session.modified = False

        mw.process_view(req, ensure_csrf_cookie_view, (), {})

        mw(req)

        self.assertFalse(req.session.modified)



    def test_ensures_csrf_cookie_with_middleware(self):

        

        req = self._get_request()

        mw = CsrfViewMiddleware(ensure_csrf_cookie_view)

        mw.process_view(req, ensure_csrf_cookie_view, (), {})

        mw(req)

        csrf_cookie = self._read_csrf_cookie(req)

        self.assertTrue(csrf_cookie)



    @override_settings(

        ALLOWED_HOSTS=["www.example.com"],

        SESSION_COOKIE_DOMAIN=".example.com",

        USE_X_FORWARDED_PORT=True,

        DEBUG=True,

    )

    def test_https_good_referer_behind_proxy(self):

        

        self._test_https_good_referer_behind_proxy()



    @override_settings(

        ALLOWED_HOSTS=["www.example.com"], SESSION_COOKIE_DOMAIN=".example.com"

    )

    def test_https_good_referer_matches_cookie_domain(self):

        

        self._test_https_good_referer_matches_cookie_domain()



    @override_settings(

        ALLOWED_HOSTS=["www.example.com"], SESSION_COOKIE_DOMAIN=".example.com"

    )

    def test_https_good_referer_matches_cookie_domain_with_different_port(self):

        

        self._test_https_good_referer_matches_cookie_domain_with_different_port()



    @override_settings(SESSION_COOKIE_DOMAIN=".example.com", DEBUG=True)

    def test_https_reject_insecure_referer(self):

        

        req = self._get_POST_request_with_token()

        req._is_secure_override = True

        req.META["HTTP_REFERER"] = "http://example.com/"

        req.META["SERVER_PORT"] = "443"

        mw = CsrfViewMiddleware(post_form_view)

        response = mw.process_view(req, post_form_view, (), {})

        self.assertContains(

            response,

            "Referer checking failed - Referer is insecure while host is secure.",

            status_code=403,

        )





@override_settings(ROOT_URLCONF="csrf_tests.csrf_token_error_handler_urls", DEBUG=False)

class CsrfInErrorHandlingViewsTests(CsrfFunctionTestMixin, SimpleTestCase):

    def test_csrf_token_on_404_stays_constant(self):

        response = self.client.get("/does not exist/")

                                                    

        self.assertEqual(response.status_code, 599)

        response.charset = "ascii"

        token1 = response.text

        response = self.client.get("/does not exist/")

        self.assertEqual(response.status_code, 599)

        response.charset = "ascii"

        token2 = response.text

        secret2 = _unmask_cipher_token(token2)

        self.assertMaskedSecretCorrect(token1, secret2)

