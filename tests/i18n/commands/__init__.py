from django.utils.translation import gettext as _

from django.utils.translation import ngettext



                                               

dummy1 = _("This is a translatable string.")



                                      

dummy2 = _("This is another translatable string.")



                                                                               

                                                                   

number = 3

dummy3 = ngettext("%(number)s Foo", "%(number)s Foos", number) % {"number": number}



dummy4 = _("Size")



                                                      

dummy5 = _("This literal should be included.")

