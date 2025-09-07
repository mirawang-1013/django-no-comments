import os

import shutil

from unittest import skipIf



from django.core.exceptions import ImproperlyConfigured

from django.core.files import File

from django.core.files.images import ImageFile

from django.db.models import signals

from django.test import TestCase

from django.test.testcases import SerializeMixin



try:

    from .models import Image

except ImproperlyConfigured:

    Image = None



if Image:

    from .models import (

        Person,

        PersonDimensionsFirst,

        PersonNoReadImage,

        PersonTwoImages,

        PersonWithHeight,

        PersonWithHeightAndWidth,

        TestImageFieldFile,

        temp_storage_dir,

    )

else:

                                                                               

    class Person:

        pass



    PersonWithHeight = PersonWithHeightAndWidth = PersonDimensionsFirst = Person

    PersonTwoImages = PersonNoReadImage = Person





class ImageFieldTestMixin(SerializeMixin):

    



    lockfile = __file__



                                    

    PersonModel = PersonWithHeightAndWidth

                                           

    File = ImageFile



    def setUp(self):

        

        if os.path.exists(temp_storage_dir):

            shutil.rmtree(temp_storage_dir)

        os.mkdir(temp_storage_dir)

        self.addCleanup(shutil.rmtree, temp_storage_dir)

        file_path1 = os.path.join(os.path.dirname(__file__), "4x8.png")

        self.file1 = self.File(open(file_path1, "rb"), name="4x8.png")

        self.addCleanup(self.file1.close)

        file_path2 = os.path.join(os.path.dirname(__file__), "8x4.png")

        self.file2 = self.File(open(file_path2, "rb"), name="8x4.png")

        self.addCleanup(self.file2.close)



    def check_dimensions(self, instance, width, height, field_name="mugshot"):

        

        field = getattr(instance, field_name)

                                                 

        if width is None and height is None:

            with self.assertRaises(ValueError):

                getattr(field, "width")

            with self.assertRaises(ValueError):

                getattr(field, "height")

        else:

            self.assertEqual(field.width, width)

            self.assertEqual(field.height, height)



                                                         

        width_field_name = field_name + "_width"

        if hasattr(instance, width_field_name):

            self.assertEqual(getattr(instance, width_field_name), width)

        height_field_name = field_name + "_height"

        if hasattr(instance, height_field_name):

            self.assertEqual(getattr(instance, height_field_name), height)





@skipIf(Image is None, "Pillow is required to test ImageField")

class ImageFieldTests(ImageFieldTestMixin, TestCase):

    



    def test_equal_notequal_hash(self):

        

                                                     

        p1 = self.PersonModel(name="Joe")

        p1.mugshot.save("mug", self.file1)

        p2 = self.PersonModel(name="Bob")

        p2.mugshot.save("mug", self.file2)

        self.assertIs(p1.mugshot == p2.mugshot, False)

        self.assertIs(p1.mugshot != p2.mugshot, True)



                                                          

        p1_db = self.PersonModel.objects.get(name="Joe")

        self.assertIs(p1_db.mugshot == p2.mugshot, False)

        self.assertIs(p1_db.mugshot != p2.mugshot, True)



                                                           

        self.assertIs(p1_db.mugshot == p1.mugshot, True)

        self.assertEqual(hash(p1_db.mugshot), hash(p1.mugshot))

        self.assertIs(p1_db.mugshot != p1.mugshot, False)



    def test_instantiate_missing(self):

        

        p = self.PersonModel(name="Joan")

        p.mugshot.save("shot", self.file1)

        p = self.PersonModel.objects.get(name="Joan")

        path = p.mugshot.path

        shutil.move(path, path + ".moved")

        self.PersonModel.objects.get(name="Joan")



    def test_delete_when_missing(self):

        

        p = self.PersonModel(name="Fred")

        p.mugshot.save("shot", self.file1)

        os.remove(p.mugshot.path)

        p.delete()



    def test_size_method(self):

        

        p = self.PersonModel(name="Joan")

        p.mugshot.save("shot", self.file1)



                                      

        p = self.PersonModel.objects.get(name="Joan")

                                       

        self.assertIs(p.mugshot.closed, True)



                                                                     

        p.mugshot.size

        self.assertIs(p.mugshot.closed, True)



    def test_pickle(self):

        

        import pickle



        p = Person(name="Joe")

        p.mugshot.save("mug", self.file1)

        dump = pickle.dumps(p)



        loaded_p = pickle.loads(dump)

        self.assertEqual(p.mugshot, loaded_p.mugshot)

        self.assertEqual(p.mugshot.url, loaded_p.mugshot.url)

        self.assertEqual(p.mugshot.storage, loaded_p.mugshot.storage)

        self.assertEqual(p.mugshot.instance, loaded_p.mugshot.instance)

        self.assertEqual(p.mugshot.field, loaded_p.mugshot.field)



        mugshot_dump = pickle.dumps(p.mugshot)

        loaded_mugshot = pickle.loads(mugshot_dump)

        self.assertEqual(p.mugshot, loaded_mugshot)

        self.assertEqual(p.mugshot.url, loaded_mugshot.url)

        self.assertEqual(p.mugshot.storage, loaded_mugshot.storage)

        self.assertEqual(p.mugshot.instance, loaded_mugshot.instance)

        self.assertEqual(p.mugshot.field, loaded_mugshot.field)



    def test_defer(self):

        self.PersonModel.objects.create(name="Joe", mugshot=self.file1)

        with self.assertNumQueries(1):

            qs = list(self.PersonModel.objects.defer("mugshot"))

        with self.assertNumQueries(0):

            self.assertEqual(qs[0].name, "Joe")





@skipIf(Image is None, "Pillow is required to test ImageField")

class ImageFieldTwoDimensionsTests(ImageFieldTestMixin, TestCase):

    



    def test_constructor(self):

        

        p = self.PersonModel(name="Joe", mugshot=self.file1)

        self.check_dimensions(p, 4, 8)

        p.save()

        self.check_dimensions(p, 4, 8)



    def test_image_after_constructor(self):

        

        p = self.PersonModel(name="Joe")

                                                                       

                                                                          

                                        

        self.assertIsInstance(p.mugshot, TestImageFieldFile)

        self.assertFalse(p.mugshot)



                                                      

        p = self.PersonModel(name="Joe")

        p.mugshot = self.file1

        self.check_dimensions(p, 4, 8)



    def test_create(self):

        

        p = self.PersonModel.objects.create(name="Joe", mugshot=self.file1)

        self.check_dimensions(p, 4, 8)



    def test_default_value(self):

        

        p = self.PersonModel()

        self.assertIsInstance(p.mugshot, TestImageFieldFile)

        self.assertFalse(p.mugshot)



    def test_assignment_to_None(self):

        

        p = self.PersonModel(name="Joe", mugshot=self.file1)

        self.check_dimensions(p, 4, 8)



                                                                        

        p.mugshot = None

        self.check_dimensions(p, None, None)



        p.mugshot = self.file2

        self.check_dimensions(p, 8, 4)



    def test_field_save_and_delete_methods(self):

        

        p = self.PersonModel(name="Joe")

        p.mugshot.save("mug", self.file1)

        self.check_dimensions(p, 4, 8)



                                              

        p.mugshot.save("mug", self.file2)

        self.check_dimensions(p, 8, 4)



                                                                

        p.mugshot.delete(save=False)

        self.assertIsNone(p.mugshot.name)

        self.check_dimensions(p, None, None)



    def test_dimensions(self):

        

        p = self.PersonModel(name="Joe")



                                                     

        p.mugshot.save("mug", self.file1)

        self.check_dimensions(p, 4, 8)



                                                       

        p = self.PersonModel.objects.get(name="Joe")

                                                                      

                                                                        

                     

        self.assertIs(p.mugshot.was_opened, False)

        self.check_dimensions(p, 4, 8)

                                                                          

                 

        self.assertIs(p.mugshot.was_opened, True)

                                                                         

                                                                  

        p.mugshot.was_opened = False

        self.check_dimensions(p, 4, 8)

        self.assertIs(p.mugshot.was_opened, False)



                                                                         

                 

        p.mugshot = self.file2

        self.check_dimensions(p, 8, 4)

                                                                          

        self.assertIs(p.mugshot.was_opened, True)





@skipIf(Image is None, "Pillow is required to test ImageField")

class ImageFieldNoDimensionsTests(ImageFieldTwoDimensionsTests):

    



    PersonModel = Person



    def test_post_init_not_connected(self):

        person_model_id = id(self.PersonModel)

        self.assertNotIn(

            person_model_id,

            [sender_id for (_, sender_id), *_ in signals.post_init.receivers],

        )



    def test_save_does_not_close_file(self):

        p = self.PersonModel(name="Joe")

        p.mugshot.save("mug", self.file1)

        with p.mugshot as f:

                                                   

            self.assertEqual(f.tell(), 0)





@skipIf(Image is None, "Pillow is required to test ImageField")

class ImageFieldOneDimensionTests(ImageFieldTwoDimensionsTests):

    



    PersonModel = PersonWithHeight





@skipIf(Image is None, "Pillow is required to test ImageField")

class ImageFieldDimensionsFirstTests(ImageFieldTwoDimensionsTests):

    



    PersonModel = PersonDimensionsFirst





@skipIf(Image is None, "Pillow is required to test ImageField")

class ImageFieldUsingFileTests(ImageFieldTwoDimensionsTests):

    



    PersonModel = PersonDimensionsFirst

    File = File





@skipIf(Image is None, "Pillow is required to test ImageField")

class TwoImageFieldTests(ImageFieldTestMixin, TestCase):

    



    PersonModel = PersonTwoImages



    def test_constructor(self):

        p = self.PersonModel(mugshot=self.file1, headshot=self.file2)

        self.check_dimensions(p, 4, 8, "mugshot")

        self.check_dimensions(p, 8, 4, "headshot")

        p.save()

        self.check_dimensions(p, 4, 8, "mugshot")

        self.check_dimensions(p, 8, 4, "headshot")



    def test_create(self):

        p = self.PersonModel.objects.create(mugshot=self.file1, headshot=self.file2)

        self.check_dimensions(p, 4, 8)

        self.check_dimensions(p, 8, 4, "headshot")



    def test_assignment(self):

        p = self.PersonModel()

        self.check_dimensions(p, None, None, "mugshot")

        self.check_dimensions(p, None, None, "headshot")



        p.mugshot = self.file1

        self.check_dimensions(p, 4, 8, "mugshot")

        self.check_dimensions(p, None, None, "headshot")

        p.headshot = self.file2

        self.check_dimensions(p, 4, 8, "mugshot")

        self.check_dimensions(p, 8, 4, "headshot")



                                              

        p.mugshot = None

        self.check_dimensions(p, None, None, "mugshot")

        self.check_dimensions(p, 8, 4, "headshot")

        p.headshot = None

        self.check_dimensions(p, None, None, "mugshot")

        self.check_dimensions(p, None, None, "headshot")



    def test_field_save_and_delete_methods(self):

        p = self.PersonModel(name="Joe")

        p.mugshot.save("mug", self.file1)

        self.check_dimensions(p, 4, 8, "mugshot")

        self.check_dimensions(p, None, None, "headshot")

        p.headshot.save("head", self.file2)

        self.check_dimensions(p, 4, 8, "mugshot")

        self.check_dimensions(p, 8, 4, "headshot")



                                                                           

                                                            

        p.headshot.delete(save=True)

        self.check_dimensions(p, 4, 8, "mugshot")

        self.check_dimensions(p, None, None, "headshot")

        p.mugshot.delete(save=False)

        self.check_dimensions(p, None, None, "mugshot")

        self.check_dimensions(p, None, None, "headshot")



    def test_dimensions(self):

        

        p = self.PersonModel(name="Joe")



                                                       

        p.mugshot.save("mug", self.file1)

        p.headshot.save("head", self.file2)

        self.check_dimensions(p, 4, 8, "mugshot")

        self.check_dimensions(p, 8, 4, "headshot")



                                                       

        p = self.PersonModel.objects.get(name="Joe")

                                                                      

                                                                        

                     

        self.assertIs(p.mugshot.was_opened, False)

        self.assertIs(p.headshot.was_opened, False)

        self.check_dimensions(p, 4, 8, "mugshot")

        self.check_dimensions(p, 8, 4, "headshot")

                                                                       

                           

        self.assertIs(p.mugshot.was_opened, True)

        self.assertIs(p.headshot.was_opened, True)

                                                                         

                                                                  

        p.mugshot.was_opened = False

        p.headshot.was_opened = False

        self.check_dimensions(p, 4, 8, "mugshot")

        self.check_dimensions(p, 8, 4, "headshot")

        self.assertIs(p.mugshot.was_opened, False)

        self.assertIs(p.headshot.was_opened, False)



                                                                         

                 

        p.mugshot = self.file2

        p.headshot = self.file1

        self.check_dimensions(p, 8, 4, "mugshot")

        self.check_dimensions(p, 4, 8, "headshot")

                                                                          

        self.assertIs(p.mugshot.was_opened, True)

        self.assertIs(p.headshot.was_opened, True)





@skipIf(Image is None, "Pillow is required to test ImageField")

class NoReadTests(ImageFieldTestMixin, TestCase):

    def test_width_height_correct_name_mangling_correct(self):

        instance1 = PersonNoReadImage()



        instance1.mugshot.save("mug", self.file1)



        self.assertEqual(instance1.mugshot_width, 4)

        self.assertEqual(instance1.mugshot_height, 8)



        instance1.save()



        self.assertEqual(instance1.mugshot_width, 4)

        self.assertEqual(instance1.mugshot_height, 8)



        instance2 = PersonNoReadImage()

        instance2.mugshot.save("mug", self.file1)

        instance2.save()



        self.assertNotEqual(instance1.mugshot.name, instance2.mugshot.name)



        self.assertEqual(instance1.mugshot_width, instance2.mugshot_width)

        self.assertEqual(instance1.mugshot_height, instance2.mugshot_height)

