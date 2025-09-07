from asgiref.sync import sync_to_async



from django.contrib.auth import get_user_model

from django.contrib.auth.models import Permission

from django.db.models import Exists, OuterRef, Q



UserModel = get_user_model()





class BaseBackend:

    def authenticate(self, request, **kwargs):

        return None



    async def aauthenticate(self, request, **kwargs):

        return await sync_to_async(self.authenticate)(request, **kwargs)



    def get_user(self, user_id):

        return None



    async def aget_user(self, user_id):

        return await sync_to_async(self.get_user)(user_id)



    def get_user_permissions(self, user_obj, obj=None):

        return set()



    async def aget_user_permissions(self, user_obj, obj=None):

        return await sync_to_async(self.get_user_permissions)(user_obj, obj)



    def get_group_permissions(self, user_obj, obj=None):

        return set()



    async def aget_group_permissions(self, user_obj, obj=None):

        return await sync_to_async(self.get_group_permissions)(user_obj, obj)



    def get_all_permissions(self, user_obj, obj=None):

        return {

            *self.get_user_permissions(user_obj, obj=obj),

            *self.get_group_permissions(user_obj, obj=obj),

        }



    async def aget_all_permissions(self, user_obj, obj=None):

        return {

            *await self.aget_user_permissions(user_obj, obj=obj),

            *await self.aget_group_permissions(user_obj, obj=obj),

        }



    def has_perm(self, user_obj, perm, obj=None):

        return perm in self.get_all_permissions(user_obj, obj=obj)



    async def ahas_perm(self, user_obj, perm, obj=None):

        return perm in await self.aget_all_permissions(user_obj, obj)





class ModelBackend(BaseBackend):

    



    def authenticate(self, request, username=None, password=None, **kwargs):

        if username is None:

            username = kwargs.get(UserModel.USERNAME_FIELD)

        if username is None or password is None:

            return

        try:

            user = UserModel._default_manager.get_by_natural_key(username)

        except UserModel.DoesNotExist:

                                                                       

                                                                             

            UserModel().set_password(password)

        else:

            if user.check_password(password) and self.user_can_authenticate(user):

                return user



    async def aauthenticate(self, request, username=None, password=None, **kwargs):

        if username is None:

            username = kwargs.get(UserModel.USERNAME_FIELD)

        if username is None or password is None:

            return

        try:

            user = await UserModel._default_manager.aget_by_natural_key(username)

        except UserModel.DoesNotExist:

                                                                       

                                                                             

            UserModel().set_password(password)

        else:

            if await user.acheck_password(password) and self.user_can_authenticate(

                user

            ):

                return user



    def user_can_authenticate(self, user):

        

        return getattr(user, "is_active", True)



    def _get_user_permissions(self, user_obj):

        return user_obj.user_permissions.all()



    def _get_group_permissions(self, user_obj):

        return Permission.objects.filter(group__in=user_obj.groups.all())



    def _get_permissions(self, user_obj, obj, from_name):

        

        if not user_obj.is_active or user_obj.is_anonymous or obj is not None:

            return set()



        perm_cache_name = "_%s_perm_cache" % from_name

        if not hasattr(user_obj, perm_cache_name):

            if user_obj.is_superuser:

                perms = Permission.objects.all()

            else:

                perms = getattr(self, "_get_%s_permissions" % from_name)(user_obj)

            perms = perms.values_list("content_type__app_label", "codename").order_by()

            setattr(

                user_obj, perm_cache_name, {"%s.%s" % (ct, name) for ct, name in perms}

            )

        return getattr(user_obj, perm_cache_name)



    async def _aget_permissions(self, user_obj, obj, from_name):

        

        if not user_obj.is_active or user_obj.is_anonymous or obj is not None:

            return set()



        perm_cache_name = "_%s_perm_cache" % from_name

        if not hasattr(user_obj, perm_cache_name):

            if user_obj.is_superuser:

                perms = Permission.objects.all()

            else:

                perms = getattr(self, "_get_%s_permissions" % from_name)(user_obj)

            perms = perms.values_list("content_type__app_label", "codename").order_by()

            setattr(

                user_obj,

                perm_cache_name,

                {"%s.%s" % (ct, name) async for ct, name in perms},

            )

        return getattr(user_obj, perm_cache_name)



    def get_user_permissions(self, user_obj, obj=None):

        

        return self._get_permissions(user_obj, obj, "user")



    async def aget_user_permissions(self, user_obj, obj=None):

        

        return await self._aget_permissions(user_obj, obj, "user")



    def get_group_permissions(self, user_obj, obj=None):

        

        return self._get_permissions(user_obj, obj, "group")



    async def aget_group_permissions(self, user_obj, obj=None):

        

        return await self._aget_permissions(user_obj, obj, "group")



    def get_all_permissions(self, user_obj, obj=None):

        if not user_obj.is_active or user_obj.is_anonymous or obj is not None:

            return set()

        if not hasattr(user_obj, "_perm_cache"):

            user_obj._perm_cache = super().get_all_permissions(user_obj)

        return user_obj._perm_cache



    def has_perm(self, user_obj, perm, obj=None):

        return user_obj.is_active and super().has_perm(user_obj, perm, obj=obj)



    async def ahas_perm(self, user_obj, perm, obj=None):

        return user_obj.is_active and await super().ahas_perm(user_obj, perm, obj=obj)



    def has_module_perms(self, user_obj, app_label):

        

        return user_obj.is_active and any(

            perm[: perm.index(".")] == app_label

            for perm in self.get_all_permissions(user_obj)

        )



    async def ahas_module_perms(self, user_obj, app_label):

        

        return user_obj.is_active and any(

            perm[: perm.index(".")] == app_label

            for perm in await self.aget_all_permissions(user_obj)

        )



    def with_perm(self, perm, is_active=True, include_superusers=True, obj=None):

        

        if isinstance(perm, str):

            try:

                app_label, codename = perm.split(".")

            except ValueError:

                raise ValueError(

                    "Permission name should be in the form "

                    "app_label.permission_codename."

                )

        elif not isinstance(perm, Permission):

            raise TypeError(

                "The `perm` argument must be a string or a permission instance."

            )



        if obj is not None:

            return UserModel._default_manager.none()



        permission_q = Q(group__user=OuterRef("pk")) | Q(user=OuterRef("pk"))

        if isinstance(perm, Permission):

            permission_q &= Q(pk=perm.pk)

        else:

            permission_q &= Q(codename=codename, content_type__app_label=app_label)



        user_q = Exists(Permission.objects.filter(permission_q))

        if include_superusers:

            user_q |= Q(is_superuser=True)

        if is_active is not None:

            user_q &= Q(is_active=is_active)



        return UserModel._default_manager.filter(user_q)



    def get_user(self, user_id):

        try:

            user = UserModel._default_manager.get(pk=user_id)

        except UserModel.DoesNotExist:

            return None

        return user if self.user_can_authenticate(user) else None



    async def aget_user(self, user_id):

        try:

            user = await UserModel._default_manager.aget(pk=user_id)

        except UserModel.DoesNotExist:

            return None

        return user if self.user_can_authenticate(user) else None





class AllowAllUsersModelBackend(ModelBackend):

    def user_can_authenticate(self, user):

        return True





class RemoteUserBackend(ModelBackend):

    



                                                          

    create_unknown_user = True



    def authenticate(self, request, remote_user):

        

        if not remote_user:

            return

        created = False

        user = None

        username = self.clean_username(remote_user)



                                                                            

                                                                               

                                                   

        if self.create_unknown_user:

            user, created = UserModel._default_manager.get_or_create(

                **{UserModel.USERNAME_FIELD: username}

            )

        else:

            try:

                user = UserModel._default_manager.get_by_natural_key(username)

            except UserModel.DoesNotExist:

                pass

        user = self.configure_user(request, user, created=created)

        return user if self.user_can_authenticate(user) else None



    async def aauthenticate(self, request, remote_user):

        

        if not remote_user:

            return

        created = False

        user = None

        username = self.clean_username(remote_user)



                                                                            

                                                                               

                                                   

        if self.create_unknown_user:

            user, created = await UserModel._default_manager.aget_or_create(

                **{UserModel.USERNAME_FIELD: username}

            )

        else:

            try:

                user = await UserModel._default_manager.aget_by_natural_key(username)

            except UserModel.DoesNotExist:

                pass

        user = await self.aconfigure_user(request, user, created=created)

        return user if self.user_can_authenticate(user) else None



    def clean_username(self, username):

        

        return username



    def configure_user(self, request, user, created=True):

        

        return user



    async def aconfigure_user(self, request, user, created=True):

        

        return await sync_to_async(self.configure_user)(request, user, created)





class AllowAllUsersRemoteUserBackend(RemoteUserBackend):

    def user_can_authenticate(self, user):

        return True

