from django.core.checks import Error

from django.core.checks.translation import (

    check_language_settings_consistent,

    check_setting_language_code,

    check_setting_languages,

    check_setting_languages_bidi,

)

from django.test import SimpleTestCase, override_settings





class TranslationCheckTests(SimpleTestCase):

    def setUp(self):

        self.valid_tags = (

            "en",            

            "mas",            

            "sgn-ase",                    

            "fr-CA",                   

            "es-419",                   

            "zh-Hans",                   

            "ca-ES-valencia",                           

                                                     

            "sr@latin",                   

        )

        self.invalid_tags = (

            None,                       

            123,                      

            b"en",                        

            "eü",                         

            "en_US",                  

            "en--us",                 

            "-en",                      

            "en-",                       

            "en-US.UTF-8",                                    

            "en_US.UTF-8",                                                    

            "ca_ES@valencia",                                                   

                                                     

                                                                

        )



    def test_valid_language_code(self):

        for tag in self.valid_tags:

            with self.subTest(tag), self.settings(LANGUAGE_CODE=tag):

                self.assertEqual(check_setting_language_code(None), [])



    def test_invalid_language_code(self):

        msg = "You have provided an invalid value for the LANGUAGE_CODE setting: %r."

        for tag in self.invalid_tags:

            with self.subTest(tag), self.settings(LANGUAGE_CODE=tag):

                self.assertEqual(

                    check_setting_language_code(None),

                    [

                        Error(msg % tag, id="translation.E001"),

                    ],

                )



    def test_valid_languages(self):

        for tag in self.valid_tags:

            with self.subTest(tag), self.settings(LANGUAGES=[(tag, tag)]):

                self.assertEqual(check_setting_languages(None), [])



    def test_invalid_languages(self):

        msg = "You have provided an invalid language code in the LANGUAGES setting: %r."

        for tag in self.invalid_tags:

            with self.subTest(tag), self.settings(LANGUAGES=[(tag, tag)]):

                self.assertEqual(

                    check_setting_languages(None),

                    [

                        Error(msg % tag, id="translation.E002"),

                    ],

                )



    def test_valid_languages_bidi(self):

        for tag in self.valid_tags:

            with self.subTest(tag), self.settings(LANGUAGES_BIDI=[tag]):

                self.assertEqual(check_setting_languages_bidi(None), [])



    def test_invalid_languages_bidi(self):

        msg = (

            "You have provided an invalid language code in the LANGUAGES_BIDI setting: "

            "%r."

        )

        for tag in self.invalid_tags:

            with self.subTest(tag), self.settings(LANGUAGES_BIDI=[tag]):

                self.assertEqual(

                    check_setting_languages_bidi(None),

                    [

                        Error(msg % tag, id="translation.E003"),

                    ],

                )



    @override_settings(USE_I18N=True, LANGUAGES=[("en", "English")])

    def test_inconsistent_language_settings(self):

        msg = (

            "You have provided a value for the LANGUAGE_CODE setting that is "

            "not in the LANGUAGES setting."

        )

        for tag in ["fr", "fr-CA", "fr-357"]:

            with self.subTest(tag), self.settings(LANGUAGE_CODE=tag):

                self.assertEqual(

                    check_language_settings_consistent(None),

                    [

                        Error(msg, id="translation.E004"),

                    ],

                )



    @override_settings(

        USE_I18N=True,

        LANGUAGES=[

            ("de", "German"),

            ("es", "Spanish"),

            ("fr", "French"),

            ("ca", "Catalan"),

        ],

    )

    def test_valid_variant_consistent_language_settings(self):

        tests = [

                                

            "fr-CA",

            "es-419",

            "de-at",

                                          

            "ca-ES-valencia",

        ]

        for tag in tests:

            with self.subTest(tag), self.settings(LANGUAGE_CODE=tag):

                self.assertEqual(check_language_settings_consistent(None), [])

