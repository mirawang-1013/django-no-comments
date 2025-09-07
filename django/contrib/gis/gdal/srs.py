



from ctypes import byref, c_char_p, c_int

from enum import IntEnum

from types import NoneType



from django.contrib.gis.gdal.base import GDALBase

from django.contrib.gis.gdal.error import SRSException

from django.contrib.gis.gdal.prototypes import srs as capi

from django.utils.encoding import force_bytes, force_str





class AxisOrder(IntEnum):

    TRADITIONAL = 0

    AUTHORITY = 1





class SpatialReference(GDALBase):

    



    destructor = capi.release_srs



    def __init__(self, srs_input="", srs_type="user", axis_order=None):

        

        if not isinstance(axis_order, (NoneType, AxisOrder)):

            raise ValueError(

                "SpatialReference.axis_order must be an AxisOrder instance."

            )

        self.axis_order = axis_order or AxisOrder.TRADITIONAL

        if srs_type == "wkt":

            self.ptr = capi.new_srs(c_char_p(b""))

            self.import_wkt(srs_input)

            if self.axis_order == AxisOrder.TRADITIONAL:

                capi.set_axis_strategy(self.ptr, self.axis_order)

            return

        elif isinstance(srs_input, str):

            try:

                                                                         

                                

                srid = int(srs_input)

                srs_input = "EPSG:%d" % srid

            except ValueError:

                pass

        elif isinstance(srs_input, int):

                                          

            srs_type = "epsg"

        elif isinstance(srs_input, self.ptr_type):

            srs = srs_input

            srs_type = "ogr"

        else:

            raise TypeError('Invalid SRS type "%s"' % srs_type)



        if srs_type == "ogr":

                                              

            srs = srs_input

        else:

                                                                  

            buf = c_char_p(b"")

            srs = capi.new_srs(buf)



                                                     

        if not srs:

            raise SRSException(

                "Could not create spatial reference from: %s" % srs_input

            )

        else:

            self.ptr = srs



        if self.axis_order == AxisOrder.TRADITIONAL:

            capi.set_axis_strategy(self.ptr, self.axis_order)

                                                                         

        if srs_type == "user":

            self.import_user_input(srs_input)

        elif srs_type == "epsg":

            self.import_epsg(srs_input)



    def __getitem__(self, target):

        

        if isinstance(target, tuple):

            return self.attr_value(*target)

        else:

            return self.attr_value(target)



    def __str__(self):

        

        return self.pretty_wkt



                                        

    def attr_value(self, target, index=0):

        

        if not isinstance(target, str) or not isinstance(index, int):

            raise TypeError

        return capi.get_attr_value(self.ptr, force_bytes(target), index)



    def auth_name(self, target):

        

        return capi.get_auth_name(

            self.ptr, target if target is None else force_bytes(target)

        )



    def auth_code(self, target):

        

        return capi.get_auth_code(

            self.ptr, target if target is None else force_bytes(target)

        )



    def clone(self):

        

        return SpatialReference(capi.clone_srs(self.ptr), axis_order=self.axis_order)



    def from_esri(self):

        

        capi.morph_from_esri(self.ptr)



    def identify_epsg(self):

        

        capi.identify_epsg(self.ptr)



    def to_esri(self):

        

        capi.morph_to_esri(self.ptr)



    def validate(self):

        

        capi.srs_validate(self.ptr)



                                      

    @property

    def name(self):

        

        if self.projected:

            return self.attr_value("PROJCS")

        elif self.geographic:

            return self.attr_value("GEOGCS")

        elif self.local:

            return self.attr_value("LOCAL_CS")

        else:

            return None



    @property

    def srid(self):

        

        try:

            return int(self.auth_code(target=None))

        except (TypeError, ValueError):

            return None



                               

    @property

    def linear_name(self):

        

        units, name = capi.linear_units(self.ptr, byref(c_char_p()))

        return name



    @property

    def linear_units(self):

        

        units, name = capi.linear_units(self.ptr, byref(c_char_p()))

        return units



    @property

    def angular_name(self):

        

        units, name = capi.angular_units(self.ptr, byref(c_char_p()))

        return name



    @property

    def angular_units(self):

        

        units, name = capi.angular_units(self.ptr, byref(c_char_p()))

        return units



    @property

    def units(self):

        

        units, name = None, None

        if self.projected or self.local:

            units, name = capi.linear_units(self.ptr, byref(c_char_p()))

        elif self.geographic:

            units, name = capi.angular_units(self.ptr, byref(c_char_p()))

        if name is not None:

            name = force_str(name)

        return (units, name)



                                             

    @property

    def ellipsoid(self):

        

        return (self.semi_major, self.semi_minor, self.inverse_flattening)



    @property

    def semi_major(self):

        

        return capi.semi_major(self.ptr, byref(c_int()))



    @property

    def semi_minor(self):

        

        return capi.semi_minor(self.ptr, byref(c_int()))



    @property

    def inverse_flattening(self):

        

        return capi.invflattening(self.ptr, byref(c_int()))



                                  

    @property

    def geographic(self):

        

        return bool(capi.isgeographic(self.ptr))



    @property

    def local(self):

        

        return bool(capi.islocal(self.ptr))



    @property

    def projected(self):

        

        return bool(capi.isprojected(self.ptr))



                                

    def import_epsg(self, epsg):

        

        capi.from_epsg(self.ptr, epsg)



    def import_proj(self, proj):

        

        capi.from_proj(self.ptr, proj)



    def import_user_input(self, user_input):

        

        capi.from_user_input(self.ptr, force_bytes(user_input))



    def import_wkt(self, wkt):

        

        capi.from_wkt(self.ptr, byref(c_char_p(force_bytes(wkt))))



    def import_xml(self, xml):

        

        capi.from_xml(self.ptr, xml)



                                 

    @property

    def wkt(self):

        

        return capi.to_wkt(self.ptr, byref(c_char_p()))



    @property

    def pretty_wkt(self, simplify=0):

        

        return capi.to_pretty_wkt(self.ptr, byref(c_char_p()), simplify)



    @property

    def proj(self):

        

        return capi.to_proj(self.ptr, byref(c_char_p()))



    @property

    def proj4(self):

        

        return self.proj



    @property

    def xml(self, dialect=""):

        

        return capi.to_xml(self.ptr, byref(c_char_p()), force_bytes(dialect))





class CoordTransform(GDALBase):

    



    destructor = capi.destroy_ct



    def __init__(self, source, target):

        

        if not isinstance(source, SpatialReference) or not isinstance(

            target, SpatialReference

        ):

            raise TypeError("source and target must be of type SpatialReference")

        self.ptr = capi.new_ct(source._ptr, target._ptr)

        self._srs1_name = source.name

        self._srs2_name = target.name



    def __str__(self):

        return 'Transform from "%s" to "%s"' % (self._srs1_name, self._srs2_name)

