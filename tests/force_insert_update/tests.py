from django.core.exceptions import ObjectNotUpdated

from django.db import DatabaseError, IntegrityError, models, transaction

from django.test import TestCase



from .models import (

    Counter,

    DiamondSubSubCounter,

    InheritedCounter,

    OtherSubCounter,

    ProxyCounter,

    SubCounter,

    SubSubCounter,

    WithCustomPK,

)





class ForceTests(TestCase):

    def test_force_update(self):

        c = Counter.objects.create(name="one", value=1)



                         

        c.value = 2

        c.save()

                                   

        c.value = 3

        c.save(force_update=True)



                                                                       

                   

        c.value = 4

        msg = "Cannot force both insert and updating in model saving."

        with self.assertRaisesMessage(ValueError, msg):

            c.save(force_insert=True, force_update=True)



                                                                              

                

        c1 = Counter(name="two", value=2)

        msg = "Cannot force an update in save() with no primary key."

        with self.assertRaisesMessage(ValueError, msg):

            with transaction.atomic():

                c1.save(force_update=True)

        c1.save(force_insert=True)



                                                                    

        c.value = 5

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                c.save(force_insert=True)



                                                                               

                                                 

        obj = WithCustomPK(name=1, value=1)

        msg = "Forced update did not affect any rows."

                                                                           

        exceptions = [DatabaseError, ObjectNotUpdated, WithCustomPK.NotUpdated]

        for exception in exceptions:

            with (

                self.subTest(exception),

                self.assertRaisesMessage(DatabaseError, msg),

                transaction.atomic(),

            ):

                obj.save(force_update=True)





class InheritanceTests(TestCase):

    def test_force_update_on_inherited_model(self):

        a = InheritedCounter(name="count", value=1, tag="spam")

        a.save()

        a.save(force_update=True)



    def test_force_update_on_proxy_model(self):

        a = ProxyCounter(name="count", value=1)

        a.save()

        a.save(force_update=True)



    def test_force_update_on_inherited_model_without_fields(self):

        

        a = SubCounter(name="count", value=1)

        a.save()

        a.value = 2

        a.save(force_update=True)





class ForceInsertInheritanceTests(TestCase):

    def test_force_insert_not_bool_or_tuple(self):

        msg = "force_insert must be a bool or tuple."

        with self.assertRaisesMessage(TypeError, msg), transaction.atomic():

            Counter().save(force_insert=1)

        with self.assertRaisesMessage(TypeError, msg), transaction.atomic():

            Counter().save(force_insert="test")

        with self.assertRaisesMessage(TypeError, msg), transaction.atomic():

            Counter().save(force_insert=[])



    def test_force_insert_not_model(self):

        msg = f"Invalid force_insert member. {object!r} must be a model subclass."

        with self.assertRaisesMessage(TypeError, msg), transaction.atomic():

            Counter().save(force_insert=(object,))

        instance = Counter()

        msg = f"Invalid force_insert member. {instance!r} must be a model subclass."

        with self.assertRaisesMessage(TypeError, msg), transaction.atomic():

            Counter().save(force_insert=(instance,))



    def test_force_insert_not_base(self):

        msg = "Invalid force_insert member. SubCounter must be a base of Counter."

        with self.assertRaisesMessage(TypeError, msg):

            Counter().save(force_insert=(SubCounter,))



    def test_force_insert_false(self):

        with self.assertNumQueries(3):

            obj = SubCounter.objects.create(pk=1, value=0)

        with self.assertNumQueries(2):

            SubCounter(pk=obj.pk, value=1).save()

        obj.refresh_from_db()

        self.assertEqual(obj.value, 1)

        with self.assertNumQueries(2):

            SubCounter(pk=obj.pk, value=2).save(force_insert=False)

        obj.refresh_from_db()

        self.assertEqual(obj.value, 2)

        with self.assertNumQueries(2):

            SubCounter(pk=obj.pk, value=3).save(force_insert=())

        obj.refresh_from_db()

        self.assertEqual(obj.value, 3)



    def test_force_insert_false_with_existing_parent(self):

        parent = Counter.objects.create(pk=1, value=1)

        with self.assertNumQueries(2):

            SubCounter.objects.create(pk=parent.pk, value=2)



    def test_force_insert_parent(self):

        with self.assertNumQueries(3):

            SubCounter(pk=1, value=1).save(force_insert=True)

                                                           

        with self.assertNumQueries(2):

            SubCounter(pk=2, value=1).save(force_insert=(Counter,))

        with self.assertNumQueries(2):

            SubCounter(pk=3, value=1).save(force_insert=(models.Model,))



    def test_force_insert_with_grandparent(self):

        with self.assertNumQueries(4):

            SubSubCounter(pk=1, value=1).save(force_insert=True)

                                                                    

        with self.assertNumQueries(3):

            SubSubCounter(pk=2, value=1).save(force_insert=(models.Model,))

        with self.assertNumQueries(3):

            SubSubCounter(pk=3, value=1).save(force_insert=(Counter,))

                                            

        with self.assertNumQueries(4):

            SubSubCounter(pk=4, value=1).save(force_insert=(SubCounter,))



    def test_force_insert_with_existing_grandparent(self):

                                           

        grandparent = Counter.objects.create(pk=1, value=1)

        with self.assertNumQueries(4):

            SubSubCounter(pk=grandparent.pk, value=1).save(force_insert=True)

                                                                      

        grandparent = Counter.objects.create(pk=2, value=1)

        with self.assertNumQueries(3):

            SubSubCounter(pk=grandparent.pk, value=1).save(force_insert=(SubCounter,))

                                                                    

        grandparent = Counter.objects.create(pk=3, value=1)

        with self.assertRaises(IntegrityError), transaction.atomic():

            SubSubCounter(pk=grandparent.pk, value=1).save(force_insert=(Counter,))



    def test_force_insert_diamond_mti(self):

                                   

        with self.assertNumQueries(4):

            DiamondSubSubCounter(pk=1, value=1).save(

                force_insert=(Counter, SubCounter, OtherSubCounter)

            )

        with self.assertNumQueries(4):

            DiamondSubSubCounter(pk=2, value=1).save(force_insert=(models.Model,))

                                                                            

        with self.assertNumQueries(5):

            DiamondSubSubCounter(pk=3, value=1).save(

                force_insert=(SubCounter, OtherSubCounter)

            )

        grandparent = Counter.objects.create(pk=4, value=1)

        with self.assertNumQueries(4):

            DiamondSubSubCounter(pk=grandparent.pk, value=1).save(

                force_insert=(SubCounter, OtherSubCounter),

            )

                                                          

        grandparent = Counter.objects.create(pk=5, value=1)

        with self.assertRaises(IntegrityError), transaction.atomic():

            DiamondSubSubCounter(pk=grandparent.pk, value=1).save(

                force_insert=(models.Model,)

            )

