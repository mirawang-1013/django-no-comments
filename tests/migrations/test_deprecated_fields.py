from django.core.management import call_command

from django.test import override_settings



from .test_base import MigrationTestBase





class Tests(MigrationTestBase):

    



    @override_settings(

        MIGRATION_MODULES={"migrations": "migrations.deprecated_field_migrations"}

    )

    def test_migrate(self):

                                         

        self.assertTableNotExists("migrations_ipaddressfield")

                       

        call_command("migrate", verbosity=0)

                                          

        self.assertTableExists("migrations_ipaddressfield")

                              

        call_command("migrate", "migrations", "zero", verbosity=0)

                                 

        self.assertTableNotExists("migrations_ipaddressfield")

