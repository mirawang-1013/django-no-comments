import os

import pathlib



from django.core.exceptions import SuspiciousFileOperation

from django.core.files import File

from django.core.files.utils import validate_file_name

from django.utils.crypto import get_random_string

from django.utils.text import get_valid_filename





class Storage:

    



                                                                            

                                                                              



    def open(self, name, mode="rb"):

        

        return self._open(name, mode)



    def save(self, name, content, max_length=None):

        

                                                                         

        if name is None:

            name = content.name



        if not hasattr(content, "chunks"):

            content = File(content, name)



                                                                            

                                                                               

                                                                              

                                                                   

        validate_file_name(name, allow_relative_path=True)



                                                                             

        name = self.get_available_name(name, max_length=max_length)

                                              

        validate_file_name(name, allow_relative_path=True)



                                                                             

        name = self._save(name, content)

                                                                               

        validate_file_name(name, allow_relative_path=True)

        return name



    def is_name_available(self, name, max_length=None):

        exceeds_max_length = max_length and len(name) > max_length

        return not self.exists(name) and not exceeds_max_length



                                                                             



    def get_valid_name(self, name):

        

        return get_valid_filename(name)



    def get_alternative_name(self, file_root, file_ext):

        

        return "%s_%s%s" % (file_root, get_random_string(7), file_ext)



    def get_available_name(self, name, max_length=None):

        

        name = str(name).replace("\\", "/")

        dir_name, file_name = os.path.split(name)

        if ".." in pathlib.PurePath(dir_name).parts:

            raise SuspiciousFileOperation(

                "Detected path traversal attempt in '%s'" % dir_name

            )

        validate_file_name(file_name)

        file_ext = "".join(pathlib.PurePath(file_name).suffixes)

        file_root = file_name.removesuffix(file_ext)

                                                                   

                                          

                                                                          

                                

        while not self.is_name_available(name, max_length=max_length):

                                        

            name = os.path.join(

                dir_name, self.get_alternative_name(file_root, file_ext)

            )

            if max_length is None:

                continue

                                                        

            truncation = len(name) - max_length

            if truncation > 0:

                file_root = file_root[:-truncation]

                                                                      

                                     

                if not file_root:

                    raise SuspiciousFileOperation(

                        'Storage can not find an available filename for "%s". '

                        "Please make sure that the corresponding file field "

                        'allows sufficient "max_length".' % name

                    )

                name = os.path.join(

                    dir_name, self.get_alternative_name(file_root, file_ext)

                )

        return name



    def generate_filename(self, filename):

        

        filename = str(filename).replace("\\", "/")

                                                                           

        dirname, filename = os.path.split(filename)

        if ".." in pathlib.PurePath(dirname).parts:

            raise SuspiciousFileOperation(

                "Detected path traversal attempt in '%s'" % dirname

            )

        return os.path.normpath(os.path.join(dirname, self.get_valid_name(filename)))



    def path(self, name):

        

        raise NotImplementedError("This backend doesn't support absolute paths.")



                                                                             

                                                                           



    def delete(self, name):

        

        raise NotImplementedError(

            "subclasses of Storage must provide a delete() method"

        )



    def exists(self, name):

        

        raise NotImplementedError(

            "subclasses of Storage must provide an exists() method"

        )



    def listdir(self, path):

        

        raise NotImplementedError(

            "subclasses of Storage must provide a listdir() method"

        )



    def size(self, name):

        

        raise NotImplementedError("subclasses of Storage must provide a size() method")



    def url(self, name):

        

        raise NotImplementedError("subclasses of Storage must provide a url() method")



    def get_accessed_time(self, name):

        

        raise NotImplementedError(

            "subclasses of Storage must provide a get_accessed_time() method"

        )



    def get_created_time(self, name):

        

        raise NotImplementedError(

            "subclasses of Storage must provide a get_created_time() method"

        )



    def get_modified_time(self, name):

        

        raise NotImplementedError(

            "subclasses of Storage must provide a get_modified_time() method"

        )

