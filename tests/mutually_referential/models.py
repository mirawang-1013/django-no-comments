



from django.db import models





class Parent(models.Model):

    name = models.CharField(max_length=100)



                                                   

    bestchild = models.ForeignKey(

        "Child", models.SET_NULL, null=True, related_name="favored_by"

    )





class Child(models.Model):

    name = models.CharField(max_length=100)



                                                      

    parent = models.ForeignKey("mutually_referential.Parent", models.CASCADE)

