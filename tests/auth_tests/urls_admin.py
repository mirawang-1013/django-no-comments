



from django.contrib import admin

from django.contrib.auth.admin import GroupAdmin, UserAdmin

from django.contrib.auth.models import Group, User

from django.contrib.auth.urls import urlpatterns

from django.urls import path



                                                            

site = admin.AdminSite(name="auth_test_admin")

site.register(User, UserAdmin)

site.register(Group, GroupAdmin)



urlpatterns += [

    path("admin/", site.urls),

]

