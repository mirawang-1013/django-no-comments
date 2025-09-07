from django.contrib.auth.models import AbstractBaseUser, BaseUserManager

from django.db import models





class IsActiveTestUser1(AbstractBaseUser):

    



    username = models.CharField(max_length=30, unique=True)



    custom_objects = BaseUserManager()



    USERNAME_FIELD = "username"



                                                        

