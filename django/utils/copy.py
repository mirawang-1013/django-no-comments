from django.utils.version import PY313



if PY313:

    from copy import replace

else:

                                                  

    def replace(obj, /, **changes):

        

        cls = obj.__class__

        func = getattr(cls, "__replace__", None)

        if func is None:

            raise TypeError(f"replace() does not support {cls.__name__} objects")

        return func(obj, **changes)

