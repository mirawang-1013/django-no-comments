from django.contrib.gis.db.models import Collect, Count, Extent, F, MakeLine, Q, Union

from django.contrib.gis.db.models.functions import Centroid

from django.contrib.gis.geos import GEOSGeometry, MultiPoint, Point

from django.db import NotSupportedError, connection

from django.test import TestCase, skipUnlessDBFeature

from django.test.utils import override_settings

from django.utils import timezone



from .models import Article, Author, Book, City, DirectoryEntry, Event, Location, Parcel





class RelatedGeoModelTest(TestCase):

    fixtures = ["initial"]



    def test02_select_related(self):

        

        qs1 = City.objects.order_by("id")

        qs2 = City.objects.order_by("id").select_related()

        qs3 = City.objects.order_by("id").select_related("location")



                                                    

        cities = (

            ("Aurora", "TX", -97.516111, 33.058333),

            ("Roswell", "NM", -104.528056, 33.387222),

            ("Kecksburg", "PA", -79.460734, 40.18476),

        )



        for qs in (qs1, qs2, qs3):

            for ref, c in zip(cities, qs):

                nm, st, lon, lat = ref

                self.assertEqual(nm, c.name)

                self.assertEqual(st, c.state)

                self.assertAlmostEqual(lon, c.location.point.x, 6)

                self.assertAlmostEqual(lat, c.location.point.y, 6)



    @skipUnlessDBFeature("supports_extent_aggr")

    def test_related_extent_aggregate(self):

        

                                                                      

        aggs = City.objects.aggregate(Extent("location__point"))



                                                                        

        all_extent = (-104.528056, 29.763374, -79.460734, 40.18476)

        txpa_extent = (-97.516111, 29.763374, -79.460734, 40.18476)

        e1 = City.objects.aggregate(Extent("location__point"))[

            "location__point__extent"

        ]

        e2 = City.objects.exclude(state="NM").aggregate(Extent("location__point"))[

            "location__point__extent"

        ]

        e3 = aggs["location__point__extent"]



                                                                              

                                                                       

                      

        tol = 4

        for ref, e in [(all_extent, e1), (txpa_extent, e2), (all_extent, e3)]:

            for ref_val, e_val in zip(ref, e):

                self.assertAlmostEqual(ref_val, e_val, tol)



    @skipUnlessDBFeature("supports_extent_aggr")

    def test_related_extent_annotate(self):

        

        cities = City.objects.annotate(

            points_extent=Extent("location__point")

        ).order_by("name")

        tol = 4

        self.assertAlmostEqual(

            cities[0].points_extent, (-97.516111, 33.058333, -97.516111, 33.058333), tol

        )



    @skipUnlessDBFeature("supports_union_aggr")

    def test_related_union_aggregate(self):

        

                                                                      

        aggs = City.objects.aggregate(Union("location__point"))



                                                                              

                                                                      

        p1 = Point(-104.528056, 33.387222)

        p2 = Point(-97.516111, 33.058333)

        p3 = Point(-79.460734, 40.18476)

        p4 = Point(-96.801611, 32.782057)

        p5 = Point(-95.363151, 29.763374)



                                                   

                                                                          

                                                                               

        ref_u1 = MultiPoint(p1, p2, p4, p5, p3, srid=4326)

        ref_u2 = MultiPoint(p2, p3, srid=4326)



        u1 = City.objects.aggregate(Union("location__point"))["location__point__union"]

        u2 = City.objects.exclude(

            name__in=("Roswell", "Houston", "Dallas", "Fort Worth"),

        ).aggregate(Union("location__point"))["location__point__union"]

        u3 = aggs["location__point__union"]

        self.assertEqual(type(u1), MultiPoint)

        self.assertEqual(type(u3), MultiPoint)



                                                                          

                                                             

        self.assertEqual({p.ewkt for p in ref_u1}, {p.ewkt for p in u1})

        self.assertEqual({p.ewkt for p in ref_u2}, {p.ewkt for p in u2})

        self.assertEqual({p.ewkt for p in ref_u1}, {p.ewkt for p in u3})



    def test05_select_related_fk_to_subclass(self):

        

                                    

        list(DirectoryEntry.objects.select_related())



    def test06_f_expressions(self):

        

                                                                              

                           

        b1 = GEOSGeometry(

            "POLYGON((-97.501205 33.052520,-97.501205 33.052576,"

            "-97.501150 33.052576,-97.501150 33.052520,-97.501205 33.052520))",

            srid=4326,

        )

        pcity = City.objects.get(name="Aurora")



                                                                            

                                                                           

                                       

        c1 = pcity.location.point

        c2 = c1.transform(2276, clone=True)

        b2 = c2.buffer(100)

        Parcel.objects.create(

            name="P1", city=pcity, center1=c1, center2=c2, border1=b1, border2=b2

        )



                                                                           

                                                                         

                                                                        

                                                            

        c1 = b1.centroid

        c2 = c1.transform(2276, clone=True)

        b2 = (

            b1

            if connection.features.supports_transform

            else b1.transform(2276, clone=True)

        )

        Parcel.objects.create(

            name="P2", city=pcity, center1=c1, center2=c2, border1=b1, border2=b2

        )



                                                                          

                 

        qs = Parcel.objects.filter(center1__within=F("border1"))

        self.assertEqual(1, len(qs))

        self.assertEqual("P2", qs[0].name)



                                                                               

                                        

        qs = Parcel.objects.filter(center2__within=F("border1"))

        if connection.features.supports_transform:

            self.assertEqual("P2", qs.get().name)

        else:

            msg = "This backend doesn't support the Transform function."

            with self.assertRaisesMessage(NotSupportedError, msg):

                list(qs)



                                                                          

                                              

        qs = Parcel.objects.filter(center1=F("city__location__point"))

        self.assertEqual(1, len(qs))

        self.assertEqual("P1", qs[0].name)



                                                                            

        qs = Parcel.objects.filter(border2__contains=F("city__location__point"))

        if connection.features.supports_transform:

            self.assertEqual("P1", qs.get().name)

        else:

            msg = "This backend doesn't support the Transform function."

            with self.assertRaisesMessage(NotSupportedError, msg):

                list(qs)



    def test07_values(self):

        

        gqs = Location.objects.all()

        gvqs = Location.objects.values()

        gvlqs = Location.objects.values_list()



                                                                           

                                    

        for m, d, t in zip(gqs, gvqs, gvlqs):

                                                                       

                                               

            self.assertIsInstance(d["point"], GEOSGeometry)

            self.assertIsInstance(t[1], GEOSGeometry)

            self.assertEqual(m.point, d["point"])

            self.assertEqual(m.point, t[1])



    @override_settings(USE_TZ=True)

    def test_07b_values(self):

        

        Event.objects.create(name="foo", when=timezone.now())

        list(Event.objects.values_list("when"))



    def test08_defer_only(self):

        

        qs = Location.objects.all().order_by("pk")

        def_qs = Location.objects.defer("point").order_by("pk")

        for loc, def_loc in zip(qs, def_qs):

            self.assertEqual(loc.point, def_loc.point)



    def test09_pk_relations(self):

        

                                                                    

                                                                            

                                                                            

                                                                  

        city_ids = (1, 2, 3, 4, 5)

        loc_ids = (1, 2, 3, 5, 4)

        ids_qs = City.objects.order_by("id").values("id", "location__id")

        for val_dict, c_id, l_id in zip(ids_qs, city_ids, loc_ids):

            self.assertEqual(val_dict["id"], c_id)

            self.assertEqual(val_dict["location__id"], l_id)



    def test10_combine(self):

        

        buf1 = City.objects.get(name="Aurora").location.point.buffer(0.1)

        buf2 = City.objects.get(name="Kecksburg").location.point.buffer(0.1)

        qs1 = City.objects.filter(location__point__within=buf1)

        qs2 = City.objects.filter(location__point__within=buf2)

        combined = qs1 | qs2

        names = [c.name for c in combined]

        self.assertEqual(2, len(names))

        self.assertIn("Aurora", names)

        self.assertIn("Kecksburg", names)



    @skipUnlessDBFeature("allows_group_by_lob")

    def test12a_count(self):

        

                                                                  

        dallas = City.objects.get(name="Dallas")



                                                                   

        loc = Location.objects.annotate(num_cities=Count("city")).get(

            id=dallas.location.id

        )

        self.assertEqual(2, loc.num_cities)



    def test12b_count(self):

        

                                                                               

                                                                           

                                                   

        qs = Author.objects.annotate(num_books=Count("books")).filter(num_books__gt=1)

        vqs = (

            Author.objects.values("name")

            .annotate(num_books=Count("books"))

            .filter(num_books__gt=1)

        )

        self.assertEqual(1, len(qs))

        self.assertEqual(3, qs[0].num_books)

        self.assertEqual(1, len(vqs))

        self.assertEqual(3, vqs[0]["num_books"])



    @skipUnlessDBFeature("allows_group_by_lob")

    def test13c_count(self):

        

        qs = (

            Location.objects.filter(id=5)

            .annotate(num_cities=Count("city"))

            .values("id", "point", "num_cities")

        )

        self.assertEqual(1, len(qs))

        self.assertEqual(2, qs[0]["num_cities"])

        self.assertIsInstance(qs[0]["point"], GEOSGeometry)



    def test13_select_related_null_fk(self):

        

        Book.objects.create(title="Without Author")

        b = Book.objects.select_related("author").get(title="Without Author")

                                                    

        self.assertIsNone(b.author)



    @skipUnlessDBFeature("supports_collect_aggr")

    def test_collect(self):

        

                          

                                                                  

                                

                         

                                      

                                                                            

             

                                                 

        ref_geom = GEOSGeometry(

            "MULTIPOINT(-97.516111 33.058333,-96.801611 32.782057,"

            "-95.363151 29.763374,-96.801611 32.782057)"

        )



        coll = City.objects.filter(state="TX").aggregate(Collect("location__point"))[

            "location__point__collect"

        ]

                                                                            

                                                           

        self.assertEqual(4, len(coll))

        self.assertTrue(ref_geom.equals(coll))



    @skipUnlessDBFeature("supports_collect_aggr")

    def test_collect_filter(self):

        qs = City.objects.annotate(

            parcel_center=Collect(

                "parcel__center1",

                filter=~Q(parcel__name__icontains="ignore"),

            ),

            parcel_center_nonexistent=Collect(

                "parcel__center1",

                filter=Q(parcel__name__icontains="nonexistent"),

            ),

            parcel_center_single=Collect(

                "parcel__center1",

                filter=Q(parcel__name__contains="Alpha"),

            ),

        )

        city = qs.get(name="Aurora")

        self.assertEqual(

            city.parcel_center.wkt,

            GEOSGeometry("MULTIPOINT (1.7128 -2.006, 4.7128 5.006)"),

        )

        self.assertIsNone(city.parcel_center_nonexistent)

        self.assertIn(

            city.parcel_center_single.wkt,

            [

                GEOSGeometry("MULTIPOINT (1.7128 -2.006)"),

                GEOSGeometry("POINT (1.7128 -2.006)"),                                 

            ],

        )



    @skipUnlessDBFeature("has_Centroid_function", "supports_collect_aggr")

    def test_centroid_collect_filter(self):

        qs = City.objects.annotate(

            parcel_centroid=Centroid(

                Collect(

                    "parcel__center1",

                    filter=~Q(parcel__name__icontains="ignore"),

                )

            )

        )

        city = qs.get(name="Aurora")

        if connection.ops.mariadb:

            self.assertIsNone(city.parcel_centroid)

        else:

            self.assertIsInstance(city.parcel_centroid, Point)

            self.assertAlmostEqual(city.parcel_centroid[0], 3.2128, 4)

            self.assertAlmostEqual(city.parcel_centroid[1], 1.5, 4)



    @skipUnlessDBFeature("supports_make_line_aggr")

    def test_make_line_filter(self):

        qs = City.objects.annotate(

            parcel_line=MakeLine(

                "parcel__center1",

                filter=~Q(parcel__name__icontains="ignore"),

            ),

            parcel_line_nonexistent=MakeLine(

                "parcel__center1",

                filter=Q(parcel__name__icontains="nonexistent"),

            ),

        )

        city = qs.get(name="Aurora")

        self.assertIn(

            city.parcel_line.wkt,

                                                           

            [

                "LINESTRING (1.7128 -2.006, 4.7128 5.006)",

                "LINESTRING (4.7128 5.006, 1.7128 -2.006)",

            ],

        )

        self.assertIsNone(city.parcel_line_nonexistent)



    @skipUnlessDBFeature("supports_extent_aggr")

    def test_extent_filter(self):

        qs = City.objects.annotate(

            parcel_border=Extent(

                "parcel__border1",

                filter=~Q(parcel__name__icontains="ignore"),

            ),

            parcel_border_nonexistent=Extent(

                "parcel__border1",

                filter=Q(parcel__name__icontains="nonexistent"),

            ),

            parcel_border_no_filter=Extent("parcel__border1"),

        )

        city = qs.get(name="Aurora")

        self.assertEqual(city.parcel_border, (0.0, 0.0, 22.0, 22.0))

        self.assertIsNone(city.parcel_border_nonexistent)

        self.assertEqual(city.parcel_border_no_filter, (0.0, 0.0, 32.0, 32.0))



    @skipUnlessDBFeature("supports_union_aggr")

    def test_union_filter(self):

        qs = City.objects.annotate(

            parcel_point_union=Union(

                "parcel__center2",

                filter=~Q(parcel__name__icontains="ignore"),

            ),

            parcel_point_nonexistent=Union(

                "parcel__center2",

                filter=Q(parcel__name__icontains="nonexistent"),

            ),

            parcel_point_union_single=Union(

                "parcel__center2",

                filter=Q(parcel__name__contains="Alpha"),

            ),

        )

        city = qs.get(name="Aurora")

        self.assertIn(

            city.parcel_point_union.wkt,

            [

                GEOSGeometry("MULTIPOINT (12.75 10.05, 3.7128 -5.006)"),

                GEOSGeometry("MULTIPOINT (3.7128 -5.006, 12.75 10.05)"),

            ],

        )

        self.assertIsNone(city.parcel_point_nonexistent)

        self.assertEqual(city.parcel_point_union_single.wkt, "POINT (3.7128 -5.006)")



    def test15_invalid_select_related(self):

        

        qs = Article.objects.select_related("author__article")

                                                                   

                                                                         

                                                                              

        str(qs.query)



    def test16_annotated_date_queryset(self):

        

        birth_years = [

            dt.year

            for dt in list(

                Author.objects.annotate(num_books=Count("books")).dates("dob", "year")

            )

        ]

        birth_years.sort()

        self.assertEqual([1950, 1974], birth_years)



                                                             

