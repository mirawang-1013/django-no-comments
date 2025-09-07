from collections.abc import Iterable





def make_hashable(value):

    

    if isinstance(value, dict):

        return tuple(

            [

                (key, make_hashable(nested_value))

                for key, nested_value in sorted(value.items())

            ]

        )

                                                                               

                 

    try:

        hash(value)

    except TypeError:

        if isinstance(value, Iterable):

            return tuple(map(make_hashable, value))

                                     

        raise

    return value

