



from django.db import models





class Category(models.Model):

    name = models.CharField(max_length=20)

    parent = models.ForeignKey(

        "self", models.SET_NULL, blank=True, null=True, related_name="child_set"

    )



    def __str__(self):

        return self.name





class Person(models.Model):

    full_name = models.CharField(max_length=20)

    mother = models.ForeignKey(

        "self", models.SET_NULL, null=True, related_name="mothers_child_set"

    )

    father = models.ForeignKey(

        "self", models.SET_NULL, null=True, related_name="fathers_child_set"

    )



    def __str__(self):

        return self.full_name

