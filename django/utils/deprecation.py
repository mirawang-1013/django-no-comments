import functools

import inspect

import os

import warnings

from collections import Counter



from asgiref.sync import iscoroutinefunction, markcoroutinefunction, sync_to_async



import django





class RemovedInDjango61Warning(DeprecationWarning):

    pass





class RemovedInDjango70Warning(PendingDeprecationWarning):

    pass





RemovedInNextVersionWarning = RemovedInDjango61Warning

RemovedAfterNextVersionWarning = RemovedInDjango70Warning





class warn_about_renamed_method:

    def __init__(

        self, class_name, old_method_name, new_method_name, deprecation_warning

    ):

        self.class_name = class_name

        self.old_method_name = old_method_name

        self.new_method_name = new_method_name

        self.deprecation_warning = deprecation_warning



    def __call__(self, f):

        def wrapper(*args, **kwargs):

            warnings.warn(

                "`%s.%s` is deprecated, use `%s` instead."

                % (self.class_name, self.old_method_name, self.new_method_name),

                self.deprecation_warning,

                2,

            )

            return f(*args, **kwargs)



        return wrapper





class RenameMethodsBase(type):

    



    renamed_methods = ()



    def __new__(cls, name, bases, attrs):

        new_class = super().__new__(cls, name, bases, attrs)



        for base in inspect.getmro(new_class):

            class_name = base.__name__

            for renamed_method in cls.renamed_methods:

                old_method_name = renamed_method[0]

                old_method = base.__dict__.get(old_method_name)

                new_method_name = renamed_method[1]

                new_method = base.__dict__.get(new_method_name)

                deprecation_warning = renamed_method[2]

                wrapper = warn_about_renamed_method(class_name, *renamed_method)



                                                                        

                if not new_method and old_method:

                    warnings.warn(

                        "`%s.%s` method should be renamed `%s`."

                        % (class_name, old_method_name, new_method_name),

                        deprecation_warning,

                        2,

                    )

                    setattr(base, new_method_name, old_method)

                    setattr(base, old_method_name, wrapper(old_method))



                                                                            

                if not old_method and new_method:

                    setattr(base, old_method_name, wrapper(new_method))



        return new_class





def deprecate_posargs(deprecation_warning, remappable_names, /):

    



    def decorator(func):

        if isinstance(func, type):

            raise TypeError(

                "@deprecate_posargs cannot be applied to a class. (Apply it "

                "to the __init__ method.)"

            )

        if isinstance(func, classmethod):

            raise TypeError("Apply @classmethod before @deprecate_posargs.")

        if isinstance(func, staticmethod):

            raise TypeError("Apply @staticmethod before @deprecate_posargs.")



        params = inspect.signature(func).parameters

        num_by_kind = Counter(param.kind for param in params.values())



        if num_by_kind[inspect.Parameter.VAR_POSITIONAL] > 0:

            raise TypeError(

                "@deprecate_posargs() cannot be used with variable positional `*args`."

            )



        num_positional_params = (

            num_by_kind[inspect.Parameter.POSITIONAL_ONLY]

            + num_by_kind[inspect.Parameter.POSITIONAL_OR_KEYWORD]

        )

        num_keyword_only_params = num_by_kind[inspect.Parameter.KEYWORD_ONLY]

        if num_keyword_only_params < 1:

            raise TypeError(

                "@deprecate_posargs() requires at least one keyword-only parameter "

                "(after a `*` entry in the parameters list)."

            )

        if any(

            name not in params or params[name].kind != inspect.Parameter.KEYWORD_ONLY

            for name in remappable_names

        ):

            raise TypeError(

                "@deprecate_posargs() requires all remappable_names to be "

                "keyword-only parameters."

            )



        num_remappable_args = len(remappable_names)

        max_positional_args = num_positional_params + num_remappable_args



        func_name = func.__name__

        if func_name == "__init__":

                                                                         

                                                                           

                                            

                                  

                                         

                                                             

            local_name = func.__qualname__.rsplit("<locals>.", 1)[-1]

            class_name = local_name.replace(".__init__", "")

            func_name = class_name



        def remap_deprecated_args(args, kwargs):

            

            if (num_positional_args := len(args)) > max_positional_args:

                raise TypeError(

                    f"{func_name}() takes at most {max_positional_args} positional "

                    f"argument(s) (including {num_remappable_args} deprecated) but "

                    f"{num_positional_args} were given."

                )



                                                                       

                                                                

            remapped_names = remappable_names[

                : num_positional_args - num_positional_params

            ]

            conflicts = set(remapped_names) & set(kwargs)

            if conflicts:

                                                                         

                conflicts_str = ", ".join(

                    f"'{name}'" for name in remapped_names if name in conflicts

                )

                raise TypeError(

                    f"{func_name}() got both deprecated positional and keyword "

                    f"argument values for {conflicts_str}."

                )



                               

            remapped_kwargs = dict(

                zip(remapped_names, args[num_positional_params:], strict=True)

            )

            remaining_args = args[:num_positional_params]

            updated_kwargs = kwargs | remapped_kwargs



                                            

            remapped_names_str = ", ".join(f"'{name}'" for name in remapped_names)

            warnings.warn(

                f"Passing positional argument(s) {remapped_names_str} to {func_name}() "

                "is deprecated. Use keyword arguments instead.",

                deprecation_warning,

                skip_file_prefixes=(os.path.dirname(django.__file__),),

            )



            return remaining_args, updated_kwargs



        if iscoroutinefunction(func):



            @functools.wraps(func)

            async def wrapper(*args, **kwargs):

                if len(args) > num_positional_params:

                    args, kwargs = remap_deprecated_args(args, kwargs)

                return await func(*args, **kwargs)



        else:



            @functools.wraps(func)

            def wrapper(*args, **kwargs):

                if len(args) > num_positional_params:

                    args, kwargs = remap_deprecated_args(args, kwargs)

                return func(*args, **kwargs)



        return wrapper



    return decorator





class MiddlewareMixin:

    sync_capable = True

    async_capable = True



    def __init__(self, get_response):

        if get_response is None:

            raise ValueError("get_response must be provided.")

        self.get_response = get_response

                                                                              

                                                          

        self.async_mode = iscoroutinefunction(self.get_response)

        if self.async_mode:

                                                                              

                                                            

            markcoroutinefunction(self)

        super().__init__()



    def __repr__(self):

        return "<%s get_response=%s>" % (

            self.__class__.__qualname__,

            getattr(

                self.get_response,

                "__qualname__",

                self.get_response.__class__.__name__,

            ),

        )



    def __call__(self, request):

                                           

        if self.async_mode:

            return self.__acall__(request)

        response = None

        if hasattr(self, "process_request"):

            response = self.process_request(request)

        response = response or self.get_response(request)

        if hasattr(self, "process_response"):

            response = self.process_response(request, response)

        return response



    async def __acall__(self, request):

        

        response = None

        if hasattr(self, "process_request"):

            response = await sync_to_async(

                self.process_request,

                thread_sensitive=True,

            )(request)

        response = response or await self.get_response(request)

        if hasattr(self, "process_response"):

            response = await sync_to_async(

                self.process_response,

                thread_sensitive=True,

            )(request, response)

        return response

