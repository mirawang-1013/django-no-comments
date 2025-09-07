from django.urls import path



from . import views



urlpatterns = [

                                        

    path("template_response_view/", views.template_response_view),

                                        

    path("snark/", views.snark, name="snark"),

]

