import typing



from django.db import models



T = typing.TypeVar("T")





class GenericModel(typing.Generic[T], models.Model):

    





class GenericModelPEP695[T](models.Model):

    





                           

                                                                                                

T1 = typing.TypeVar("T1")

T2 = typing.TypeVar("T2")

T3 = typing.TypeVar("T3")





class Parent1(typing.Generic[T1, T2]):

    pass





class Parent2(typing.Generic[T1, T2]):

    pass





class Child(Parent1[T1, T3], Parent2[T2, T3]):

    pass





class CustomGenericModel(Child[T1, T3, T2], models.Model):

    

