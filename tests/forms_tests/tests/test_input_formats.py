from datetime import date, datetime, time



from django import forms

from django.core.exceptions import ValidationError

from django.test import SimpleTestCase, override_settings

from django.utils import translation





class LocalizedTimeTests(SimpleTestCase):

    @classmethod

    def setUpClass(cls):

                                                          

                                                    

        cls.enterClassContext(translation.override("nl"))

        super().setUpClass()



    def test_timeField(self):

        

        f = forms.TimeField()

                                                            

        with self.assertRaises(ValidationError):

            f.clean("1:30:05 PM")



                                                             

        result = f.clean("13:30:05")

        self.assertEqual(result, time(13, 30, 5))



                                             

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:05")



                                                                              

        result = f.clean("13:30")

        self.assertEqual(result, time(13, 30, 0))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:00")



                                                                       

        result = f.clean("13:30:05.000155")

        self.assertEqual(result, time(13, 30, 5, 155))



    def test_localized_timeField(self):

        

        f = forms.TimeField(localize=True)

                                                            

        with self.assertRaises(ValidationError):

            f.clean("1:30:05 PM")



                                                             

        result = f.clean("13:30:05")

        self.assertEqual(result, time(13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:05")



                                                             

        result = f.clean("13:30")

        self.assertEqual(result, time(13, 30, 0))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:00")



    def test_timeField_with_inputformat(self):

        

        f = forms.TimeField(input_formats=["%H.%M.%S", "%H.%M"])

                                                            

        with self.assertRaises(ValidationError):

            f.clean("1:30:05 PM")

        with self.assertRaises(ValidationError):

            f.clean("13:30:05")



                                                             

        result = f.clean("13.30.05")

        self.assertEqual(result, time(13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:05")



                                                             

        result = f.clean("13.30")

        self.assertEqual(result, time(13, 30, 0))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:00")



    def test_localized_timeField_with_inputformat(self):

        

        f = forms.TimeField(input_formats=["%H.%M.%S", "%H.%M"], localize=True)

                                                            

        with self.assertRaises(ValidationError):

            f.clean("1:30:05 PM")

        with self.assertRaises(ValidationError):

            f.clean("13:30:05")



                                                             

        result = f.clean("13.30.05")

        self.assertEqual(result, time(13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:05")



                                                             

        result = f.clean("13.30")

        self.assertEqual(result, time(13, 30, 0))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:00")





@override_settings(TIME_INPUT_FORMATS=["%I:%M:%S %p", "%I:%M %p"])

class CustomTimeInputFormatsTests(SimpleTestCase):

    @classmethod

    def setUpClass(cls):

        cls.enterClassContext(translation.override(None))

        super().setUpClass()



    def test_timeField(self):

        

        f = forms.TimeField()

                                                            

        with self.assertRaises(ValidationError):

            f.clean("13:30:05")



                                                             

        result = f.clean("1:30:05 PM")

        self.assertEqual(result, time(13, 30, 5))



                                             

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:05 PM")



                                                                              

        result = f.clean("1:30 PM")

        self.assertEqual(result, time(13, 30, 0))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:00 PM")



    def test_localized_timeField(self):

        

        f = forms.TimeField(localize=True)

                                                            

        with self.assertRaises(ValidationError):

            f.clean("13:30:05")



                                                             

        result = f.clean("1:30:05 PM")

        self.assertEqual(result, time(13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:05 PM")



                                                             

        result = f.clean("01:30 PM")

        self.assertEqual(result, time(13, 30, 0))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:00 PM")



    def test_timeField_with_inputformat(self):

        

        f = forms.TimeField(input_formats=["%H.%M.%S", "%H.%M"])

                                                            

        with self.assertRaises(ValidationError):

            f.clean("1:30:05 PM")

        with self.assertRaises(ValidationError):

            f.clean("13:30:05")



                                                             

        result = f.clean("13.30.05")

        self.assertEqual(result, time(13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:05 PM")



                                                             

        result = f.clean("13.30")

        self.assertEqual(result, time(13, 30, 0))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:00 PM")



    def test_localized_timeField_with_inputformat(self):

        

        f = forms.TimeField(input_formats=["%H.%M.%S", "%H.%M"], localize=True)

                                                            

        with self.assertRaises(ValidationError):

            f.clean("1:30:05 PM")

        with self.assertRaises(ValidationError):

            f.clean("13:30:05")



                                                             

        result = f.clean("13.30.05")

        self.assertEqual(result, time(13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:05 PM")



                                                             

        result = f.clean("13.30")

        self.assertEqual(result, time(13, 30, 0))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:00 PM")





class SimpleTimeFormatTests(SimpleTestCase):

    def test_timeField(self):

        

        f = forms.TimeField()

                                                            

        with self.assertRaises(ValidationError):

            f.clean("1:30:05 PM")



                                                             

        result = f.clean("13:30:05")

        self.assertEqual(result, time(13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:05")



                                                                              

        result = f.clean("13:30")

        self.assertEqual(result, time(13, 30, 0))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:00")



    def test_localized_timeField(self):

        

        f = forms.TimeField()

                                                            

        with self.assertRaises(ValidationError):

            f.clean("1:30:05 PM")



                                                             

        result = f.clean("13:30:05")

        self.assertEqual(result, time(13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:05")



                                                             

        result = f.clean("13:30")

        self.assertEqual(result, time(13, 30, 0))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:00")



    def test_timeField_with_inputformat(self):

        

        f = forms.TimeField(input_formats=["%I:%M:%S %p", "%I:%M %p"])

                                                            

        with self.assertRaises(ValidationError):

            f.clean("13:30:05")



                                                             

        result = f.clean("1:30:05 PM")

        self.assertEqual(result, time(13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:05")



                                                             

        result = f.clean("1:30 PM")

        self.assertEqual(result, time(13, 30, 0))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:00")



    def test_localized_timeField_with_inputformat(self):

        

        f = forms.TimeField(input_formats=["%I:%M:%S %p", "%I:%M %p"], localize=True)

                                                            

        with self.assertRaises(ValidationError):

            f.clean("13:30:05")



                                                             

        result = f.clean("1:30:05 PM")

        self.assertEqual(result, time(13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:05")



                                                             

        result = f.clean("1:30 PM")

        self.assertEqual(result, time(13, 30, 0))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "13:30:00")





class LocalizedDateTests(SimpleTestCase):

    @classmethod

    def setUpClass(cls):

        cls.enterClassContext(translation.override("de"))

        super().setUpClass()



    def test_dateField(self):

        

        f = forms.DateField()

                                                            

        with self.assertRaises(ValidationError):

            f.clean("21/12/2010")



                                                                       

        self.assertEqual(f.clean("2010-12-21"), date(2010, 12, 21))



                                                             

        result = f.clean("21.12.2010")

        self.assertEqual(result, date(2010, 12, 21))



                                             

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")



                                                                              

        result = f.clean("21.12.10")

        self.assertEqual(result, date(2010, 12, 21))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")



    def test_localized_dateField(self):

        

        f = forms.DateField(localize=True)

                                                            

        with self.assertRaises(ValidationError):

            f.clean("21/12/2010")



                                                             

        result = f.clean("21.12.2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")



                                                             

        result = f.clean("21.12.10")

        self.assertEqual(result, date(2010, 12, 21))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")



    def test_dateField_with_inputformat(self):

        

        f = forms.DateField(input_formats=["%m.%d.%Y", "%m-%d-%Y"])

                                                            

        with self.assertRaises(ValidationError):

            f.clean("2010-12-21")

        with self.assertRaises(ValidationError):

            f.clean("21/12/2010")

        with self.assertRaises(ValidationError):

            f.clean("21.12.2010")



                                                             

        result = f.clean("12.21.2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")



                                                             

        result = f.clean("12-21-2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")



    def test_localized_dateField_with_inputformat(self):

        

        f = forms.DateField(input_formats=["%m.%d.%Y", "%m-%d-%Y"], localize=True)

                                                            

        with self.assertRaises(ValidationError):

            f.clean("2010-12-21")

        with self.assertRaises(ValidationError):

            f.clean("21/12/2010")

        with self.assertRaises(ValidationError):

            f.clean("21.12.2010")



                                                             

        result = f.clean("12.21.2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")



                                                             

        result = f.clean("12-21-2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")





@override_settings(DATE_INPUT_FORMATS=["%d.%m.%Y", "%d-%m-%Y"])

class CustomDateInputFormatsTests(SimpleTestCase):

    @classmethod

    def setUpClass(cls):

        cls.enterClassContext(translation.override(None))

        super().setUpClass()



    def test_dateField(self):

        

        f = forms.DateField()

                                                            

        with self.assertRaises(ValidationError):

            f.clean("2010-12-21")



                                                             

        result = f.clean("21.12.2010")

        self.assertEqual(result, date(2010, 12, 21))



                                             

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")



                                                                              

        result = f.clean("21-12-2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")



    def test_localized_dateField(self):

        

        f = forms.DateField(localize=True)

                                                            

        with self.assertRaises(ValidationError):

            f.clean("2010-12-21")



                                                             

        result = f.clean("21.12.2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")



                                                             

        result = f.clean("21-12-2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")



    def test_dateField_with_inputformat(self):

        

        f = forms.DateField(input_formats=["%m.%d.%Y", "%m-%d-%Y"])

                                                            

        with self.assertRaises(ValidationError):

            f.clean("21.12.2010")

        with self.assertRaises(ValidationError):

            f.clean("2010-12-21")



                                                             

        result = f.clean("12.21.2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")



                                                             

        result = f.clean("12-21-2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")



    def test_localized_dateField_with_inputformat(self):

        

        f = forms.DateField(input_formats=["%m.%d.%Y", "%m-%d-%Y"], localize=True)

                                                            

        with self.assertRaises(ValidationError):

            f.clean("21.12.2010")

        with self.assertRaises(ValidationError):

            f.clean("2010-12-21")



                                                             

        result = f.clean("12.21.2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")



                                                             

        result = f.clean("12-21-2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010")





class SimpleDateFormatTests(SimpleTestCase):

    def test_dateField(self):

        

        f = forms.DateField()

                                                            

        with self.assertRaises(ValidationError):

            f.clean("21.12.2010")



                                                             

        result = f.clean("2010-12-21")

        self.assertEqual(result, date(2010, 12, 21))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21")



                                                                              

        result = f.clean("12/21/2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21")



    def test_localized_dateField(self):

        

        f = forms.DateField()

                                                            

        with self.assertRaises(ValidationError):

            f.clean("21.12.2010")



                                                             

        result = f.clean("2010-12-21")

        self.assertEqual(result, date(2010, 12, 21))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21")



                                                             

        result = f.clean("12/21/2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21")



    def test_dateField_with_inputformat(self):

        

        f = forms.DateField(input_formats=["%d.%m.%Y", "%d-%m-%Y"])

                                                            

        with self.assertRaises(ValidationError):

            f.clean("2010-12-21")



                                                             

        result = f.clean("21.12.2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21")



                                                             

        result = f.clean("21-12-2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21")



    def test_localized_dateField_with_inputformat(self):

        

        f = forms.DateField(input_formats=["%d.%m.%Y", "%d-%m-%Y"], localize=True)

                                                            

        with self.assertRaises(ValidationError):

            f.clean("2010-12-21")



                                                             

        result = f.clean("21.12.2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21")



                                                             

        result = f.clean("21-12-2010")

        self.assertEqual(result, date(2010, 12, 21))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21")





class LocalizedDateTimeTests(SimpleTestCase):

    @classmethod

    def setUpClass(cls):

        cls.enterClassContext(translation.override("de"))

        super().setUpClass()



    def test_dateTimeField(self):

        

        f = forms.DateTimeField()

                                                            

        with self.assertRaises(ValidationError):

            f.clean("1:30:05 PM 21/12/2010")



                                                                       

        self.assertEqual(

            f.clean("2010-12-21 13:30:05"), datetime(2010, 12, 21, 13, 30, 5)

        )



                                                             

        result = f.clean("21.12.2010 13:30:05")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30, 5))



                                             

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010 13:30:05")



                                                                              

        result = f.clean("21.12.2010 13:30")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010 13:30:00")



    def test_localized_dateTimeField(self):

        

        f = forms.DateTimeField(localize=True)

                                                            

        with self.assertRaises(ValidationError):

            f.clean("1:30:05 PM 21/12/2010")



                                                             

        result = f.clean("21.12.2010 13:30:05")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010 13:30:05")



                                                             

        result = f.clean("21.12.2010 13:30")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010 13:30:00")



    def test_dateTimeField_with_inputformat(self):

        

        f = forms.DateTimeField(input_formats=["%H.%M.%S %m.%d.%Y", "%H.%M %m-%d-%Y"])

                                                            

        with self.assertRaises(ValidationError):

            f.clean("2010-12-21 13:30:05 13:30:05")

        with self.assertRaises(ValidationError):

            f.clean("1:30:05 PM 21/12/2010")

        with self.assertRaises(ValidationError):

            f.clean("13:30:05 21.12.2010")



                                                             

        result = f.clean("13.30.05 12.21.2010")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010 13:30:05")



                                                             

        result = f.clean("13.30 12-21-2010")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010 13:30:00")



    def test_localized_dateTimeField_with_inputformat(self):

        

        f = forms.DateTimeField(

            input_formats=["%H.%M.%S %m.%d.%Y", "%H.%M %m-%d-%Y"], localize=True

        )

                                                            

        with self.assertRaises(ValidationError):

            f.clean("2010/12/21 13:30:05")

        with self.assertRaises(ValidationError):

            f.clean("1:30:05 PM 21/12/2010")

        with self.assertRaises(ValidationError):

            f.clean("13:30:05 21.12.2010")



                                                             

        result = f.clean("13.30.05 12.21.2010")

        self.assertEqual(datetime(2010, 12, 21, 13, 30, 5), result)

                                     

        self.assertEqual(

            f.clean("2010-12-21 13:30:05"),

            datetime(2010, 12, 21, 13, 30, 5),

        )

                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010 13:30:05")



                                                             

        result = f.clean("13.30 12-21-2010")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "21.12.2010 13:30:00")





@override_settings(DATETIME_INPUT_FORMATS=["%I:%M:%S %p %d/%m/%Y", "%I:%M %p %d-%m-%Y"])

class CustomDateTimeInputFormatsTests(SimpleTestCase):

    @classmethod

    def setUpClass(cls):

        cls.enterClassContext(translation.override(None))

        super().setUpClass()



    def test_dateTimeField(self):

        

        f = forms.DateTimeField()

                                                            

        with self.assertRaises(ValidationError):

            f.clean("2010/12/21 13:30:05")



                                                             

        result = f.clean("1:30:05 PM 21/12/2010")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30, 5))



                                             

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:05 PM 21/12/2010")



                                                                              

        result = f.clean("1:30 PM 21-12-2010")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:00 PM 21/12/2010")



    def test_localized_dateTimeField(self):

        

        f = forms.DateTimeField(localize=True)

                                                            

        with self.assertRaises(ValidationError):

            f.clean("2010/12/21 13:30:05")



                                                             

        result = f.clean("1:30:05 PM 21/12/2010")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:05 PM 21/12/2010")



                                                             

        result = f.clean("1:30 PM 21-12-2010")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:00 PM 21/12/2010")



    def test_dateTimeField_with_inputformat(self):

        

        f = forms.DateTimeField(input_formats=["%m.%d.%Y %H:%M:%S", "%m-%d-%Y %H:%M"])

                                                            

        with self.assertRaises(ValidationError):

            f.clean("13:30:05 21.12.2010")

        with self.assertRaises(ValidationError):

            f.clean("2010/12/21 13:30:05")



                                                             

        result = f.clean("12.21.2010 13:30:05")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:05 PM 21/12/2010")



                                                             

        result = f.clean("12-21-2010 13:30")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:00 PM 21/12/2010")



    def test_localized_dateTimeField_with_inputformat(self):

        

        f = forms.DateTimeField(

            input_formats=["%m.%d.%Y %H:%M:%S", "%m-%d-%Y %H:%M"], localize=True

        )

                                                            

        with self.assertRaises(ValidationError):

            f.clean("13:30:05 21.12.2010")

        with self.assertRaises(ValidationError):

            f.clean("2010/12/21 13:30:05")



                                                             

        result = f.clean("12.21.2010 13:30:05")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:05 PM 21/12/2010")



                                                             

        result = f.clean("12-21-2010 13:30")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "01:30:00 PM 21/12/2010")





class SimpleDateTimeFormatTests(SimpleTestCase):

    def test_dateTimeField(self):

        

        f = forms.DateTimeField()

                                                            

        with self.assertRaises(ValidationError):

            f.clean("13:30:05 21.12.2010")



                                                             

        result = f.clean("2010-12-21 13:30:05")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21 13:30:05")



                                                                              

        result = f.clean("12/21/2010 13:30:05")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30, 5))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21 13:30:05")



    def test_localized_dateTimeField(self):

        

        f = forms.DateTimeField()

                                                            

        with self.assertRaises(ValidationError):

            f.clean("13:30:05 21.12.2010")



                                                             

        result = f.clean("2010-12-21 13:30:05")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21 13:30:05")



                                                             

        result = f.clean("12/21/2010 13:30:05")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30, 5))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21 13:30:05")



    def test_dateTimeField_with_inputformat(self):

        

        f = forms.DateTimeField(

            input_formats=["%I:%M:%S %p %d.%m.%Y", "%I:%M %p %d-%m-%Y"]

        )

                                                            

        with self.assertRaises(ValidationError):

            f.clean("2010/12/21 13:30:05")



                                                             

        result = f.clean("1:30:05 PM 21.12.2010")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21 13:30:05")



                                                             

        result = f.clean("1:30 PM 21-12-2010")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21 13:30:00")



    def test_localized_dateTimeField_with_inputformat(self):

        

        f = forms.DateTimeField(

            input_formats=["%I:%M:%S %p %d.%m.%Y", "%I:%M %p %d-%m-%Y"], localize=True

        )

                                                            

        with self.assertRaises(ValidationError):

            f.clean("2010/12/21 13:30:05")



                                                             

        result = f.clean("1:30:05 PM 21.12.2010")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30, 5))



                                                                

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21 13:30:05")



                                                             

        result = f.clean("1:30 PM 21-12-2010")

        self.assertEqual(result, datetime(2010, 12, 21, 13, 30))



                                                               

        text = f.widget.format_value(result)

        self.assertEqual(text, "2010-12-21 13:30:00")

