from datetime import datetime



from django.db.models import Avg

from django.test import TestCase



from .models import Article, Comment, IndexErrorArticle, Person





class EarliestOrLatestTests(TestCase):

    



    @classmethod

    def setUpClass(cls):

        super().setUpClass()

        cls._article_get_latest_by = Article._meta.get_latest_by



    def tearDown(self):

        Article._meta.get_latest_by = self._article_get_latest_by



    def test_earliest(self):

                                                                               

        with self.assertRaises(Article.DoesNotExist):

            Article.objects.earliest()



        a1 = Article.objects.create(

            headline="Article 1",

            pub_date=datetime(2005, 7, 26),

            expire_date=datetime(2005, 9, 1),

        )

        a2 = Article.objects.create(

            headline="Article 2",

            pub_date=datetime(2005, 7, 27),

            expire_date=datetime(2005, 7, 28),

        )

        a3 = Article.objects.create(

            headline="Article 3",

            pub_date=datetime(2005, 7, 28),

            expire_date=datetime(2005, 8, 27),

        )

        a4 = Article.objects.create(

            headline="Article 4",

            pub_date=datetime(2005, 7, 28),

            expire_date=datetime(2005, 7, 30),

        )



                                   

        self.assertEqual(Article.objects.earliest(), a1)

                                                                

        self.assertEqual(

            Article.objects.filter(pub_date__gt=datetime(2005, 7, 26)).earliest(), a2

        )



                                                                           

                                                

        self.assertEqual(Article.objects.earliest("expire_date"), a2)

        self.assertEqual(

            Article.objects.filter(pub_date__gt=datetime(2005, 7, 26)).earliest(

                "expire_date"

            ),

            a2,

        )



                                                                         

                      

        self.assertEqual(Article.objects.order_by("id").earliest(), a1)



                                                                   

                           

        Article.objects.model._meta.get_latest_by = None

        with self.assertRaisesMessage(

            ValueError,

            "earliest() and latest() require either fields as positional "

            "arguments or 'get_latest_by' in the model's Meta.",

        ):

            Article.objects.earliest()



                                                          

        self.assertEqual(

            Article.objects.filter(pub_date=datetime(2005, 7, 28)).earliest(

                "pub_date", "expire_date"

            ),

            a4,

        )

                                                        

        self.assertEqual(

            Article.objects.filter(pub_date=datetime(2005, 7, 28)).earliest(

                "pub_date", "-expire_date"

            ),

            a3,

        )



                                            

        Article.objects.model._meta.get_latest_by = ("pub_date", "expire_date")

        self.assertEqual(

            Article.objects.filter(pub_date=datetime(2005, 7, 28)).earliest(), a4

        )



    def test_earliest_sliced_queryset(self):

        msg = "Cannot change a query once a slice has been taken."

        with self.assertRaisesMessage(TypeError, msg):

            Article.objects.all()[0:5].earliest()



    def test_latest(self):

                                                                             

        with self.assertRaises(Article.DoesNotExist):

            Article.objects.latest()



        a1 = Article.objects.create(

            headline="Article 1",

            pub_date=datetime(2005, 7, 26),

            expire_date=datetime(2005, 9, 1),

        )

        a2 = Article.objects.create(

            headline="Article 2",

            pub_date=datetime(2005, 7, 27),

            expire_date=datetime(2005, 7, 28),

        )

        a3 = Article.objects.create(

            headline="Article 3",

            pub_date=datetime(2005, 7, 27),

            expire_date=datetime(2005, 8, 27),

        )

        a4 = Article.objects.create(

            headline="Article 4",

            pub_date=datetime(2005, 7, 28),

            expire_date=datetime(2005, 7, 30),

        )



                                 

        self.assertEqual(Article.objects.latest(), a4)

                                                              

        self.assertEqual(

            Article.objects.filter(pub_date__lt=datetime(2005, 7, 27)).latest(), a1

        )



                                                                              

                                         

        self.assertEqual(Article.objects.latest("expire_date"), a1)

        self.assertEqual(

            Article.objects.filter(pub_date__gt=datetime(2005, 7, 26)).latest(

                "expire_date"

            ),

            a3,

        )



                                                                      

                   

        self.assertEqual(Article.objects.order_by("id").latest(), a4)



                                                               

        Article.objects.model._meta.get_latest_by = None

        with self.assertRaisesMessage(

            ValueError,

            "earliest() and latest() require either fields as positional "

            "arguments or 'get_latest_by' in the model's Meta.",

        ):

            Article.objects.latest()



                                                      

        self.assertEqual(

            Article.objects.filter(pub_date=datetime(2005, 7, 27)).latest(

                "pub_date", "expire_date"

            ),

            a3,

        )

                                                        

        self.assertEqual(

            Article.objects.filter(pub_date=datetime(2005, 7, 27)).latest(

                "pub_date", "-expire_date"

            ),

            a2,

        )



                                            

        Article.objects.model._meta.get_latest_by = ("pub_date", "expire_date")

        self.assertEqual(

            Article.objects.filter(pub_date=datetime(2005, 7, 27)).latest(), a3

        )



    def test_latest_sliced_queryset(self):

        msg = "Cannot change a query once a slice has been taken."

        with self.assertRaisesMessage(TypeError, msg):

            Article.objects.all()[0:5].latest()



    def test_latest_manual(self):

                                                                   

                                                                      

        Person.objects.create(name="Ralph", birthday=datetime(1950, 1, 1))

        p2 = Person.objects.create(name="Stephanie", birthday=datetime(1960, 2, 3))

        msg = (

            "earliest() and latest() require either fields as positional arguments "

            "or 'get_latest_by' in the model's Meta."

        )

        with self.assertRaisesMessage(ValueError, msg):

            Person.objects.latest()

        self.assertEqual(Person.objects.latest("birthday"), p2)





class TestFirstLast(TestCase):

    def test_first(self):

        p1 = Person.objects.create(name="Bob", birthday=datetime(1950, 1, 1))

        p2 = Person.objects.create(name="Alice", birthday=datetime(1961, 2, 3))

        self.assertEqual(Person.objects.first(), p1)

        self.assertEqual(Person.objects.order_by("name").first(), p2)

        self.assertEqual(

            Person.objects.filter(birthday__lte=datetime(1955, 1, 1)).first(), p1

        )

        self.assertIsNone(

            Person.objects.filter(birthday__lte=datetime(1940, 1, 1)).first()

        )



    def test_last(self):

        p1 = Person.objects.create(name="Alice", birthday=datetime(1950, 1, 1))

        p2 = Person.objects.create(name="Bob", birthday=datetime(1960, 2, 3))

                                       

        self.assertEqual(Person.objects.last(), p2)

        self.assertEqual(Person.objects.order_by("-name").last(), p1)

        self.assertEqual(

            Person.objects.filter(birthday__lte=datetime(1955, 1, 1)).last(), p1

        )

        self.assertIsNone(

            Person.objects.filter(birthday__lte=datetime(1940, 1, 1)).last()

        )



    def test_index_error_not_suppressed(self):

        



        def check():

                                                                            

                                               

            with self.assertRaises(IndexError):

                IndexErrorArticle.objects.all()[:10:2]

            with self.assertRaises(IndexError):

                IndexErrorArticle.objects.first()

            with self.assertRaises(IndexError):

                IndexErrorArticle.objects.last()



        check()



                                                                    

        IndexErrorArticle.objects.create(

            headline="Article 1",

            pub_date=datetime(2005, 7, 26),

            expire_date=datetime(2005, 9, 1),

        )

        check()



    def test_first_last_unordered_qs_aggregation_error(self):

        a1 = Article.objects.create(

            headline="Article 1",

            pub_date=datetime(2005, 7, 26),

            expire_date=datetime(2005, 9, 1),

        )

        Comment.objects.create(article=a1, likes_count=5)



        qs = Comment.objects.values("article").annotate(avg_likes=Avg("likes_count"))

        msg = (

            "Cannot use QuerySet.%s() on an unordered queryset performing aggregation. "

            "Add an ordering with order_by()."

        )

        with self.assertRaisesMessage(TypeError, msg % "first"):

            qs.first()

        with self.assertRaisesMessage(TypeError, msg % "last"):

            qs.last()

