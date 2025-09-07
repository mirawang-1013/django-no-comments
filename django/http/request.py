import codecs

import copy

import operator

from io import BytesIO

from itertools import chain

from urllib.parse import parse_qsl, quote, urlencode, urljoin, urlsplit



from django.conf import settings

from django.core import signing

from django.core.exceptions import (

    BadRequest,

    DisallowedHost,

    ImproperlyConfigured,

    RequestDataTooBig,

    TooManyFieldsSent,

)

from django.core.files import uploadhandler

from django.http.multipartparser import (

    MultiPartParser,

    MultiPartParserError,

    TooManyFilesSent,

)

from django.utils.datastructures import (

    CaseInsensitiveMapping,

    ImmutableList,

    MultiValueDict,

)

from django.utils.encoding import escape_uri_path, iri_to_uri

from django.utils.functional import cached_property

from django.utils.http import is_same_domain, parse_header_parameters

from django.utils.regex_helper import _lazy_re_compile



RAISE_ERROR = object()

host_validation_re = _lazy_re_compile(

    r"^([a-z0-9.-]+|\[[a-f0-9]*:[a-f0-9.:]+\])(?::([0-9]+))?$"

)





class UnreadablePostError(OSError):

    pass





class RawPostDataException(Exception):

    



    pass





class HttpRequest:

    



                                                                          

    _encoding = None

    _upload_handlers = []



    def __init__(self):

                                                                   

                                                                 

                                   



        self.GET = QueryDict(mutable=True)

        self.POST = QueryDict(mutable=True)

        self.COOKIES = {}

        self.META = {}

        self.FILES = MultiValueDict()



        self.path = ""

        self.path_info = ""

        self.method = None

        self.resolver_match = None

        self.content_type = None

        self.content_params = None



    def __repr__(self):

        if self.method is None or not self.get_full_path():

            return "<%s>" % self.__class__.__name__

        return "<%s: %s %r>" % (

            self.__class__.__name__,

            self.method,

            self.get_full_path(),

        )



    @cached_property

    def headers(self):

        return HttpHeaders(self.META)



    @cached_property

    def accepted_types(self):

        

        header_value = self.headers.get("Accept", "*/*")

        return sorted(

            (

                media_type

                for token in header_value.split(",")

                if token.strip() and (media_type := MediaType(token)).quality != 0

            ),

            key=operator.attrgetter("quality", "specificity"),

            reverse=True,

        )



    @cached_property

    def accepted_types_by_precedence(self):

        

        return sorted(

            self.accepted_types,

            key=operator.attrgetter("specificity", "quality"),

            reverse=True,

        )



    def accepted_type(self, media_type):

        

        media_type = MediaType(media_type)

        return next(

            (

                accepted_type

                for accepted_type in self.accepted_types_by_precedence

                if media_type.match(accepted_type)

            ),

            None,

        )



    def get_preferred_type(self, media_types):

        

        if not media_types or not self.accepted_types:

            return None



        desired_types = [

            (accepted_type, media_type)

            for media_type in media_types

            if (accepted_type := self.accepted_type(media_type)) is not None

        ]



        if not desired_types:

            return None



                                                                        

        return min(desired_types, key=lambda t: self.accepted_types.index(t[0]))[1]



    def accepts(self, media_type):

        

        return self.accepted_type(media_type) is not None



    def _set_content_type_params(self, meta):

        

        self.content_type, self.content_params = parse_header_parameters(

            meta.get("CONTENT_TYPE", "")

        )

        if "charset" in self.content_params:

            try:

                codecs.lookup(self.content_params["charset"])

            except LookupError:

                pass

            else:

                self.encoding = self.content_params["charset"]



    def _get_raw_host(self):

        

                                                                  

        if settings.USE_X_FORWARDED_HOST and ("HTTP_X_FORWARDED_HOST" in self.META):

            host = self.META["HTTP_X_FORWARDED_HOST"]

        elif "HTTP_HOST" in self.META:

            host = self.META["HTTP_HOST"]

        else:

                                                                    

            host = self.META["SERVER_NAME"]

            server_port = self.get_port()

            if server_port != ("443" if self.is_secure() else "80"):

                host = "%s:%s" % (host, server_port)

        return host



    def get_host(self):

        

        host = self._get_raw_host()



                                                                               

        allowed_hosts = settings.ALLOWED_HOSTS

        if settings.DEBUG and not allowed_hosts:

            allowed_hosts = [".localhost", "127.0.0.1", "[::1]"]



        domain, port = split_domain_port(host)

        if domain and validate_host(domain, allowed_hosts):

            return host

        else:

            msg = "Invalid HTTP_HOST header: %r." % host

            if domain:

                msg += " You may need to add %r to ALLOWED_HOSTS." % domain

            else:

                msg += (

                    " The domain name provided is not valid according to RFC 1034/1035."

                )

            raise DisallowedHost(msg)



    def get_port(self):

        

        if settings.USE_X_FORWARDED_PORT and "HTTP_X_FORWARDED_PORT" in self.META:

            port = self.META["HTTP_X_FORWARDED_PORT"]

        else:

            port = self.META["SERVER_PORT"]

        return str(port)



    def get_full_path(self, force_append_slash=False):

        return self._get_full_path(self.path, force_append_slash)



    def get_full_path_info(self, force_append_slash=False):

        return self._get_full_path(self.path_info, force_append_slash)



    def _get_full_path(self, path, force_append_slash):

                                                                            

                                                                          

        return "%s%s%s" % (

            escape_uri_path(path),

            "/" if force_append_slash and not path.endswith("/") else "",

            (

                ("?" + iri_to_uri(self.META.get("QUERY_STRING", "")))

                if self.META.get("QUERY_STRING", "")

                else ""

            ),

        )



    def get_signed_cookie(self, key, default=RAISE_ERROR, salt="", max_age=None):

        

        try:

            cookie_value = self.COOKIES[key]

        except KeyError:

            if default is not RAISE_ERROR:

                return default

            else:

                raise

        try:

            value = signing.get_cookie_signer(salt=key + salt).unsign(

                cookie_value, max_age=max_age

            )

        except signing.BadSignature:

            if default is not RAISE_ERROR:

                return default

            else:

                raise

        return value



    def build_absolute_uri(self, location=None):

        

        if location is None:

                                                                             

                                                       

            location = "//%s" % self.get_full_path()

        else:

                                    

            location = str(location)

        bits = urlsplit(location)

        if not (bits.scheme and bits.netloc):

                                                                              

                                                                             

                                                                    

            if (

                bits.path.startswith("/")

                and not bits.scheme

                and not bits.netloc

                and "/./" not in bits.path

                and "/../" not in bits.path

            ):

                                                                           

                                                                              

                                                                 

                location = self._current_scheme_host + location.removeprefix("//")

            else:

                                                                            

                                                                            

                            

                location = urljoin(self._current_scheme_host + self.path, location)

        return iri_to_uri(location)



    @cached_property

    def _current_scheme_host(self):

        return "{}://{}".format(self.scheme, self.get_host())



    def _get_scheme(self):

        

        return "http"



    @property

    def scheme(self):

        if settings.SECURE_PROXY_SSL_HEADER:

            try:

                header, secure_value = settings.SECURE_PROXY_SSL_HEADER

            except ValueError:

                raise ImproperlyConfigured(

                    "The SECURE_PROXY_SSL_HEADER setting must be a tuple containing "

                    "two values."

                )

            header_value = self.META.get(header)

            if header_value is not None:

                header_value, *_ = header_value.split(",", 1)

                return "https" if header_value.strip() == secure_value else "http"

        return self._get_scheme()



    def is_secure(self):

        return self.scheme == "https"



    @property

    def encoding(self):

        return self._encoding



    @encoding.setter

    def encoding(self, val):

        

        self._encoding = val

        if hasattr(self, "GET"):

            del self.GET

        if hasattr(self, "_post"):

            del self._post



    def _initialize_handlers(self):

        self._upload_handlers = [

            uploadhandler.load_handler(handler, self)

            for handler in settings.FILE_UPLOAD_HANDLERS

        ]



    @property

    def upload_handlers(self):

        if not self._upload_handlers:

                                                                           

                       

            self._initialize_handlers()

        return self._upload_handlers



    @upload_handlers.setter

    def upload_handlers(self, upload_handlers):

        if hasattr(self, "_files"):

            raise AttributeError(

                "You cannot set the upload handlers after the upload has been "

                "processed."

            )

        self._upload_handlers = upload_handlers



    def parse_file_upload(self, META, post_data):

        

        self.upload_handlers = ImmutableList(

            self.upload_handlers,

            warning=(

                "You cannot alter upload handlers after the upload has been "

                "processed."

            ),

        )

        parser = MultiPartParser(META, post_data, self.upload_handlers, self.encoding)

        return parser.parse()



    @property

    def body(self):

        if not hasattr(self, "_body"):

            if self._read_started:

                raise RawPostDataException(

                    "You cannot access body after reading from request's data stream"

                )



                                                                      

                        

            if (

                settings.DATA_UPLOAD_MAX_MEMORY_SIZE is not None

                and int(self.META.get("CONTENT_LENGTH") or 0)

                > settings.DATA_UPLOAD_MAX_MEMORY_SIZE

            ):

                raise RequestDataTooBig(

                    "Request body exceeded settings.DATA_UPLOAD_MAX_MEMORY_SIZE."

                )



            try:

                self._body = self.read()

            except OSError as e:

                raise UnreadablePostError(*e.args) from e

            finally:

                self._stream.close()

            self._stream = BytesIO(self._body)

        return self._body



    def _mark_post_parse_error(self):

        self._post = QueryDict()

        self._files = MultiValueDict()



    def _load_post_and_files(self):

        

        if self.method != "POST":

            self._post, self._files = (

                QueryDict(encoding=self._encoding),

                MultiValueDict(),

            )

            return

        if self._read_started and not hasattr(self, "_body"):

            self._mark_post_parse_error()

            return



        if self.content_type == "multipart/form-data":

            if hasattr(self, "_body"):

                                       

                data = BytesIO(self._body)

            else:

                data = self

            try:

                self._post, self._files = self.parse_file_upload(self.META, data)

            except (MultiPartParserError, TooManyFilesSent):

                                                                       

                                                                       

                                                                     

                                                    

                self._mark_post_parse_error()

                raise

        elif self.content_type == "application/x-www-form-urlencoded":

                                                                            

                                                                               

                       

            if self._encoding is not None and self._encoding.lower() != "utf-8":

                raise BadRequest(

                    "HTTP requests with the 'application/x-www-form-urlencoded' "

                    "content type must be UTF-8 encoded."

                )

            self._post = QueryDict(self.body, encoding="utf-8")

            self._files = MultiValueDict()

        else:

            self._post, self._files = (

                QueryDict(encoding=self._encoding),

                MultiValueDict(),

            )



    def close(self):

        if hasattr(self, "_files"):

            for f in chain.from_iterable(list_[1] for list_ in self._files.lists()):

                f.close()



                                       

     

                                                                         

                                                          

                                                                     

                                                             

                           



    def read(self, *args, **kwargs):

        self._read_started = True

        try:

            return self._stream.read(*args, **kwargs)

        except OSError as e:

            raise UnreadablePostError(*e.args) from e



    def readline(self, *args, **kwargs):

        self._read_started = True

        try:

            return self._stream.readline(*args, **kwargs)

        except OSError as e:

            raise UnreadablePostError(*e.args) from e



    def __iter__(self):

        return iter(self.readline, b"")



    def readlines(self):

        return list(self)





class HttpHeaders(CaseInsensitiveMapping):

    HTTP_PREFIX = "HTTP_"

                                                                  

    UNPREFIXED_HEADERS = {"CONTENT_TYPE", "CONTENT_LENGTH"}



    def __init__(self, environ):

        headers = {}

        for header, value in environ.items():

            name = self.parse_header_name(header)

            if name:

                headers[name] = value

        super().__init__(headers)



    def __getitem__(self, key):

        

        return super().__getitem__(key.replace("_", "-"))



    @classmethod

    def parse_header_name(cls, header):

        if header.startswith(cls.HTTP_PREFIX):

            header = header.removeprefix(cls.HTTP_PREFIX)

        elif header not in cls.UNPREFIXED_HEADERS:

            return None

        return header.replace("_", "-").title()



    @classmethod

    def to_wsgi_name(cls, header):

        header = header.replace("-", "_").upper()

        if header in cls.UNPREFIXED_HEADERS:

            return header

        return f"{cls.HTTP_PREFIX}{header}"



    @classmethod

    def to_asgi_name(cls, header):

        return header.replace("-", "_").upper()



    @classmethod

    def to_wsgi_names(cls, headers):

        return {

            cls.to_wsgi_name(header_name): value

            for header_name, value in headers.items()

        }



    @classmethod

    def to_asgi_names(cls, headers):

        return {

            cls.to_asgi_name(header_name): value

            for header_name, value in headers.items()

        }





class QueryDict(MultiValueDict):

    



                                                                          

                                                     

    _mutable = True

    _encoding = None



    def __init__(self, query_string=None, mutable=False, encoding=None):

        super().__init__()

        self.encoding = encoding or settings.DEFAULT_CHARSET

        query_string = query_string or ""

        parse_qsl_kwargs = {

            "keep_blank_values": True,

            "encoding": self.encoding,

            "max_num_fields": settings.DATA_UPLOAD_MAX_NUMBER_FIELDS,

        }

        if isinstance(query_string, bytes):

                                                                          

                    

            try:

                query_string = query_string.decode(self.encoding)

            except UnicodeDecodeError:

                                                              

                query_string = query_string.decode("iso-8859-1")

        try:

            for key, value in parse_qsl(query_string, **parse_qsl_kwargs):

                self.appendlist(key, value)

        except ValueError as e:

                                                                             

                                                                             

                                                                               

                                                                     

            raise TooManyFieldsSent(

                "The number of GET/POST parameters exceeded "

                "settings.DATA_UPLOAD_MAX_NUMBER_FIELDS."

            ) from e

        self._mutable = mutable



    @classmethod

    def fromkeys(cls, iterable, value="", mutable=False, encoding=None):

        

        q = cls("", mutable=True, encoding=encoding)

        for key in iterable:

            q.appendlist(key, value)

        if not mutable:

            q._mutable = False

        return q



    @property

    def encoding(self):

        if self._encoding is None:

            self._encoding = settings.DEFAULT_CHARSET

        return self._encoding



    @encoding.setter

    def encoding(self, value):

        self._encoding = value



    def _assert_mutable(self):

        if not self._mutable:

            raise AttributeError("This QueryDict instance is immutable")



    def __setitem__(self, key, value):

        self._assert_mutable()

        key = bytes_to_text(key, self.encoding)

        value = bytes_to_text(value, self.encoding)

        super().__setitem__(key, value)



    def __delitem__(self, key):

        self._assert_mutable()

        super().__delitem__(key)



    def __copy__(self):

        result = self.__class__("", mutable=True, encoding=self.encoding)

        for key, value in self.lists():

            result.setlist(key, value)

        return result



    def __deepcopy__(self, memo):

        result = self.__class__("", mutable=True, encoding=self.encoding)

        memo[id(self)] = result

        for key, value in self.lists():

            result.setlist(copy.deepcopy(key, memo), copy.deepcopy(value, memo))

        return result



    def setlist(self, key, list_):

        self._assert_mutable()

        key = bytes_to_text(key, self.encoding)

        list_ = [bytes_to_text(elt, self.encoding) for elt in list_]

        super().setlist(key, list_)



    def setlistdefault(self, key, default_list=None):

        self._assert_mutable()

        return super().setlistdefault(key, default_list)



    def appendlist(self, key, value):

        self._assert_mutable()

        key = bytes_to_text(key, self.encoding)

        value = bytes_to_text(value, self.encoding)

        super().appendlist(key, value)



    def pop(self, key, *args):

        self._assert_mutable()

        return super().pop(key, *args)



    def popitem(self):

        self._assert_mutable()

        return super().popitem()



    def clear(self):

        self._assert_mutable()

        super().clear()



    def setdefault(self, key, default=None):

        self._assert_mutable()

        key = bytes_to_text(key, self.encoding)

        default = bytes_to_text(default, self.encoding)

        return super().setdefault(key, default)



    def copy(self):

        

        return self.__deepcopy__({})



    def urlencode(self, safe=None):

        

        output = []

        if safe:

            safe = safe.encode(self.encoding)



            def encode(k, v):

                return "%s=%s" % ((quote(k, safe), quote(v, safe)))



        else:



            def encode(k, v):

                return urlencode({k: v})



        for k, list_ in self.lists():

            output.extend(

                encode(k.encode(self.encoding), str(v).encode(self.encoding))

                for v in list_

            )

        return "&".join(output)





class MediaType:

    def __init__(self, media_type_raw_line):

        full_type, self.params = parse_header_parameters(

            media_type_raw_line if media_type_raw_line else ""

        )

        self.main_type, _, self.sub_type = full_type.partition("/")



    def __str__(self):

        params_str = "".join("; %s=%s" % (k, v) for k, v in self.params.items())

        return "%s%s%s" % (

            self.main_type,

            ("/%s" % self.sub_type) if self.sub_type else "",

            params_str,

        )



    def __repr__(self):

        return "<%s: %s>" % (self.__class__.__qualname__, self)



    @cached_property

    def range_params(self):

        params = self.params.copy()

        params.pop("q", None)

        return params



    def match(self, other):

        if not other:

            return False



        if not isinstance(other, MediaType):

            other = MediaType(other)



        main_types = [self.main_type, other.main_type]

        sub_types = [self.sub_type, other.sub_type]



                                                   

        if not all((*main_types, *sub_types)):

            return False



                                                                  

        for this_type, other_type in (main_types, sub_types):

            if this_type != other_type and this_type != "*" and other_type != "*":

                return False



        if bool(self.range_params) == bool(other.range_params):

                                                                      

                        

            result = self.range_params == other.range_params

        else:

                                                                  

                                                                 

            result = bool(self.range_params or not other.range_params)

        return result



    @cached_property

    def quality(self):

        try:

            quality = float(self.params.get("q", 1))

        except ValueError:

                                     

            return 1



                                                       

        if quality < 0 or quality > 1:

            return 1



        return round(quality, 3)



    @property

    def specificity(self):

        

        if self.main_type == "*":

            return 0

        elif self.sub_type == "*":

            return 1

        elif not self.range_params:

            return 2

        return 3





                                               

                                                                           

                                                            

def bytes_to_text(s, encoding):

    

    if isinstance(s, bytes):

        return str(s, encoding, "replace")

    else:

        return s





def split_domain_port(host):

    

    if match := host_validation_re.fullmatch(host.lower()):

        domain, port = match.groups(default="")

                                                             

        return domain.removesuffix("."), port

    return "", ""





def validate_host(host, allowed_hosts):

    

    return any(

        pattern == "*" or is_same_domain(host, pattern) for pattern in allowed_hosts

    )

