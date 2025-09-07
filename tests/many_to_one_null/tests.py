from django.test import TestCase



from .models import Article, Car, Driver, Reporter





class ManyToOneNullTests(TestCase):

    @classmethod

    def setUpTestData(cls):

                            

        cls.r = Reporter(name="John Smith")

        cls.r.save()

                            

        cls.a = Article(headline="First", reporter=cls.r)

        cls.a.save()

                                                    

        cls.a2 = cls.r.article_set.create(headline="Second")

                                                                        

        cls.a3 = Article(headline="Third", reporter=None)

        cls.a3.save()

                                             

        cls.r2 = Reporter(name="Paul Jones")

        cls.r2.save()

        cls.a4 = cls.r2.article_set.create(headline="Fourth")



    def test_get_related(self):

        self.assertEqual(self.a.reporter.id, self.r.id)

                                                                        

        r = self.a.reporter

        self.assertEqual(r.id, self.r.id)



    def test_created_via_related_set(self):

        self.assertEqual(self.a2.reporter.id, self.r.id)



    def test_related_set(self):

                                                                        

        self.assertSequenceEqual(self.r.article_set.all(), [self.a, self.a2])

        self.assertSequenceEqual(

            self.r.article_set.filter(headline__startswith="Fir"), [self.a]

        )

        self.assertEqual(self.r.article_set.count(), 2)



    def test_created_without_related(self):

        self.assertIsNone(self.a3.reporter)

                                               

        a3 = Article.objects.get(pk=self.a3.pk)

        with self.assertRaises(AttributeError):

            getattr(a3.reporter, "id")

                                                                  

                                         

        self.assertIsNone(a3.reporter)

                                                             

                                  

        self.assertSequenceEqual(

            Article.objects.filter(reporter__isnull=True), [self.a3]

        )

                                                                           

                           

        self.assertSequenceEqual(Article.objects.filter(reporter=None), [self.a3])

                                                

        self.assertSequenceEqual(self.r.article_set.all(), [self.a, self.a2])

        self.r.article_set.add(a3)

        self.assertSequenceEqual(

            self.r.article_set.all(),

            [self.a, self.a2, self.a3],

        )

                                                                        

        self.r.article_set.remove(a3)

        self.assertSequenceEqual(self.r.article_set.all(), [self.a, self.a2])

        self.assertSequenceEqual(

            Article.objects.filter(reporter__isnull=True), [self.a3]

        )



    def test_remove_from_wrong_set(self):

        self.assertSequenceEqual(self.r2.article_set.all(), [self.a4])

                                                           

        with self.assertRaises(Reporter.DoesNotExist):

            self.r.article_set.remove(self.a4)

        self.assertSequenceEqual(self.r2.article_set.all(), [self.a4])



    def test_set(self):

                                                                              

                                                                          

               

        self.r2.article_set.set([self.a2, self.a3])

        self.assertSequenceEqual(self.r2.article_set.all(), [self.a2, self.a3])

                                     

        self.r2.article_set.set([self.a3, self.a4], clear=True)

        self.assertSequenceEqual(self.r2.article_set.all(), [self.a4, self.a3])

                                   

        self.r2.article_set.set([])

        self.assertSequenceEqual(self.r2.article_set.all(), [])

        self.assertSequenceEqual(

            Article.objects.filter(reporter__isnull=True),

            [self.a4, self.a2, self.a3],

        )



    def test_set_clear_non_bulk(self):

                                                                      

        with self.assertNumQueries(4):

            self.r.article_set.set([self.a], bulk=False, clear=True)



    def test_assign_clear_related_set(self):

                                                                             

                                                                            

                      

        self.r2.article_set.set([self.a2, self.a3])

        self.assertSequenceEqual(self.r2.article_set.all(), [self.a2, self.a3])

                                   

        self.r.article_set.clear()

        self.assertSequenceEqual(self.r.article_set.all(), [])

        self.assertSequenceEqual(

            Article.objects.filter(reporter__isnull=True),

            [self.a, self.a4],

        )



    def test_assign_with_queryset(self):

                                                                    

                                                                    

                                        

        self.r2.article_set.set([self.a2, self.a3])



        qs = self.r2.article_set.filter(headline="Second")

        self.r2.article_set.set(qs)



        self.assertEqual(1, self.r2.article_set.count())

        self.assertEqual(1, qs.count())



    def test_add_efficiency(self):

        r = Reporter.objects.create()

        articles = []

        for _ in range(3):

            articles.append(Article.objects.create())

        with self.assertNumQueries(1):

            r.article_set.add(*articles)

        self.assertEqual(r.article_set.count(), 3)



    def test_clear_efficiency(self):

        r = Reporter.objects.create()

        for _ in range(3):

            r.article_set.create()

        with self.assertNumQueries(1):

            r.article_set.clear()

        self.assertEqual(r.article_set.count(), 0)



    def test_related_null_to_field(self):

        c1 = Car.objects.create()

        d1 = Driver.objects.create()

        self.assertIs(d1.car, None)

        with self.assertNumQueries(0):

            self.assertEqual(list(c1.drivers.all()), [])



    def test_unsaved(self):

        msg = (

            "'Car' instance needs to have a primary key value before this relationship "

            "can be used."

        )

        with self.assertRaisesMessage(ValueError, msg):

            Car(make="Ford").drivers.all()



    def test_related_null_to_field_related_managers(self):

        car = Car.objects.create(make=None)

        driver = Driver.objects.create()

        msg = (

            f'"{car!r}" needs to have a value for field "make" before this '

            f"relationship can be used."

        )

        with self.assertRaisesMessage(ValueError, msg):

            car.drivers.add(driver)

        with self.assertRaisesMessage(ValueError, msg):

            car.drivers.create()

        with self.assertRaisesMessage(ValueError, msg):

            car.drivers.get_or_create()

        with self.assertRaisesMessage(ValueError, msg):

            car.drivers.update_or_create()

        with self.assertRaisesMessage(ValueError, msg):

            car.drivers.remove(driver)

        with self.assertRaisesMessage(ValueError, msg):

            car.drivers.clear()

        with self.assertRaisesMessage(ValueError, msg):

            car.drivers.set([driver])



        with self.assertNumQueries(0):

            self.assertEqual(car.drivers.count(), 0)

