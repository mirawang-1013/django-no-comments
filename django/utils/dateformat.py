



import calendar

from datetime import date, datetime, time

from email.utils import format_datetime as format_datetime_rfc5322



from django.utils.dates import (

    MONTHS,

    MONTHS_3,

    MONTHS_ALT,

    MONTHS_AP,

    WEEKDAYS,

    WEEKDAYS_ABBR,

)

from django.utils.regex_helper import _lazy_re_compile

from django.utils.timezone import (

    _datetime_ambiguous_or_imaginary,

    get_default_timezone,

    is_naive,

    make_aware,

)

from django.utils.translation import gettext as _



re_formatchars = _lazy_re_compile(r"(?<!\\)([aAbcdDeEfFgGhHiIjlLmMnNoOPrsStTUuwWyYzZ])")

re_escaped = _lazy_re_compile(r"\\(.)")





class Formatter:

    def format(self, formatstr):

        pieces = []

        for i, piece in enumerate(re_formatchars.split(str(formatstr))):

            if i % 2:

                if type(self.data) is date and hasattr(TimeFormat, piece):

                    raise TypeError(

                        "The format for date objects may not contain "

                        "time-related format specifiers (found '%s')." % piece

                    )

                pieces.append(str(getattr(self, piece)()))

            elif piece:

                pieces.append(re_escaped.sub(r"\1", piece))

        return "".join(pieces)





class TimeFormat(Formatter):

    def __init__(self, obj):

        self.data = obj

        self.timezone = None



        if isinstance(obj, datetime):

                                                                              

                                                                          

                                                          

            if is_naive(obj):

                timezone = get_default_timezone()

            else:

                timezone = obj.tzinfo

            if not _datetime_ambiguous_or_imaginary(obj, timezone):

                self.timezone = timezone



    def a(self):

        

        if self.data.hour > 11:

            return _("p.m.")

        return _("a.m.")



    def A(self):

        

        if self.data.hour > 11:

            return _("PM")

        return _("AM")



    def e(self):

        

        if not self.timezone:

            return ""



        try:

            if getattr(self.data, "tzinfo", None):

                return self.data.tzname() or ""

        except NotImplementedError:

            pass

        return ""



    def f(self):

        

        hour = self.data.hour % 12 or 12

        minute = self.data.minute

        return "%d:%02d" % (hour, minute) if minute else hour



    def g(self):

        

        return self.data.hour % 12 or 12



    def G(self):

        

        return self.data.hour



    def h(self):

        

        return "%02d" % (self.data.hour % 12 or 12)



    def H(self):

        

        return "%02d" % self.data.hour



    def i(self):

        

        return "%02d" % self.data.minute



    def O(self):                    

        

        if self.timezone is None:

            return ""



        offset = self.timezone.utcoffset(self.data)

        seconds = offset.days * 86400 + offset.seconds

        sign = "-" if seconds < 0 else "+"

        seconds = abs(seconds)

        return "%s%02d%02d" % (sign, seconds // 3600, (seconds // 60) % 60)



    def P(self):

        

        if self.data.minute == 0 and self.data.hour == 0:

            return _("midnight")

        if self.data.minute == 0 and self.data.hour == 12:

            return _("noon")

        return "%s %s" % (self.f(), self.a())



    def s(self):

        

        return "%02d" % self.data.second



    def T(self):

        

        if self.timezone is None:

            return ""



        return str(self.timezone.tzname(self.data))



    def u(self):

        

        return "%06d" % self.data.microsecond



    def Z(self):

        

        if self.timezone is None:

            return ""



        offset = self.timezone.utcoffset(self.data)



                                                                               

                                                                         

                   

                                                                          

                                      

        return offset.days * 86400 + offset.seconds





class DateFormat(TimeFormat):

    def b(self):

        

        return MONTHS_3[self.data.month]



    def c(self):

        

        return self.data.isoformat()



    def d(self):

        

        return "%02d" % self.data.day



    def D(self):

        

        return WEEKDAYS_ABBR[self.data.weekday()]



    def E(self):

        

        return MONTHS_ALT[self.data.month]



    def F(self):

        

        return MONTHS[self.data.month]



    def I(self):                    

        

        if self.timezone is None:

            return ""

        return "1" if self.timezone.dst(self.data) else "0"



    def j(self):

        

        return self.data.day



    def l(self):                    

        

        return WEEKDAYS[self.data.weekday()]



    def L(self):

        

        return calendar.isleap(self.data.year)



    def m(self):

        

        return "%02d" % self.data.month



    def M(self):

        

        return MONTHS_3[self.data.month].title()



    def n(self):

        

        return self.data.month



    def N(self):

        

        return MONTHS_AP[self.data.month]



    def o(self):

        

        return self.data.isocalendar().year



    def r(self):

        

        value = self.data

        if not isinstance(value, datetime):

                                                                            

            default_timezone = get_default_timezone()

            value = datetime.combine(value, time.min).replace(tzinfo=default_timezone)

        elif is_naive(value):

            value = make_aware(value, timezone=self.timezone)

        return format_datetime_rfc5322(value)



    def S(self):

        

        if self.data.day in (11, 12, 13):                

            return "th"

        last = self.data.day % 10

        if last == 1:

            return "st"

        if last == 2:

            return "nd"

        if last == 3:

            return "rd"

        return "th"



    def t(self):

        

        return calendar.monthrange(self.data.year, self.data.month)[1]



    def U(self):

        

        value = self.data

        if not isinstance(value, datetime):

            value = datetime.combine(value, time.min)

        return int(value.timestamp())



    def w(self):

        

        return (self.data.weekday() + 1) % 7



    def W(self):

        

        return self.data.isocalendar().week



    def y(self):

        

        return "%02d" % (self.data.year % 100)



    def Y(self):

        

        return "%04d" % self.data.year



    def z(self):

        

        return self.data.timetuple().tm_yday





def format(value, format_string):

    

    df = DateFormat(value)

    return df.format(format_string)





def time_format(value, format_string):

    

    tf = TimeFormat(value)

    return tf.format(format_string)

