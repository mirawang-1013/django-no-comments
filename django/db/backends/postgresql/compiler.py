from django.db.models.sql.compiler import (

    SQLAggregateCompiler,

    SQLCompiler,

    SQLDeleteCompiler,

)

from django.db.models.sql.compiler import SQLInsertCompiler as BaseSQLInsertCompiler

from django.db.models.sql.compiler import SQLUpdateCompiler



__all__ = [

    "SQLAggregateCompiler",

    "SQLCompiler",

    "SQLDeleteCompiler",

    "SQLInsertCompiler",

    "SQLUpdateCompiler",

]





class InsertUnnest(list):

    



    def __str__(self):

        return "UNNEST(%s)" % ", ".join(self)





class SQLInsertCompiler(BaseSQLInsertCompiler):

    def assemble_as_sql(self, fields, value_rows):

                                                                       

                                                   

        if (

                                                                      

                                                                       

            len(value_rows) <= 1

                                                                    

                                              

            or any(field is None for field in fields)

                                                                        

                                                                        

                           

            or any(

                (field.target_field if field.is_relation else field).get_internal_type()

                not in self.connection.data_types

                for field in fields

            )

                                                                          

            or any(any(hasattr(value, "as_sql") for value in row) for row in value_rows)

        ):

            return super().assemble_as_sql(fields, value_rows)

        db_types = [field.db_type(self.connection) for field in fields]

        return InsertUnnest(["(%%s)::%s[]" % db_type for db_type in db_types]), [

            list(map(list, zip(*value_rows)))

        ]

