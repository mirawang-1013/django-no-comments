



from django.db import models





class Person(models.Model):

    name = models.CharField(max_length=20)

    friends = models.ManyToManyField("self")

    colleagues = models.ManyToManyField("self", symmetrical=True, through="Colleague")

    idols = models.ManyToManyField("self", symmetrical=False, related_name="stalkers")



    def __str__(self):

        return self.name





class Colleague(models.Model):

    first = models.ForeignKey(Person, models.CASCADE)

    second = models.ForeignKey(Person, models.CASCADE, related_name="+")

    first_meet = models.DateField()

