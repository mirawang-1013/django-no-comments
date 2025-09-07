from ctypes import c_void_p



from django.contrib.gis.gdal.base import GDALBase

from django.contrib.gis.gdal.error import GDALException

from django.contrib.gis.gdal.libgdal import GDAL_VERSION

from django.contrib.gis.gdal.prototypes import ds as capi

from django.utils.encoding import force_bytes, force_str





class Driver(GDALBase):

    



                                                         

                                                      

                                      

                                      

    _alias = {

                

        "esri": "ESRI Shapefile",

        "shp": "ESRI Shapefile",

        "shape": "ESRI Shapefile",

                

        "tiff": "GTiff",

        "tif": "GTiff",

        "jpeg": "JPEG",

        "jpg": "JPEG",

    }



    if GDAL_VERSION[:2] <= (3, 10):

        _alias.update(

            {

                "tiger": "TIGER",

                "tiger/line": "TIGER",

            }

        )



    def __init__(self, dr_input):

        

        if isinstance(dr_input, str):

                                                          

            self.ensure_registered()



                                                                           

                                                

            if dr_input.lower() in self._alias:

                name = self._alias[dr_input.lower()]

            else:

                name = dr_input



                                                                       

            driver = c_void_p(capi.get_driver_by_name(force_bytes(name)))

        elif isinstance(dr_input, int):

            self.ensure_registered()

            driver = capi.get_driver(dr_input)

        elif isinstance(dr_input, c_void_p):

            driver = dr_input

        else:

            raise GDALException(

                "Unrecognized input type for GDAL/OGR Driver: %s" % type(dr_input)

            )



                                                              

        if not driver:

            raise GDALException(

                "Could not initialize GDAL/OGR Driver on input: %s" % dr_input

            )

        self.ptr = driver



    def __str__(self):

        return self.name



    @classmethod

    def ensure_registered(cls):

        

                                                                              

                                             

        if not capi.get_driver_count():

            capi.register_all()



    @classmethod

    def driver_count(cls):

        

        return capi.get_driver_count()



    @property

    def name(self):

        

        return force_str(capi.get_driver_description(self.ptr))

