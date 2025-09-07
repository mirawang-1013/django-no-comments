from django.contrib.gis.db import models



from ..utils import gisfield_may_be_null





class NamedModel(models.Model):

    name = models.CharField(max_length=30)



    class Meta:

        abstract = True



    def __str__(self):

        return self.name





class SouthTexasCity(NamedModel):

    



    point = models.PointField(srid=32140)

    radius = models.IntegerField(default=10000)





class SouthTexasCityFt(NamedModel):

    



    point = models.PointField(srid=2278)





class AustraliaCity(NamedModel):

    



    point = models.PointField()

    radius = models.IntegerField(default=10000)

    allowed_distance = models.FloatField(default=0.5)

    ref_point = models.PointField(null=True)





class CensusZipcode(NamedModel):

    



    poly = models.PolygonField(srid=4269)





class SouthTexasZipcode(NamedModel):

    



    poly = models.PolygonField(srid=32140, null=gisfield_may_be_null)





class Interstate(NamedModel):

    



    path = models.LineStringField()





class SouthTexasInterstate(NamedModel):

    



    path = models.LineStringField(srid=32140)

