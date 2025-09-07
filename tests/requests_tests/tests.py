import copy

from io import BytesIO

from itertools import chain

from urllib.parse import urlencode



from django.core.exceptions import BadRequest, DisallowedHost

from django.core.files.uploadedfile import InMemoryUploadedFile

from django.core.files.uploadhandler import MemoryFileUploadHandler

from django.core.handlers.wsgi import LimitedStream, WSGIRequest

from django.http import (

    HttpHeaders,

    HttpRequest,

    RawPostDataException,

    UnreadablePostError,

)

from django.http.multipartparser import MAX_TOTAL_HEADER_SIZE, MultiPartParserError

from django.http.request import split_domain_port

from django.test import RequestFactory, SimpleTestCase, override_settings

from django.test.client import BOUNDARY, MULTIPART_CONTENT, FakePayload





class ErrorFileUploadHandler(MemoryFileUploadHandler):

    def handle_raw_input(

        self, input_data, META, content_length, boundary, encoding=None

    ):

        raise ValueError





class CustomFileUploadHandler(MemoryFileUploadHandler):

    def handle_raw_input(

        self, input_data, META, content_length, boundary, encoding=None

    ):

        return ("_POST", "_FILES")





class RequestsTests(SimpleTestCase):

    def test_httprequest(self):

        request = HttpRequest()

        self.assertEqual(list(request.GET), [])

        self.assertEqual(list(request.POST), [])

        self.assertEqual(list(request.COOKIES), [])

        self.assertEqual(list(request.META), [])



                                             

        self.assertEqual(request.GET.urlencode(), "")

        self.assertEqual(request.POST.urlencode(), "")



                                            

        self.assertEqual(request.FILES.getlist("foo"), [])



        self.assertIsNone(request.content_type)

        self.assertIsNone(request.content_params)



    def test_httprequest_full_path(self):

        request = HttpRequest()

        request.path_info = "/;some/?awful/=path/foo:bar/"

        request.path = "/prefix" + request.path_info

        request.META["QUERY_STRING"] = ";some=query&+query=string"

        expected = "/%3Bsome/%3Fawful/%3Dpath/foo:bar/?;some=query&+query=string"

        self.assertEqual(request.get_full_path_info(), expected)

        self.assertEqual(request.get_full_path(), "/prefix" + expected)



    def test_httprequest_full_path_with_query_string_and_fragment(self):

        request = HttpRequest()

        request.path_info = "/foo#bar"

        request.path = "/prefix" + request.path_info

        request.META["QUERY_STRING"] = "baz#quux"

        self.assertEqual(request.get_full_path_info(), "/foo%23bar?baz#quux")

        self.assertEqual(request.get_full_path(), "/prefix/foo%23bar?baz#quux")



    def test_httprequest_repr(self):

        request = HttpRequest()

        request.path = "/somepath/"

        request.method = "GET"

        request.GET = {"get-key": "get-value"}

        request.POST = {"post-key": "post-value"}

        request.COOKIES = {"post-key": "post-value"}

        request.META = {"post-key": "post-value"}

        self.assertEqual(repr(request), "<HttpRequest: GET '/somepath/'>")



    def test_httprequest_repr_invalid_method_and_path(self):

        request = HttpRequest()

        self.assertEqual(repr(request), "<HttpRequest>")

        request = HttpRequest()

        request.method = "GET"

        self.assertEqual(repr(request), "<HttpRequest>")

        request = HttpRequest()

        request.path = ""

        self.assertEqual(repr(request), "<HttpRequest>")



    def test_wsgirequest(self):

        request = WSGIRequest(

            {

                "PATH_INFO": "bogus",

                "REQUEST_METHOD": "bogus",

                "CONTENT_TYPE": "text/html; charset=utf8",

                "wsgi.input": BytesIO(b""),

            }

        )

        self.assertEqual(list(request.GET), [])

        self.assertEqual(list(request.POST), [])

        self.assertEqual(list(request.COOKIES), [])

        self.assertEqual(

            set(request.META),

            {

                "PATH_INFO",

                "REQUEST_METHOD",

                "SCRIPT_NAME",

                "CONTENT_TYPE",

                "wsgi.input",

            },

        )

        self.assertEqual(request.META["PATH_INFO"], "bogus")

        self.assertEqual(request.META["REQUEST_METHOD"], "bogus")

        self.assertEqual(request.META["SCRIPT_NAME"], "")

        self.assertEqual(request.content_type, "text/html")

        self.assertEqual(request.content_params, {"charset": "utf8"})



    def test_wsgirequest_with_script_name(self):

        

                             

        request = WSGIRequest(

            {

                "PATH_INFO": "/somepath/",

                "SCRIPT_NAME": "/PREFIX/",

                "REQUEST_METHOD": "get",

                "wsgi.input": BytesIO(b""),

            }

        )

        self.assertEqual(request.path, "/PREFIX/somepath/")

                                

        request = WSGIRequest(

            {

                "PATH_INFO": "/somepath/",

                "SCRIPT_NAME": "/PREFIX",

                "REQUEST_METHOD": "get",

                "wsgi.input": BytesIO(b""),

            }

        )

        self.assertEqual(request.path, "/PREFIX/somepath/")



    def test_wsgirequest_script_url_double_slashes(self):

        

        request = WSGIRequest(

            {

                "SCRIPT_URL": "/mst/milestones//accounts/login//help",

                "PATH_INFO": "/milestones/accounts/login/help",

                "REQUEST_METHOD": "get",

                "wsgi.input": BytesIO(b""),

            }

        )

        self.assertEqual(request.path, "/mst/milestones/accounts/login/help")

        self.assertEqual(request.META["SCRIPT_NAME"], "/mst")



    def test_wsgirequest_with_force_script_name(self):

        

        with override_settings(FORCE_SCRIPT_NAME="/FORCED_PREFIX/"):

            request = WSGIRequest(

                {

                    "PATH_INFO": "/somepath/",

                    "SCRIPT_NAME": "/PREFIX/",

                    "REQUEST_METHOD": "get",

                    "wsgi.input": BytesIO(b""),

                }

            )

            self.assertEqual(request.path, "/FORCED_PREFIX/somepath/")



    def test_wsgirequest_path_with_force_script_name_trailing_slash(self):

        

                             

        with override_settings(FORCE_SCRIPT_NAME="/FORCED_PREFIX/"):

            request = WSGIRequest(

                {

                    "PATH_INFO": "/somepath/",

                    "REQUEST_METHOD": "get",

                    "wsgi.input": BytesIO(b""),

                }

            )

            self.assertEqual(request.path, "/FORCED_PREFIX/somepath/")

                                

        with override_settings(FORCE_SCRIPT_NAME="/FORCED_PREFIX"):

            request = WSGIRequest(

                {

                    "PATH_INFO": "/somepath/",

                    "REQUEST_METHOD": "get",

                    "wsgi.input": BytesIO(b""),

                }

            )

            self.assertEqual(request.path, "/FORCED_PREFIX/somepath/")



    def test_wsgirequest_repr(self):

        request = WSGIRequest({"REQUEST_METHOD": "get", "wsgi.input": BytesIO(b"")})

        self.assertEqual(repr(request), "<WSGIRequest: GET '/'>")

        request = WSGIRequest(

            {

                "PATH_INFO": "/somepath/",

                "REQUEST_METHOD": "get",

                "wsgi.input": BytesIO(b""),

            }

        )

        request.GET = {"get-key": "get-value"}

        request.POST = {"post-key": "post-value"}

        request.COOKIES = {"post-key": "post-value"}

        request.META = {"post-key": "post-value"}

        self.assertEqual(repr(request), "<WSGIRequest: GET '/somepath/'>")



    def test_wsgirequest_path_info(self):

        def wsgi_str(path_info, encoding="utf-8"):

            path_info = path_info.encode(

                encoding

            )                                               

            path_info = path_info.decode(

                "iso-8859-1"

            )                                                  

            return path_info



                               

        request = WSGIRequest(

            {

                "PATH_INFO": wsgi_str("/سلام/"),

                "REQUEST_METHOD": "get",

                "wsgi.input": BytesIO(b""),

            }

        )

        self.assertEqual(request.path, "/سلام/")



                                                                             

        request = WSGIRequest(

            {

                "PATH_INFO": wsgi_str("/café/", encoding="iso-8859-1"),

                "REQUEST_METHOD": "get",

                "wsgi.input": BytesIO(b""),

            }

        )

                                                                               

                                           

        self.assertEqual(request.path, "/caf%E9/")



    def test_wsgirequest_copy(self):

        request = WSGIRequest({"REQUEST_METHOD": "get", "wsgi.input": BytesIO(b"")})

        request_copy = copy.copy(request)

        self.assertIs(request_copy.environ, request.environ)



    def test_limited_stream(self):

                                      

        stream = LimitedStream(BytesIO(b"test"), 2)

        self.assertEqual(stream.read(), b"te")

                                        

        self.assertEqual(stream.read(), b"")



                                                                          

        stream = LimitedStream(BytesIO(b"test"), 2)

        self.assertEqual(stream.read(5), b"te")

                                        

        self.assertEqual(stream.readline(5), b"")



                                         

        stream = LimitedStream(BytesIO(b"12345678"), 8)

        self.assertEqual(stream.read(5), b"12345")

        self.assertEqual(stream.read(5), b"678")

                                        

        self.assertEqual(stream.readline(5), b"")



                                  

        stream = LimitedStream(BytesIO(b"1234\n5678\nabcd\nefgh\nijkl"), 24)

                                           

        self.assertEqual(stream.readline(), b"1234\n")

                                                      

        self.assertEqual(stream.readline(2), b"56")

                                           

        self.assertEqual(stream.readline(), b"78\n")

                                                                               

        self.assertEqual(stream.readline(6), b"abcd\n")

                                                                     

        self.assertEqual(stream.readline(4), b"efgh")

                                                 

        self.assertEqual(stream.readline(), b"\n")

                               

        self.assertEqual(stream.readline(), b"ijkl")



                               

                                                                 

                                                                     

                                                     

        stream = LimitedStream(BytesIO(b"1234\nabcdef"), 9)

        self.assertEqual(stream.readline(10), b"1234\n")

        self.assertEqual(stream.readline(3), b"abc")

                                             

        self.assertEqual(stream.readline(3), b"d")

                                        

        self.assertEqual(stream.readline(2), b"")



                                                 

        stream = LimitedStream(BytesIO(b"1234\nabcdef"), 9)

        self.assertEqual(stream.read(6), b"1234\na")

        self.assertEqual(stream.read(2), b"bc")

        self.assertEqual(stream.read(2), b"d")

        self.assertEqual(stream.read(2), b"")

        self.assertEqual(stream.read(), b"")



    def test_stream_read(self):

        payload = FakePayload("name=value")

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "application/x-www-form-urlencoded",

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            },

        )

        self.assertEqual(request.read(), b"name=value")



    def test_stream_readline(self):

        payload = FakePayload("name=value\nother=string")

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "application/x-www-form-urlencoded",

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            },

        )

        self.assertEqual(request.readline(), b"name=value\n")

        self.assertEqual(request.readline(), b"other=string")



    def test_read_after_value(self):

        

        payload = FakePayload("name=value")

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "application/x-www-form-urlencoded",

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        self.assertEqual(request.POST, {"name": ["value"]})

        self.assertEqual(request.body, b"name=value")

        self.assertEqual(request.read(), b"name=value")



    def test_value_after_read(self):

        

        payload = FakePayload("name=value")

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "application/x-www-form-urlencoded",

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        self.assertEqual(request.read(2), b"na")

        with self.assertRaises(RawPostDataException):

            request.body

        self.assertEqual(request.POST, {})



    def test_non_ascii_POST(self):

        payload = FakePayload(urlencode({"key": "España"}))

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_LENGTH": len(payload),

                "CONTENT_TYPE": "application/x-www-form-urlencoded",

                "wsgi.input": payload,

            }

        )

        self.assertEqual(request.POST, {"key": ["España"]})



    def test_non_utf8_charset_POST_bad_request(self):

        payload = FakePayload(urlencode({"key": "España".encode("latin-1")}))

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_LENGTH": len(payload),

                "CONTENT_TYPE": "application/x-www-form-urlencoded; charset=iso-8859-1",

                "wsgi.input": payload,

            }

        )

        msg = (

            "HTTP requests with the 'application/x-www-form-urlencoded' content type "

            "must be UTF-8 encoded."

        )

        with self.assertRaisesMessage(BadRequest, msg):

            request.POST

        with self.assertRaisesMessage(BadRequest, msg):

            request.FILES



    def test_utf8_charset_POST(self):

        for charset in ["utf-8", "UTF-8"]:

            with self.subTest(charset=charset):

                payload = FakePayload(urlencode({"key": "España"}))

                request = WSGIRequest(

                    {

                        "REQUEST_METHOD": "POST",

                        "CONTENT_LENGTH": len(payload),

                        "CONTENT_TYPE": (

                            f"application/x-www-form-urlencoded; charset={charset}"

                        ),

                        "wsgi.input": payload,

                    }

                )

                self.assertEqual(request.POST, {"key": ["España"]})



    def test_body_after_POST_multipart_form_data(self):

        

                                                                       

                                                                            

                                                                

        payload = FakePayload(

            "\r\n".join(

                [

                    "--boundary",

                    'Content-Disposition: form-data; name="name"',

                    "",

                    "value",

                    "--boundary--",

                ]

            )

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "multipart/form-data; boundary=boundary",

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        self.assertEqual(request.POST, {"name": ["value"]})

        with self.assertRaises(RawPostDataException):

            request.body



    def test_malformed_multipart_header(self):

        for header in [

            'Content-Disposition : form-data; name="name"',

            'Content-Disposition:form-data; name="name"',

            'Content-Disposition :form-data; name="name"',

        ]:

            with self.subTest(header):

                payload = FakePayload(

                    "\r\n".join(

                        [

                            "--boundary",

                            header,

                            "",

                            "value",

                            "--boundary--",

                        ]

                    )

                )

                request = WSGIRequest(

                    {

                        "REQUEST_METHOD": "POST",

                        "CONTENT_TYPE": "multipart/form-data; boundary=boundary",

                        "CONTENT_LENGTH": len(payload),

                        "wsgi.input": payload,

                    }

                )

                self.assertEqual(request.POST, {"name": ["value"]})



    def test_body_after_POST_multipart_related(self):

        

                      

                                                                           

                                                                            

                   

        payload_data = b"\r\n".join(

            [

                b"--boundary",

                b'Content-ID: id; name="name"',

                b"",

                b"value",

                b"--boundary--",

            ]

        )

        payload = FakePayload(payload_data)

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "multipart/related; boundary=boundary",

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        self.assertEqual(request.POST, {})

        self.assertEqual(request.body, payload_data)



    def test_POST_multipart_with_content_length_zero(self):

        

                                                                               

                                                                           

        payload = FakePayload(

            "\r\n".join(

                [

                    "--boundary",

                    'Content-Disposition: form-data; name="name"',

                    "",

                    "value",

                    "--boundary--",

                ]

            )

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "multipart/form-data; boundary=boundary",

                "CONTENT_LENGTH": 0,

                "wsgi.input": payload,

            }

        )

        self.assertEqual(request.POST, {})



    @override_settings(

        FILE_UPLOAD_HANDLERS=["requests_tests.tests.ErrorFileUploadHandler"]

    )

    def test_POST_multipart_handler_error(self):

        payload = FakePayload(

            "\r\n".join(

                [

                    f"--{BOUNDARY}",

                    'Content-Disposition: form-data; name="name"',

                    "",

                    "value",

                    f"--{BOUNDARY}--",

                ]

            )

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": MULTIPART_CONTENT,

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        with self.assertRaises(ValueError):

            request.POST



    @override_settings(

        FILE_UPLOAD_HANDLERS=["requests_tests.tests.CustomFileUploadHandler"]

    )

    def test_POST_multipart_handler_parses_input(self):

        payload = FakePayload(

            "\r\n".join(

                [

                    f"--{BOUNDARY}",

                    'Content-Disposition: form-data; name="name"',

                    "",

                    "value",

                    f"--{BOUNDARY}--",

                ]

            )

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": MULTIPART_CONTENT,

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        self.assertEqual(request.POST, "_POST")

        self.assertEqual(request.FILES, "_FILES")



    def test_request_methods_with_content(self):

        for method in ["GET", "PUT", "DELETE"]:

            with self.subTest(method=method):

                payload = FakePayload(urlencode({"key": "value"}))

                request = WSGIRequest(

                    {

                        "REQUEST_METHOD": method,

                        "CONTENT_LENGTH": len(payload),

                        "CONTENT_TYPE": "application/x-www-form-urlencoded",

                        "wsgi.input": payload,

                    }

                )

                self.assertEqual(request.POST, {})



    def test_POST_content_type_json(self):

        payload = FakePayload(

            "\r\n".join(

                [

                    '{"pk": 1, "model": "store.book", "fields": {"name": "Mostly Ha',

                    'rmless", "author": ["Douglas", Adams"]}}',

                ]

            )

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "application/json",

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        self.assertEqual(request.POST, {})

        self.assertEqual(request.FILES, {})



    _json_payload = [

        'Content-Disposition: form-data; name="JSON"',

        "Content-Type: application/json",

        "",

        '{"pk": 1, "model": "store.book", "fields": {"name": "Mostly Harmless", '

        '"author": ["Douglas", Adams"]}}',

    ]



    def test_POST_form_data_json(self):

        payload = FakePayload(

            "\r\n".join([f"--{BOUNDARY}", *self._json_payload, f"--{BOUNDARY}--"])

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": MULTIPART_CONTENT,

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        self.assertEqual(

            request.POST,

            {

                "JSON": [

                    '{"pk": 1, "model": "store.book", "fields": {"name": "Mostly '

                    'Harmless", "author": ["Douglas", Adams"]}}'

                ],

            },

        )



    def test_POST_multipart_json(self):

        payload = FakePayload(

            "\r\n".join(

                [

                    f"--{BOUNDARY}",

                    'Content-Disposition: form-data; name="name"',

                    "",

                    "value",

                    f"--{BOUNDARY}",

                    *self._json_payload,

                    f"--{BOUNDARY}--",

                ]

            )

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": MULTIPART_CONTENT,

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        self.assertEqual(

            request.POST,

            {

                "name": ["value"],

                "JSON": [

                    '{"pk": 1, "model": "store.book", "fields": {"name": "Mostly '

                    'Harmless", "author": ["Douglas", Adams"]}}'

                ],

            },

        )



    def test_POST_multipart_json_csv(self):

        payload = FakePayload(

            "\r\n".join(

                [

                    f"--{BOUNDARY}",

                    'Content-Disposition: form-data; name="name"',

                    "",

                    "value",

                    f"--{BOUNDARY}",

                    *self._json_payload,

                    f"--{BOUNDARY}",

                    'Content-Disposition: form-data; name="CSV"',

                    "Content-Type: text/csv",

                    "",

                    "Framework,ID.Django,1.Flask,2.",

                    f"--{BOUNDARY}--",

                ]

            )

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": MULTIPART_CONTENT,

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        self.assertEqual(

            request.POST,

            {

                "name": ["value"],

                "JSON": [

                    '{"pk": 1, "model": "store.book", "fields": {"name": "Mostly '

                    'Harmless", "author": ["Douglas", Adams"]}}'

                ],

                "CSV": ["Framework,ID.Django,1.Flask,2."],

            },

        )



    def test_POST_multipart_with_file(self):

        payload = FakePayload(

            "\r\n".join(

                [

                    f"--{BOUNDARY}",

                    'Content-Disposition: form-data; name="name"',

                    "",

                    "value",

                    f"--{BOUNDARY}",

                    *self._json_payload,

                    f"--{BOUNDARY}",

                    'Content-Disposition: form-data; name="File"; filename="test.csv"',

                    "Content-Type: application/octet-stream",

                    "",

                    "Framework,ID",

                    "Django,1",

                    "Flask,2",

                    f"--{BOUNDARY}--",

                ]

            )

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": MULTIPART_CONTENT,

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        self.assertEqual(

            request.POST,

            {

                "name": ["value"],

                "JSON": [

                    '{"pk": 1, "model": "store.book", "fields": {"name": "Mostly '

                    'Harmless", "author": ["Douglas", Adams"]}}'

                ],

            },

        )

        self.assertEqual(len(request.FILES), 1)

        self.assertIsInstance((request.FILES["File"]), InMemoryUploadedFile)



    def test_base64_invalid_encoding(self):

        payload = FakePayload(

            "\r\n".join(

                [

                    f"--{BOUNDARY}",

                    'Content-Disposition: form-data; name="file"; filename="test.txt"',

                    "Content-Type: application/octet-stream",

                    "Content-Transfer-Encoding: base64",

                    "",

                    f"\r\nZsg£\r\n--{BOUNDARY}--",

                ]

            )

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": MULTIPART_CONTENT,

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        msg = "Could not decode base64 data."

        with self.assertRaisesMessage(MultiPartParserError, msg):

            request.POST



    def test_POST_binary_only(self):

        payload = b"\r\n\x01\x00\x00\x00ab\x00\x00\xcd\xcc,@"

        environ = {

            "REQUEST_METHOD": "POST",

            "CONTENT_TYPE": "application/octet-stream",

            "CONTENT_LENGTH": len(payload),

            "wsgi.input": BytesIO(payload),

        }

        request = WSGIRequest(environ)

        self.assertEqual(request.POST, {})

        self.assertEqual(request.FILES, {})

        self.assertEqual(request.body, payload)



                                                   

        environ.update({"CONTENT_TYPE": "", "wsgi.input": BytesIO(payload)})

        request = WSGIRequest(environ)

        self.assertEqual(request.POST, {})

        self.assertEqual(request.FILES, {})

        self.assertEqual(request.body, payload)



    def test_read_by_lines(self):

        payload = FakePayload("name=value")

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "application/x-www-form-urlencoded",

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        self.assertEqual(list(request), [b"name=value"])



    def test_POST_after_body_read(self):

        

        payload = FakePayload("name=value")

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "application/x-www-form-urlencoded",

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        request.body            

        self.assertEqual(request.POST, {"name": ["value"]})



    def test_POST_after_body_read_and_stream_read(self):

        

        payload = FakePayload("name=value")

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "application/x-www-form-urlencoded",

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        request.body            

        self.assertEqual(request.read(1), b"n")

        self.assertEqual(request.POST, {"name": ["value"]})



    def test_multipart_post_field_with_base64(self):

        payload = FakePayload(

            "\r\n".join(

                [

                    f"--{BOUNDARY}",

                    'Content-Disposition: form-data; name="name"',

                    "Content-Transfer-Encoding: base64",

                    "",

                    "dmFsdWU=",

                    f"--{BOUNDARY}--",

                    "",

                ]

            )

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": MULTIPART_CONTENT,

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        request.body            

        self.assertEqual(request.POST, {"name": ["value"]})



    def test_multipart_post_field_with_invalid_base64(self):

        payload = FakePayload(

            "\r\n".join(

                [

                    f"--{BOUNDARY}",

                    'Content-Disposition: form-data; name="name"',

                    "Content-Transfer-Encoding: base64",

                    "",

                    "123",

                    f"--{BOUNDARY}--",

                    "",

                ]

            )

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": MULTIPART_CONTENT,

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        request.body            

        self.assertEqual(request.POST, {"name": ["123"]})



    def test_POST_after_body_read_and_stream_read_multipart(self):

        

        payload = FakePayload(

            "\r\n".join(

                [

                    "--boundary",

                    'Content-Disposition: form-data; name="name"',

                    "",

                    "value",

                    "--boundary--" "",

                ]

            )

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "multipart/form-data; boundary=boundary",

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        request.body            

                                                     

        self.assertEqual(request.read(13), b"--boundary\r\nC")

        self.assertEqual(request.POST, {"name": ["value"]})



    def test_POST_immutable_for_multipart(self):

        

        payload = FakePayload(

            "\r\n".join(

                [

                    "--boundary",

                    'Content-Disposition: form-data; name="name"',

                    "",

                    "value",

                    "--boundary--",

                ]

            )

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "multipart/form-data; boundary=boundary",

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        self.assertFalse(request.POST._mutable)



    def test_multipart_without_boundary(self):

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "multipart/form-data;",

                "CONTENT_LENGTH": 0,

                "wsgi.input": FakePayload(),

            }

        )

        with self.assertRaisesMessage(

            MultiPartParserError, "Invalid boundary in multipart: None"

        ):

            request.POST



    def test_multipart_non_ascii_content_type(self):

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "multipart/form-data; boundary = \xe0",

                "CONTENT_LENGTH": 0,

                "wsgi.input": FakePayload(),

            }

        )

        msg = (

            "Invalid non-ASCII Content-Type in multipart: multipart/form-data; "

            "boundary = à"

        )

        with self.assertRaisesMessage(MultiPartParserError, msg):

            request.POST



    def test_multipart_with_header_fields_too_large(self):

        payload = FakePayload(

            "\r\n".join(

                [

                    "--boundary",

                    'Content-Disposition: form-data; name="name"',

                    "X-Long-Header: %s" % ("-" * (MAX_TOTAL_HEADER_SIZE + 1)),

                    "",

                    "value",

                    "--boundary--",

                ]

            )

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "multipart/form-data; boundary=boundary",

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        msg = "Request max total header size exceeded."

        with self.assertRaisesMessage(MultiPartParserError, msg):

            request.POST



    def test_POST_connection_error(self):

        



        class ExplodingBytesIO(BytesIO):

            def read(self, size=-1, /):

                raise OSError("kaboom!")



        payload = b"name=value"

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "application/x-www-form-urlencoded",

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": ExplodingBytesIO(payload),

            }

        )

        with self.assertRaises(UnreadablePostError):

            request.body



    def test_set_encoding_clears_POST(self):

        payload = FakePayload(

            "\r\n".join(

                [

                    f"--{BOUNDARY}",

                    'Content-Disposition: form-data; name="name"',

                    "",

                    "Hello Günter",

                    f"--{BOUNDARY}--",

                    "",

                ]

            )

        )

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": MULTIPART_CONTENT,

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": payload,

            }

        )

        self.assertEqual(request.POST, {"name": ["Hello Günter"]})

        request.encoding = "iso-8859-16"

                                                                      

                        

                                                                     



    def test_set_encoding_clears_GET(self):

        payload = FakePayload("")

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "GET",

                "wsgi.input": payload,

                "QUERY_STRING": "name=Hello%20G%C3%BCnter",

            }

        )

        self.assertEqual(request.GET, {"name": ["Hello Günter"]})

        request.encoding = "iso-8859-16"

        self.assertEqual(request.GET, {"name": ["Hello G\u0102\u0152nter"]})



    def test_FILES_connection_error(self):

        



        class ExplodingBytesIO(BytesIO):

            def read(self, size=-1, /):

                raise OSError("kaboom!")



        payload = b"x"

        request = WSGIRequest(

            {

                "REQUEST_METHOD": "POST",

                "CONTENT_TYPE": "multipart/form-data; boundary=foo_",

                "CONTENT_LENGTH": len(payload),

                "wsgi.input": ExplodingBytesIO(payload),

            }

        )

        with self.assertRaises(UnreadablePostError):

            request.FILES



    def test_copy(self):

        request = HttpRequest()

        request_copy = copy.copy(request)

        self.assertIs(request_copy.resolver_match, request.resolver_match)



    def test_deepcopy(self):

        request = RequestFactory().get("/")

        request.session = {}

        request_copy = copy.deepcopy(request)

        request.session["key"] = "value"

        self.assertEqual(request_copy.session, {})





class HostValidationTests(SimpleTestCase):

    poisoned_hosts = [

        "example.com@evil.tld",

        "example.com:dr.frankenstein@evil.tld",

        "example.com:dr.frankenstein@evil.tld:80",

        "example.com:80/badpath",

        "example.com: recovermypassword.com",

    ]



    @override_settings(

        USE_X_FORWARDED_HOST=False,

        ALLOWED_HOSTS=[

            "forward.com",

            "example.com",

            "internal.com",

            "12.34.56.78",

            "[2001:19f0:feee::dead:beef:cafe]",

            "xn--4ca9at.com",

            ".multitenant.com",

            "INSENSITIVE.com",

            "[::ffff:169.254.169.254]",

        ],

    )

    def test_http_get_host(self):

                                                

        request = HttpRequest()

        request.META = {

            "HTTP_X_FORWARDED_HOST": "forward.com",

            "HTTP_HOST": "example.com",

            "SERVER_NAME": "internal.com",

            "SERVER_PORT": 80,

        }

                                      

        self.assertEqual(request.get_host(), "example.com")



                                                   

        request = HttpRequest()

        request.META = {

            "HTTP_HOST": "example.com",

            "SERVER_NAME": "internal.com",

            "SERVER_PORT": 80,

        }

        self.assertEqual(request.get_host(), "example.com")



                                            

        request = HttpRequest()

        request.META = {

            "SERVER_NAME": "internal.com",

            "SERVER_PORT": 80,

        }

        self.assertEqual(request.get_host(), "internal.com")



                                                                            

        request = HttpRequest()

        request.META = {

            "SERVER_NAME": "internal.com",

            "SERVER_PORT": 8042,

        }

        self.assertEqual(request.get_host(), "internal.com:8042")



        legit_hosts = [

            "example.com",

            "example.com:80",

            "12.34.56.78",

            "12.34.56.78:443",

            "[2001:19f0:feee::dead:beef:cafe]",

            "[2001:19f0:feee::dead:beef:cafe]:8080",

            "xn--4ca9at.com",                        

            "anything.multitenant.com",

            "multitenant.com",

            "insensitive.com",

            "example.com.",

            "example.com.:80",

            "[::ffff:169.254.169.254]",

        ]



        for host in legit_hosts:

            request = HttpRequest()

            request.META = {

                "HTTP_HOST": host,

            }

            request.get_host()



                                                          

        for host in chain(self.poisoned_hosts, ["other.com", "example.com.."]):

            with self.assertRaises(DisallowedHost):

                request = HttpRequest()

                request.META = {

                    "HTTP_HOST": host,

                }

                request.get_host()



    @override_settings(USE_X_FORWARDED_HOST=True, ALLOWED_HOSTS=["*"])

    def test_http_get_host_with_x_forwarded_host(self):

                                                

        request = HttpRequest()

        request.META = {

            "HTTP_X_FORWARDED_HOST": "forward.com",

            "HTTP_HOST": "example.com",

            "SERVER_NAME": "internal.com",

            "SERVER_PORT": 80,

        }

                                     

        self.assertEqual(request.get_host(), "forward.com")



                                                   

        request = HttpRequest()

        request.META = {

            "HTTP_HOST": "example.com",

            "SERVER_NAME": "internal.com",

            "SERVER_PORT": 80,

        }

        self.assertEqual(request.get_host(), "example.com")



                                            

        request = HttpRequest()

        request.META = {

            "SERVER_NAME": "internal.com",

            "SERVER_PORT": 80,

        }

        self.assertEqual(request.get_host(), "internal.com")



                                                                            

        request = HttpRequest()

        request.META = {

            "SERVER_NAME": "internal.com",

            "SERVER_PORT": 8042,

        }

        self.assertEqual(request.get_host(), "internal.com:8042")



                                                          

        legit_hosts = [

            "example.com",

            "example.com:80",

            "12.34.56.78",

            "12.34.56.78:443",

            "[2001:19f0:feee::dead:beef:cafe]",

            "[2001:19f0:feee::dead:beef:cafe]:8080",

            "xn--4ca9at.com",                        

        ]



        for host in legit_hosts:

            request = HttpRequest()

            request.META = {

                "HTTP_HOST": host,

            }

            request.get_host()



        for host in self.poisoned_hosts:

            with self.assertRaises(DisallowedHost):

                request = HttpRequest()

                request.META = {

                    "HTTP_HOST": host,

                }

                request.get_host()



    @override_settings(USE_X_FORWARDED_PORT=False)

    def test_get_port(self):

        request = HttpRequest()

        request.META = {

            "SERVER_PORT": "8080",

            "HTTP_X_FORWARDED_PORT": "80",

        }

                                                   

        self.assertEqual(request.get_port(), "8080")



        request = HttpRequest()

        request.META = {

            "SERVER_PORT": "8080",

        }

        self.assertEqual(request.get_port(), "8080")



    @override_settings(USE_X_FORWARDED_PORT=True)

    def test_get_port_with_x_forwarded_port(self):

        request = HttpRequest()

        request.META = {

            "SERVER_PORT": "8080",

            "HTTP_X_FORWARDED_PORT": "80",

        }

                                                

        self.assertEqual(request.get_port(), "80")



        request = HttpRequest()

        request.META = {

            "SERVER_PORT": "8080",

        }

        self.assertEqual(request.get_port(), "8080")



    @override_settings(DEBUG=True, ALLOWED_HOSTS=[])

    def test_host_validation_in_debug_mode(self):

        

        valid_hosts = ["localhost", "subdomain.localhost", "127.0.0.1", "[::1]"]

        for host in valid_hosts:

            request = HttpRequest()

            request.META = {"HTTP_HOST": host}

            self.assertEqual(request.get_host(), host)



                                                 

        with self.assertRaises(DisallowedHost):

            request = HttpRequest()

            request.META = {"HTTP_HOST": "example.com"}

            request.get_host()



    @override_settings(ALLOWED_HOSTS=[])

    def test_get_host_suggestion_of_allowed_host(self):

        

        msg_invalid_host = "Invalid HTTP_HOST header: %r."

        msg_suggestion = msg_invalid_host + " You may need to add %r to ALLOWED_HOSTS."

        msg_suggestion2 = (

            msg_invalid_host

            + " The domain name provided is not valid according to RFC 1034/1035"

        )



        for host in [                       

            "example.com",

            "12.34.56.78",

            "[2001:19f0:feee::dead:beef:cafe]",

            "xn--4ca9at.com",                        

        ]:

            request = HttpRequest()

            request.META = {"HTTP_HOST": host}

            with self.assertRaisesMessage(

                DisallowedHost, msg_suggestion % (host, host)

            ):

                request.get_host()



        for domain, port in [                                          

            ("example.com", 80),

            ("12.34.56.78", 443),

            ("[2001:19f0:feee::dead:beef:cafe]", 8080),

        ]:

            host = "%s:%s" % (domain, port)

            request = HttpRequest()

            request.META = {"HTTP_HOST": host}

            with self.assertRaisesMessage(

                DisallowedHost, msg_suggestion % (host, domain)

            ):

                request.get_host()



        for host in self.poisoned_hosts:

            request = HttpRequest()

            request.META = {"HTTP_HOST": host}

            with self.assertRaisesMessage(DisallowedHost, msg_invalid_host % host):

                request.get_host()



        request = HttpRequest()

        request.META = {"HTTP_HOST": "invalid_hostname.com"}

        with self.assertRaisesMessage(

            DisallowedHost, msg_suggestion2 % "invalid_hostname.com"

        ):

            request.get_host()



    def test_split_domain_port(self):

        for host, expected in [

            ("<invalid>", ("", "")),

            ("<invalid>:8080", ("", "")),

            ("example.com 8080", ("", "")),

            ("example.com:invalid", ("", "")),

            ("[::1]", ("[::1]", "")),

            ("[::1]:8080", ("[::1]", "8080")),

            ("[::ffff:127.0.0.1]", ("[::ffff:127.0.0.1]", "")),

            ("[::ffff:127.0.0.1]:8080", ("[::ffff:127.0.0.1]", "8080")),

            (

                "[1851:0000:3238:DEF1:0177:0000:0000:0125]",

                ("[1851:0000:3238:def1:0177:0000:0000:0125]", ""),

            ),

            (

                "[1851:0000:3238:DEF1:0177:0000:0000:0125]:8080",

                ("[1851:0000:3238:def1:0177:0000:0000:0125]", "8080"),

            ),

            ("127.0.0.1", ("127.0.0.1", "")),

            ("127.0.0.1:8080", ("127.0.0.1", "8080")),

            ("example.com", ("example.com", "")),

            ("example.com:8080", ("example.com", "8080")),

            ("example.com.", ("example.com", "")),

            ("example.com.:8080", ("example.com", "8080")),

            ("xn--n28h.test", ("xn--n28h.test", "")),

            ("xn--n28h.test:8080", ("xn--n28h.test", "8080")),

            ("subdomain.example.com", ("subdomain.example.com", "")),

            ("subdomain.example.com:8080", ("subdomain.example.com", "8080")),

        ]:

            with self.subTest(host=host):

                self.assertEqual(split_domain_port(host), expected)





class BuildAbsoluteURITests(SimpleTestCase):

    factory = RequestFactory()



    def test_absolute_url(self):

        request = HttpRequest()

        url = "https://www.example.com/asdf"

        self.assertEqual(request.build_absolute_uri(location=url), url)



    def test_host_retrieval(self):

        request = HttpRequest()

        request.get_host = lambda: "www.example.com"

        request.path = ""

        self.assertEqual(

            request.build_absolute_uri(location="/path/with:colons"),

            "http://www.example.com/path/with:colons",

        )



    def test_request_path_begins_with_two_slashes(self):

                                                              

        request = self.factory.get("////absolute-uri")

        tests = (

                                     

            (None, "http://testserver//absolute-uri"),

                             

            ("http://example.com/?foo=bar", "http://example.com/?foo=bar"),

                                   

            ("//example.com/?foo=bar", "http://example.com/?foo=bar"),

                           

            ("/foo/bar/", "http://testserver/foo/bar/"),

            ("/foo/./bar/", "http://testserver/foo/bar/"),

            ("/foo/../bar/", "http://testserver/bar/"),

            ("///foo/bar/", "http://testserver/foo/bar/"),

        )

        for location, expected_url in tests:

            with self.subTest(location=location):

                self.assertEqual(

                    request.build_absolute_uri(location=location), expected_url

                )





class RequestHeadersTests(SimpleTestCase):

    ENVIRON = {

                                  

        "PATH_INFO": "/somepath/",

        "REQUEST_METHOD": "get",

        "wsgi.input": BytesIO(b""),

        "SERVER_NAME": "internal.com",

        "SERVER_PORT": 80,

                                                       

        "CONTENT_TYPE": "text/html",

        "CONTENT_LENGTH": "100",

                                                 

        "HTTP_ACCEPT": "*",

        "HTTP_HOST": "example.com",

        "HTTP_USER_AGENT": "python-requests/1.2.0",

    }



    def test_base_request_headers(self):

        request = HttpRequest()

        request.META = self.ENVIRON

        self.assertEqual(

            dict(request.headers),

            {

                "Content-Type": "text/html",

                "Content-Length": "100",

                "Accept": "*",

                "Host": "example.com",

                "User-Agent": "python-requests/1.2.0",

            },

        )



    def test_wsgi_request_headers(self):

        request = WSGIRequest(self.ENVIRON)

        self.assertEqual(

            dict(request.headers),

            {

                "Content-Type": "text/html",

                "Content-Length": "100",

                "Accept": "*",

                "Host": "example.com",

                "User-Agent": "python-requests/1.2.0",

            },

        )



    def test_wsgi_request_headers_getitem(self):

        request = WSGIRequest(self.ENVIRON)

        self.assertEqual(request.headers["User-Agent"], "python-requests/1.2.0")

        self.assertEqual(request.headers["user-agent"], "python-requests/1.2.0")

        self.assertEqual(request.headers["user_agent"], "python-requests/1.2.0")

        self.assertEqual(request.headers["Content-Type"], "text/html")

        self.assertEqual(request.headers["Content-Length"], "100")



    def test_wsgi_request_headers_get(self):

        request = WSGIRequest(self.ENVIRON)

        self.assertEqual(request.headers.get("User-Agent"), "python-requests/1.2.0")

        self.assertEqual(request.headers.get("user-agent"), "python-requests/1.2.0")

        self.assertEqual(request.headers.get("Content-Type"), "text/html")

        self.assertEqual(request.headers.get("Content-Length"), "100")





class HttpHeadersTests(SimpleTestCase):

    def test_basic(self):

        environ = {

            "CONTENT_TYPE": "text/html",

            "CONTENT_LENGTH": "100",

            "HTTP_HOST": "example.com",

        }

        headers = HttpHeaders(environ)

        self.assertEqual(sorted(headers), ["Content-Length", "Content-Type", "Host"])

        self.assertEqual(

            headers,

            {

                "Content-Type": "text/html",

                "Content-Length": "100",

                "Host": "example.com",

            },

        )



    def test_parse_header_name(self):

        tests = (

            ("PATH_INFO", None),

            ("HTTP_ACCEPT", "Accept"),

            ("HTTP_USER_AGENT", "User-Agent"),

            ("HTTP_X_FORWARDED_PROTO", "X-Forwarded-Proto"),

            ("CONTENT_TYPE", "Content-Type"),

            ("CONTENT_LENGTH", "Content-Length"),

        )

        for header, expected in tests:

            with self.subTest(header=header):

                self.assertEqual(HttpHeaders.parse_header_name(header), expected)

