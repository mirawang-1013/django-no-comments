



import copy

import datetime



from django.core.exceptions import NON_FIELD_ERRORS, ValidationError

from django.forms.fields import Field

from django.forms.utils import ErrorDict, ErrorList, RenderableFormMixin

from django.forms.widgets import Media, MediaDefiningClass

from django.utils.datastructures import MultiValueDict

from django.utils.functional import cached_property

from django.utils.translation import gettext as _



from .renderers import get_default_renderer



__all__ = ("BaseForm", "Form")





class DeclarativeFieldsMetaclass(MediaDefiningClass):

    



    def __new__(mcs, name, bases, attrs):

                                                                       

        attrs["declared_fields"] = {

            key: attrs.pop(key)

            for key, value in list(attrs.items())

            if isinstance(value, Field)

        }



        new_class = super().__new__(mcs, name, bases, attrs)



                               

        declared_fields = {}

        for base in reversed(new_class.__mro__):

                                             

            if hasattr(base, "declared_fields"):

                declared_fields.update(base.declared_fields)



                              

            for attr, value in base.__dict__.items():

                if value is None and attr in declared_fields:

                    declared_fields.pop(attr)



        new_class.base_fields = declared_fields

        new_class.declared_fields = declared_fields



        return new_class





class BaseForm(RenderableFormMixin):

    



    default_renderer = None

    field_order = None

    prefix = None

    use_required_attribute = True



    template_name_div = "django/forms/div.html"

    template_name_p = "django/forms/p.html"

    template_name_table = "django/forms/table.html"

    template_name_ul = "django/forms/ul.html"

    template_name_label = "django/forms/label.html"



    bound_field_class = None



    def __init__(

        self,

        data=None,

        files=None,

        auto_id="id_%s",

        prefix=None,

        initial=None,

        error_class=ErrorList,

        label_suffix=None,

        empty_permitted=False,

        field_order=None,

        use_required_attribute=None,

        renderer=None,

        bound_field_class=None,

    ):

        self.is_bound = data is not None or files is not None

        self.data = MultiValueDict() if data is None else data

        self.files = MultiValueDict() if files is None else files

        self.auto_id = auto_id

        if prefix is not None:

            self.prefix = prefix

        self.initial = initial or {}

        self.error_class = error_class

                                                                            

        self.label_suffix = label_suffix if label_suffix is not None else _(":")

        self.empty_permitted = empty_permitted

        self._errors = None                                                    



                                                                           

                                                                            

                                                                               

                                                                            

                           

        self.fields = copy.deepcopy(self.base_fields)

        self._bound_fields_cache = {}

        self.order_fields(self.field_order if field_order is None else field_order)



        if use_required_attribute is not None:

            self.use_required_attribute = use_required_attribute



        if self.empty_permitted and self.use_required_attribute:

            raise ValueError(

                "The empty_permitted and use_required_attribute arguments may "

                "not both be True."

            )



                                                                         

                                                            

        if renderer is None:

            if self.default_renderer is None:

                renderer = get_default_renderer()

            else:

                renderer = self.default_renderer

                if isinstance(self.default_renderer, type):

                    renderer = renderer()

        self.renderer = renderer



        self.bound_field_class = (

            bound_field_class

            or self.bound_field_class

            or getattr(self.renderer, "bound_field_class", None)

        )



    def order_fields(self, field_order):

        

        if field_order is None:

            return

        fields = {}

        for key in field_order:

            try:

                fields[key] = self.fields.pop(key)

            except KeyError:                         

                pass

        fields.update(self.fields)                                          

        self.fields = fields



    def __repr__(self):

        if self._errors is None:

            is_valid = "Unknown"

        else:

            is_valid = self.is_bound and not self._errors

        return "<%(cls)s bound=%(bound)s, valid=%(valid)s, fields=(%(fields)s)>" % {

            "cls": self.__class__.__name__,

            "bound": self.is_bound,

            "valid": is_valid,

            "fields": ";".join(self.fields),

        }



    def _bound_items(self):

        

        for name in self.fields:

            yield name, self[name]



    def __iter__(self):

        

        for name in self.fields:

            yield self[name]



    def __getitem__(self, name):

        

        try:

            field = self.fields[name]

        except KeyError:

            raise KeyError(

                "Key '%s' not found in '%s'. Choices are: %s."

                % (

                    name,

                    self.__class__.__name__,

                    ", ".join(sorted(self.fields)),

                )

            )

        if name not in self._bound_fields_cache:

            self._bound_fields_cache[name] = field.get_bound_field(self, name)

        return self._bound_fields_cache[name]



    @property

    def errors(self):

        

        if self._errors is None:

            self.full_clean()

        return self._errors



    def is_valid(self):

        

        return self.is_bound and not self.errors



    def add_prefix(self, field_name):

        

        return "%s-%s" % (self.prefix, field_name) if self.prefix else field_name



    def add_initial_prefix(self, field_name):

        

        return "initial-%s" % self.add_prefix(field_name)



    def _widget_data_value(self, widget, html_name):

                                                                         

                                                                           

                                                      

        return widget.value_from_datadict(self.data, self.files, html_name)



    @property

    def template_name(self):

        return self.renderer.form_template_name



    def get_context(self):

        fields = []

        hidden_fields = []

        top_errors = self.non_field_errors().copy()

        for name, bf in self._bound_items():

            if bf.is_hidden:

                if bf.errors:

                    top_errors += [

                        _("(Hidden field %(name)s) %(error)s")

                        % {"name": name, "error": str(e)}

                        for e in bf.errors

                    ]

                hidden_fields.append(bf)

            else:

                fields.append((bf, bf.errors))

        return {

            "form": self,

            "fields": fields,

            "hidden_fields": hidden_fields,

            "errors": top_errors,

        }



    def non_field_errors(self):

        

        return self.errors.get(

            NON_FIELD_ERRORS,

            self.error_class(error_class="nonfield", renderer=self.renderer),

        )



    def add_error(self, field, error):

        

        if not isinstance(error, ValidationError):

                                                                  

                                                            

            error = ValidationError(error)



        if hasattr(error, "error_dict"):

            if field is not None:

                raise TypeError(

                    "The argument `field` must be `None` when the `error` "

                    "argument contains errors for multiple fields."

                )

            else:

                error = error.error_dict

        else:

            error = {field or NON_FIELD_ERRORS: error.error_list}



        for field, error_list in error.items():

            if field not in self.errors:

                if field != NON_FIELD_ERRORS and field not in self.fields:

                    raise ValueError(

                        "'%s' has no field named '%s'."

                        % (self.__class__.__name__, field)

                    )

                if field == NON_FIELD_ERRORS:

                    self._errors[field] = self.error_class(

                        error_class="nonfield", renderer=self.renderer

                    )

                else:

                    self._errors[field] = self.error_class(

                        renderer=self.renderer,

                        field_id=self[field].auto_id,

                    )

            self._errors[field].extend(error_list)

            if field in self.cleaned_data:

                del self.cleaned_data[field]



    def has_error(self, field, code=None):

        return field in self.errors and (

            code is None

            or any(error.code == code for error in self.errors.as_data()[field])

        )



    def full_clean(self):

        

        self._errors = ErrorDict(renderer=self.renderer)

        if not self.is_bound:                            

            return

        self.cleaned_data = {}

                                                                             

                                                                      

        if self.empty_permitted and not self.has_changed():

            return



        self._clean_fields()

        self._clean_form()

        self._post_clean()



    def _clean_fields(self):

        for name, bf in self._bound_items():

            field = bf.field

            try:

                self.cleaned_data[name] = field._clean_bound_field(bf)

                if hasattr(self, "clean_%s" % name):

                    value = getattr(self, "clean_%s" % name)()

                    self.cleaned_data[name] = value

            except ValidationError as e:

                self.add_error(name, e)



    def _clean_form(self):

        try:

            cleaned_data = self.clean()

        except ValidationError as e:

            self.add_error(None, e)

        else:

            if cleaned_data is not None:

                self.cleaned_data = cleaned_data



    def _post_clean(self):

        

        pass



    def clean(self):

        

        return self.cleaned_data



    def has_changed(self):

        

        return bool(self.changed_data)



    @cached_property

    def changed_data(self):

        return [name for name, bf in self._bound_items() if bf._has_changed()]



    @property

    def media(self):

        

        media = Media()

        for field in self.fields.values():

            media += field.widget.media

        return media



    def is_multipart(self):

        

        return any(field.widget.needs_multipart_form for field in self.fields.values())



    def hidden_fields(self):

        

        return [field for field in self if field.is_hidden]



    def visible_fields(self):

        

        return [field for field in self if not field.is_hidden]



    def get_initial_for_field(self, field, field_name):

        

        value = self.initial.get(field_name, field.initial)

        if callable(value):

            value = value()

                                                                         

                                                

        if (

            isinstance(value, (datetime.datetime, datetime.time))

            and not field.widget.supports_microseconds

        ):

            value = value.replace(microsecond=0)

        return value





class Form(BaseForm, metaclass=DeclarativeFieldsMetaclass):

    



                                                                         

                                                                          

                                                                          

                                                

                                                            

