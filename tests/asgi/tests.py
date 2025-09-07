import asyncio

import sys

import tempfile

import threading

import time

from pathlib import Path

from unittest.mock import patch



from asgiref.sync import sync_to_async

from asgiref.testing import ApplicationCommunicator



from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler

from django.core.asgi import get_asgi_application

from django.core.exceptions import RequestDataTooBig

from django.core.handlers.asgi import ASGIHandler, ASGIRequest

from django.core.signals import request_finished, request_started

from django.db import close_old_connections

from django.http import HttpResponse, StreamingHttpResponse

from django.test import (

    AsyncRequestFactory,

    SimpleTestCase,

    ignore_warnings,

    modify_settings,

    override_settings,

)

from django.test.utils import captured_stderr

from django.urls import path

from django.utils.http import http_date

from django.views.decorators.csrf import csrf_exempt



from .urls import sync_waiter, test_filename



TEST_STATIC_ROOT = Path(__file__).parent / "project" / "static"





class SignalHandler:

    



    def __init__(self):

        super().__init__()

        self.calls = []



    def __call__(self, signal, **kwargs):

        self.calls.append({"thread": threading.current_thread(), "kwargs": kwargs})





@override_settings(ROOT_URLCONF="asgi.urls")

class ASGITest(SimpleTestCase):

    async_request_factory = AsyncRequestFactory()



    def setUp(self):

        request_started.disconnect(close_old_connections)

        self.addCleanup(request_started.connect, close_old_connections)



    async def test_get_asgi_application(self):

        

        application = get_asgi_application()

                                 

        scope = self.async_request_factory._base_scope(path="/")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request"})

                            

        response_start = await communicator.receive_output()

        self.assertEqual(response_start["type"], "http.response.start")

        self.assertEqual(response_start["status"], 200)

        self.assertEqual(

            set(response_start["headers"]),

            {

                (b"Content-Length", b"12"),

                (b"Content-Type", b"text/html; charset=utf-8"),

            },

        )

        response_body = await communicator.receive_output()

        self.assertEqual(response_body["type"], "http.response.body")

        self.assertEqual(response_body["body"], b"Hello World!")

                                           

        await communicator.wait()



    async def test_asgi_cookies(self):

        application = get_asgi_application()

        scope = self.async_request_factory._base_scope(path="/cookie/")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request"})

        response_start = await communicator.receive_output()

        self.assertIn((b"Set-Cookie", b"key=value; Path=/"), response_start["headers"])

                                           

        await communicator.wait()



                                                                           

                                                                      

                                                             

                                                                       

                                                                            

           

    @ignore_warnings(module="django.http.response")

    async def test_file_response(self):

        

        application = get_asgi_application()

                                 

        scope = self.async_request_factory._base_scope(path="/file/")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request"})

                               

        with open(test_filename, "rb") as test_file:

            test_file_contents = test_file.read()

                            

        with captured_stderr():

            response_start = await communicator.receive_output()

        self.assertEqual(response_start["type"], "http.response.start")

        self.assertEqual(response_start["status"], 200)

        headers = response_start["headers"]

        self.assertEqual(len(headers), 3)

        expected_headers = {

            b"Content-Length": str(len(test_file_contents)).encode("ascii"),

            b"Content-Type": b"text/x-python",

            b"Content-Disposition": b'inline; filename="urls.py"',

        }

        for key, value in headers:

            try:

                self.assertEqual(value, expected_headers[key])

            except AssertionError:

                                                                     

                            

                if sys.platform == "win32" and key == b"Content-Type":

                    self.assertEqual(value, b"text/plain")

                else:

                    raise



                               

        response_body = await communicator.receive_output()

        self.assertEqual(response_body["type"], "http.response.body")

        self.assertEqual(response_body["body"], test_file_contents)

                                           

        await communicator.wait()



    @modify_settings(INSTALLED_APPS={"append": "django.contrib.staticfiles"})

    @override_settings(

        STATIC_URL="static/",

        STATIC_ROOT=TEST_STATIC_ROOT,

        STATICFILES_DIRS=[TEST_STATIC_ROOT],

        STATICFILES_FINDERS=[

            "django.contrib.staticfiles.finders.FileSystemFinder",

        ],

    )

    async def test_static_file_response(self):

        application = ASGIStaticFilesHandler(get_asgi_application())

                                 

        scope = self.async_request_factory._base_scope(path="/static/file.txt")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request"})

                               

        file_path = TEST_STATIC_ROOT / "file.txt"

        with open(file_path, "rb") as test_file:

            test_file_contents = test_file.read()

                            

        stat = file_path.stat()

        response_start = await communicator.receive_output()

        self.assertEqual(response_start["type"], "http.response.start")

        self.assertEqual(response_start["status"], 200)

        self.assertEqual(

            set(response_start["headers"]),

            {

                (b"Content-Length", str(len(test_file_contents)).encode("ascii")),

                (b"Content-Type", b"text/plain"),

                (b"Content-Disposition", b'inline; filename="file.txt"'),

                (b"Last-Modified", http_date(stat.st_mtime).encode("ascii")),

            },

        )

        response_body = await communicator.receive_output()

        self.assertEqual(response_body["type"], "http.response.body")

        self.assertEqual(response_body["body"], test_file_contents)

                                           

        await communicator.wait()



    async def test_headers(self):

        application = get_asgi_application()

        communicator = ApplicationCommunicator(

            application,

            self.async_request_factory._base_scope(

                path="/meta/",

                headers=[

                    [b"content-type", b"text/plain; charset=utf-8"],

                    [b"content-length", b"77"],

                    [b"referer", b"Scotland"],

                    [b"referer", b"Wales"],

                ],

            ),

        )

        await communicator.send_input({"type": "http.request"})

        response_start = await communicator.receive_output()

        self.assertEqual(response_start["type"], "http.response.start")

        self.assertEqual(response_start["status"], 200)

        self.assertEqual(

            set(response_start["headers"]),

            {

                (b"Content-Length", b"19"),

                (b"Content-Type", b"text/plain; charset=utf-8"),

            },

        )

        response_body = await communicator.receive_output()

        self.assertEqual(response_body["type"], "http.response.body")

        self.assertEqual(response_body["body"], b"From Scotland,Wales")

                                          

        await communicator.wait()



    async def test_post_body(self):

        application = get_asgi_application()

        scope = self.async_request_factory._base_scope(

            method="POST",

            path="/post/",

            query_string="echo=1",

        )

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request", "body": b"Echo!"})

        response_start = await communicator.receive_output()

        self.assertEqual(response_start["type"], "http.response.start")

        self.assertEqual(response_start["status"], 200)

        response_body = await communicator.receive_output()

        self.assertEqual(response_body["type"], "http.response.body")

        self.assertEqual(response_body["body"], b"Echo!")



    async def test_create_request_error(self):

                                        

        signal_handler = SignalHandler()

        request_finished.connect(signal_handler)

        self.addCleanup(request_finished.disconnect, signal_handler)



                                                                          

        class TestASGIRequest(ASGIRequest):



            def __init__(self, scope, body_file):

                super().__init__(scope, body_file)

                raise RequestDataTooBig()



                                                  

        class TestASGIHandler(ASGIHandler):

            request_class = TestASGIRequest



        application = TestASGIHandler()

        scope = self.async_request_factory._base_scope(path="/not-important/")

        communicator = ApplicationCommunicator(application, scope)



                           

        await communicator.send_input({"type": "http.request"})

                                               

        await communicator.wait()



        self.assertEqual(len(signal_handler.calls), 1)

        self.assertNotEqual(

            signal_handler.calls[0]["thread"], threading.current_thread()

        )



    async def test_cancel_post_request_with_sync_processing(self):

        

        loop = asyncio.get_event_loop()

                                                                          

        view_started_event = asyncio.Event()

        view_finished_event = asyncio.Event()

                                                                            

        outcome = []



                                                                     

                                                                           

                                                                              

                                                                     

                                                                          

               

        @csrf_exempt

        @sync_to_async

        def post_view(request):

            try:

                loop.call_soon_threadsafe(view_started_event.set)

                time.sleep(0.1)

                                                               

                outcome.append({"request_body": request.body})

                return HttpResponse("ok")

            except Exception as e:

                outcome.append({"exception": e})

            finally:

                loop.call_soon_threadsafe(view_finished_event.set)



                                        

        class TestASGIRequest(ASGIRequest):

            urlconf = (path("post/", post_view),)



                                       

        class TestASGIHandler(ASGIHandler):

            request_class = TestASGIRequest



        application = TestASGIHandler()

        scope = self.async_request_factory._base_scope(

            method="POST",

            path="/post/",

        )

        communicator = ApplicationCommunicator(application, scope)



        await communicator.send_input({"type": "http.request", "body": b"Body data!"})



                                                                          

        await view_started_event.wait()

        await communicator.send_input({"type": "http.disconnect"})

                                            

        await view_finished_event.wait()

        with self.assertRaises(asyncio.TimeoutError):

            await communicator.receive_output()



        self.assertEqual(outcome, [{"request_body": b"Body data!"}])



    async def test_untouched_request_body_gets_closed(self):

        application = get_asgi_application()

        scope = self.async_request_factory._base_scope(method="POST", path="/post/")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request"})

        response_start = await communicator.receive_output()

        self.assertEqual(response_start["type"], "http.response.start")

        self.assertEqual(response_start["status"], 204)

        response_body = await communicator.receive_output()

        self.assertEqual(response_body["type"], "http.response.body")

        self.assertEqual(response_body["body"], b"")

                                          

        await communicator.wait()



    async def test_get_query_string(self):

        application = get_asgi_application()

        for query_string in (b"name=Andrew", "name=Andrew"):

            with self.subTest(query_string=query_string):

                scope = self.async_request_factory._base_scope(

                    path="/",

                    query_string=query_string,

                )

                communicator = ApplicationCommunicator(application, scope)

                await communicator.send_input({"type": "http.request"})

                response_start = await communicator.receive_output()

                self.assertEqual(response_start["type"], "http.response.start")

                self.assertEqual(response_start["status"], 200)

                response_body = await communicator.receive_output()

                self.assertEqual(response_body["type"], "http.response.body")

                self.assertEqual(response_body["body"], b"Hello Andrew!")

                                                  

                await communicator.wait()



    async def test_disconnect(self):

        application = get_asgi_application()

        scope = self.async_request_factory._base_scope(path="/")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.disconnect"})

        with self.assertRaises(asyncio.TimeoutError):

            await communicator.receive_output()



    async def test_disconnect_both_return(self):

                                                                        

                                              

        application = get_asgi_application()

        scope = self.async_request_factory._base_scope(path="/")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request", "body": b"some body"})

                                                                   

                                                                            

                 

        await communicator.receive_output()

                                                                           

                                                                    

                     

        await communicator.receive_output()

                                                                            

                                                                          

                

        await communicator.send_input({"type": "http.disconnect"})

                                                                            

                                                                              

                                                                            

                                                                

        await communicator.wait()



    async def test_disconnect_with_body(self):

        application = get_asgi_application()

        scope = self.async_request_factory._base_scope(path="/")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request", "body": b"some body"})

        await communicator.send_input({"type": "http.disconnect"})

        with self.assertRaises(asyncio.TimeoutError):

            await communicator.receive_output()



    async def test_assert_in_listen_for_disconnect(self):

        application = get_asgi_application()

        scope = self.async_request_factory._base_scope(path="/")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request"})

        await communicator.send_input({"type": "http.not_a_real_message"})

        msg = "Invalid ASGI message after request body: http.not_a_real_message"

        with self.assertRaisesMessage(AssertionError, msg):

            await communicator.wait()



    async def test_delayed_disconnect_with_body(self):

        application = get_asgi_application()

        scope = self.async_request_factory._base_scope(path="/delayed_hello/")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request", "body": b"some body"})

        await communicator.send_input({"type": "http.disconnect"})

        with self.assertRaises(asyncio.TimeoutError):

            await communicator.receive_output()



    async def test_wrong_connection_type(self):

        application = get_asgi_application()

        scope = self.async_request_factory._base_scope(path="/", type="other")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request"})

        msg = "Django can only handle ASGI/HTTP connections, not other."

        with self.assertRaisesMessage(ValueError, msg):

            await communicator.receive_output()



    async def test_non_unicode_query_string(self):

        application = get_asgi_application()

        scope = self.async_request_factory._base_scope(path="/", query_string=b"\xff")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request"})

        response_start = await communicator.receive_output()

        self.assertEqual(response_start["type"], "http.response.start")

        self.assertEqual(response_start["status"], 400)

        response_body = await communicator.receive_output()

        self.assertEqual(response_body["type"], "http.response.body")

        self.assertEqual(response_body["body"], b"")



    async def test_request_lifecycle_signals_dispatched_with_thread_sensitive(self):

                                                             

        signal_handler = SignalHandler()

        request_started.connect(signal_handler)

        self.addCleanup(request_started.disconnect, signal_handler)

        request_finished.connect(signal_handler)

        self.addCleanup(request_finished.disconnect, signal_handler)



                                  

        application = get_asgi_application()

        scope = self.async_request_factory._base_scope(path="/")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request"})

        response_start = await communicator.receive_output()

        self.assertEqual(response_start["type"], "http.response.start")

        self.assertEqual(response_start["status"], 200)

        response_body = await communicator.receive_output()

        self.assertEqual(response_body["type"], "http.response.body")

        self.assertEqual(response_body["body"], b"Hello World!")

                                               

        await communicator.wait()



                                                                          

        self.assertEqual(len(signal_handler.calls), 2)

        request_started_call, request_finished_call = signal_handler.calls

        self.assertEqual(

            request_started_call["thread"], request_finished_call["thread"]

        )



    async def test_concurrent_async_uses_multiple_thread_pools(self):

        sync_waiter.active_threads.clear()



                                      

        application = get_asgi_application()

        scope = self.async_request_factory._base_scope(path="/wait/")

        communicators = []

        for _ in range(2):

            communicators.append(ApplicationCommunicator(application, scope))

            await communicators[-1].send_input({"type": "http.request"})



                                                              

                                                                       

                                                                       

        for communicator in communicators:

            response_start = await communicator.receive_output()

            self.assertEqual(response_start["type"], "http.response.start")

            self.assertEqual(response_start["status"], 200)

            response_body = await communicator.receive_output()

            self.assertEqual(response_body["type"], "http.response.body")

            self.assertEqual(response_body["body"], b"Hello World!")

                                                   

            await communicator.wait()



                                                                       

                                                                            

                                       

        self.assertEqual(len(sync_waiter.active_threads), 2)



        sync_waiter.active_threads.clear()



    async def test_asyncio_cancel_error(self):

        view_started = asyncio.Event()

                                                  

        view_did_cancel = False

                                        

        signal_handler = SignalHandler()

        request_finished.connect(signal_handler)

        self.addCleanup(request_finished.disconnect, signal_handler)



                                                          

        async def view(request):

            nonlocal view_did_cancel

            view_started.set()

            try:

                await asyncio.sleep(0.1)

                return HttpResponse("Hello World!")

            except asyncio.CancelledError:

                               

                view_did_cancel = True

                raise



                                        

        class TestASGIRequest(ASGIRequest):

            urlconf = (path("cancel/", view),)



                                       

        class TestASGIHandler(ASGIHandler):

            request_class = TestASGIRequest



                                                                     

        application = TestASGIHandler()

        scope = self.async_request_factory._base_scope(path="/cancel/")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request"})

        response_start = await communicator.receive_output()

        self.assertEqual(response_start["type"], "http.response.start")

        self.assertEqual(response_start["status"], 200)

        response_body = await communicator.receive_output()

        self.assertEqual(response_body["type"], "http.response.body")

        self.assertEqual(response_body["body"], b"Hello World!")

                                               

        await communicator.wait()

        self.assertIs(view_did_cancel, False)

                                                       

        self.assertEqual(len(signal_handler.calls), 1)

        handler_call = signal_handler.calls.pop()

                                         

        self.assertNotEqual(handler_call["thread"], threading.current_thread())

                                                 

        self.assertEqual(handler_call["kwargs"], {"sender": TestASGIHandler})

        view_started.clear()



                                                                      

        application = TestASGIHandler()

        scope = self.async_request_factory._base_scope(path="/cancel/")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request"})

                                      

        await view_started.wait()

                                

        await communicator.send_input({"type": "http.disconnect"})

                                                 

        with self.assertRaises(asyncio.TimeoutError):

            await communicator.receive_output()

        await communicator.wait()

        self.assertIs(view_did_cancel, True)

                                                       

        self.assertEqual(len(signal_handler.calls), 1)

        handler_call = signal_handler.calls.pop()

                                         

        self.assertNotEqual(handler_call["thread"], threading.current_thread())

                                                 

        self.assertEqual(handler_call["kwargs"], {"sender": TestASGIHandler})



    async def test_asyncio_streaming_cancel_error(self):

                                                                        

                   

        view_did_cancel = False

                                         

        signal_handler = SignalHandler()

        request_finished.connect(signal_handler)

        self.addCleanup(request_finished.disconnect, signal_handler)



        async def streaming_response():

            nonlocal view_did_cancel

            try:

                await asyncio.sleep(0.2)

                yield b"Hello World!"

            except asyncio.CancelledError:

                               

                view_did_cancel = True

                raise



        async def view(request):

            return StreamingHttpResponse(streaming_response())



        class TestASGIRequest(ASGIRequest):

            urlconf = (path("cancel/", view),)



        class TestASGIHandler(ASGIHandler):

            request_class = TestASGIRequest



                                                                           

                                               

        application = TestASGIHandler()

        scope = self.async_request_factory._base_scope(path="/cancel/")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request"})

        response_start = await communicator.receive_output()

        self.assertEqual(response_start["type"], "http.response.start")

        self.assertEqual(response_start["status"], 200)

        response_body = await communicator.receive_output()

        self.assertEqual(response_body["type"], "http.response.body")

        self.assertEqual(response_body["body"], b"Hello World!")

        await communicator.wait()

        self.assertIs(view_did_cancel, False)

                                                       

        self.assertEqual(len(signal_handler.calls), 1)

        handler_call = signal_handler.calls.pop()

                                         

        self.assertNotEqual(handler_call["thread"], threading.current_thread())

                                                 

        self.assertEqual(handler_call["kwargs"], {"sender": TestASGIHandler})



                                          

        application = TestASGIHandler()

        scope = self.async_request_factory._base_scope(path="/cancel/")

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request"})

        response_start = await communicator.receive_output()

                                                            

        self.assertEqual(response_start["type"], "http.response.start")

        self.assertEqual(response_start["status"], 200)

        await asyncio.sleep(0.1)

                                    

        await communicator.send_input({"type": "http.disconnect"})

                                                           

        with self.assertRaises(asyncio.TimeoutError):

            await communicator.receive_output()

        await communicator.wait()

        self.assertIs(view_did_cancel, True)

                                                       

        self.assertEqual(len(signal_handler.calls), 1)

        handler_call = signal_handler.calls.pop()

                                         

        self.assertNotEqual(handler_call["thread"], threading.current_thread())

                                                 

        self.assertEqual(handler_call["kwargs"], {"sender": TestASGIHandler})



    async def test_streaming(self):

        scope = self.async_request_factory._base_scope(

            path="/streaming/", query_string=b"sleep=0.001"

        )

        application = get_asgi_application()

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request"})

                                    

        await communicator.receive_output(timeout=1)

                                       

        first_response = await communicator.receive_output(timeout=1)

        self.assertEqual(first_response["body"], b"first\n")

        second_response = await communicator.receive_output(timeout=1)

        self.assertEqual(second_response["body"], b"last\n")

                                                                           

        await communicator.receive_output(timeout=1)

        with self.assertRaises(asyncio.TimeoutError):

            await communicator.receive_output(timeout=1)



    async def test_streaming_disconnect(self):

        scope = self.async_request_factory._base_scope(

            path="/streaming/", query_string=b"sleep=0.1"

        )

        application = get_asgi_application()

        communicator = ApplicationCommunicator(application, scope)

        await communicator.send_input({"type": "http.request"})

        await communicator.receive_output(timeout=1)

        first_response = await communicator.receive_output(timeout=1)

        self.assertEqual(first_response["body"], b"first\n")

                                

        await communicator.send_input({"type": "http.disconnect"})

                              

        with self.assertRaises(asyncio.TimeoutError):

            await communicator.receive_output(timeout=0.2)



    async def test_read_body_thread(self):

        

        handler = ASGIHandler()

        loop_thread = threading.current_thread()



        called_threads = []



        def write_wrapper(data):

            called_threads.append(threading.current_thread())

            return original_write(data)



                                                 

        in_memory_chunks = [

            {"type": "http.request", "body": b"small", "more_body": False}

        ]



        async def receive():

            return in_memory_chunks.pop(0)



        with tempfile.SpooledTemporaryFile(max_size=1024, mode="w+b") as temp_file:

            original_write = temp_file.write

            with (

                patch(

                    "django.core.handlers.asgi.tempfile.SpooledTemporaryFile",

                    return_value=temp_file,

                ),

                patch.object(temp_file, "write", side_effect=write_wrapper),

            ):

                await handler.read_body(receive)

                                                    

        self.assertIn(loop_thread, called_threads)



                                            

        called_threads.clear()



                                                                       

        rolled_chunks = [

            {"type": "http.request", "body": b"A" * 16, "more_body": True},

            {"type": "http.request", "body": b"B" * 16, "more_body": False},

        ]



        async def receive_rolled():

            return rolled_chunks.pop(0)



        with (

            override_settings(FILE_UPLOAD_MAX_MEMORY_SIZE=10),

            tempfile.SpooledTemporaryFile(max_size=10, mode="w+b") as temp_file,

        ):

            original_write = temp_file.write

                                          

            with (

                patch(

                    "django.core.handlers.asgi.tempfile.SpooledTemporaryFile",

                    return_value=temp_file,

                ),

                patch.object(temp_file, "write", side_effect=write_wrapper),

            ):

                await handler.read_body(receive_rolled)

                                                           

        self.assertTrue(any(t != loop_thread for t in called_threads))



    def test_multiple_cookie_headers_http2(self):

        test_cases = [

            {

                "label": "RFC-compliant headers (no semicolon)",

                "headers": [

                    (b"cookie", b"a=abc"),

                    (b"cookie", b"b=def"),

                    (b"cookie", b"c=ghi"),

                ],

            },

            {

                                                                         

                "label": "Headers with trailing semicolons",

                "headers": [

                    (b"cookie", b"a=abc;"),

                    (b"cookie", b"b=def;"),

                    (b"cookie", b"c=ghi;"),

                ],

            },

        ]



        for case in test_cases:

            with self.subTest(case["label"]):

                scope = self.async_request_factory._base_scope(

                    path="/", http_version="2.0"

                )

                scope["headers"] = case["headers"]

                request = ASGIRequest(scope, None)

                self.assertEqual(request.META["HTTP_COOKIE"], "a=abc; b=def; c=ghi")

                self.assertEqual(request.COOKIES, {"a": "abc", "b": "def", "c": "ghi"})

