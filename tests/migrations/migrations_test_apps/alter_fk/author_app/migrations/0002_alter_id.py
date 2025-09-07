from django.db import migrations, models





class Migration(migrations.Migration):

    dependencies = [

        ("author_app", "0001_initial"),

        ("book_app", "0001_initial"),                                         

    ]



    operations = [

        migrations.AlterField(

            model_name="author",

            name="id",

            field=models.CharField(max_length=10, primary_key=True),

        ),

    ]

