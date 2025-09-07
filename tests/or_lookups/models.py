



from django.db import models





class Article(models.Model):

    headline = models.CharField(max_length=50)

    pub_date = models.DateTimeField()



    class Meta:

        ordering = ("pub_date",)



    def __str__(self):

        return self.headline

