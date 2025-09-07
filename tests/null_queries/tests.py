from django.core.exceptions import FieldError

from django.test import TestCase



from .models import Choice, Inner, OuterA, OuterB, Poll





class NullQueriesTests(TestCase):

    def test_none_as_null(self):

        

        p1 = Poll(question="Why?")

        p1.save()

        c1 = Choice(poll=p1, choice="Because.")

        c1.save()

        c2 = Choice(poll=p1, choice="Why Not?")

        c2.save()



                                                                        

                                            

        self.assertSequenceEqual(Choice.objects.filter(choice__exact=None), [])



                                             

        self.assertSequenceEqual(Choice.objects.filter(choice__iexact=None), [])



                                                           

        self.assertSequenceEqual(

            Choice.objects.exclude(choice=None).order_by("id"), [c1, c2]

        )



                                                            

        msg = (

            "Cannot resolve keyword 'foo' into field. Choices are: choice, id, poll, "

            "poll_id"

        )

        with self.assertRaisesMessage(FieldError, msg):

            Choice.objects.filter(foo__exact=None)



                                                                    

        with self.assertRaisesMessage(ValueError, "Cannot use None as a query value"):

            Choice.objects.filter(id__gt=None)



    def test_unsaved(self):

        poll = Poll(question="How?")

        msg = (

            "'Poll' instance needs to have a primary key value before this "

            "relationship can be used."

        )

        with self.assertRaisesMessage(ValueError, msg):

            poll.choice_set.all()



    def test_reverse_relations(self):

        

        obj = OuterA.objects.create()

        self.assertSequenceEqual(OuterA.objects.filter(inner__third=None), [obj])

        self.assertSequenceEqual(OuterA.objects.filter(inner__third__data=None), [obj])



        inner = Inner.objects.create(first=obj)

        self.assertSequenceEqual(

            Inner.objects.filter(first__inner__third=None), [inner]

        )



                                                                         

                            

        outerb = OuterB.objects.create(data="reverse")

        self.assertSequenceEqual(OuterB.objects.filter(inner__isnull=False), [])

        Inner.objects.create(first=obj)

        self.assertSequenceEqual(OuterB.objects.exclude(inner__isnull=False), [outerb])

