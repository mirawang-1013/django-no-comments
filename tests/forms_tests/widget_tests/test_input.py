from django.forms.widgets import Input



from .base import WidgetTest





class InputTests(WidgetTest):

    def test_attrs_with_type(self):

        attrs = {"type": "date"}

        widget = Input(attrs)

        self.check_html(

            widget, "name", "value", '<input type="date" name="name" value="value">'

        )

                                                 

        self.check_html(

            Input(attrs),

            "name",

            "value",

            '<input type="date" name="name" value="value">',

        )

        attrs["type"] = "number"                                    

        self.check_html(

            widget, "name", "value", '<input type="date" name="name" value="value">'

        )

