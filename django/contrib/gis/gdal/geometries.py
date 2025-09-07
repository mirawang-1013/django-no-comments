



import sys

from binascii import b2a_hex

from ctypes import byref, c_char_p, c_double, c_ubyte, c_void_p, string_at



from django.contrib.gis.gdal.base import GDALBase

from django.contrib.gis.gdal.envelope import Envelope, OGREnvelope

from django.contrib.gis.gdal.error import GDALException, SRSException

from django.contrib.gis.gdal.geomtype import OGRGeomType

from django.contrib.gis.gdal.prototypes import geom as capi

from django.contrib.gis.gdal.prototypes import srs as srs_api

from django.contrib.gis.gdal.srs import CoordTransform, SpatialReference

from django.contrib.gis.geometry import hex_regex, json_regex, wkt_regex

from django.utils.encoding import force_bytes





                                                      

                                         

 

                                         

class OGRGeometry(GDALBase):

    



    destructor = capi.destroy_geom

    geos_support = True



    def __init__(self, geom_input, srs=None):

        

        str_instance = isinstance(geom_input, str)



                                                  

        if str_instance and hex_regex.match(geom_input):

            geom_input = memoryview(bytes.fromhex(geom_input))

            str_instance = False



                                    

        if str_instance:

            wkt_m = wkt_regex.match(geom_input)

            json_m = json_regex.match(geom_input)

            if wkt_m:

                if wkt_m["srid"]:

                                                                       

                    srs = int(wkt_m["srid"])

                if wkt_m["type"].upper() == "LINEARRING":

                                                                           

                                                                   

                    g = capi.create_geom(OGRGeomType(wkt_m["type"]).num)

                    capi.import_wkt(g, byref(c_char_p(wkt_m["wkt"].encode())))

                else:

                    g = capi.from_wkt(

                        byref(c_char_p(wkt_m["wkt"].encode())), None, byref(c_void_p())

                    )

            elif json_m:

                g = self._from_json(geom_input.encode())

            else:

                                                                  

                                             

                OGRGeomType(geom_input)

                g = capi.create_geom(OGRGeomType(geom_input).num)

        elif isinstance(geom_input, memoryview):

                               

            g = self._from_wkb(geom_input)

        elif isinstance(geom_input, OGRGeomType):

                                                                           

            g = capi.create_geom(geom_input.num)

        elif isinstance(geom_input, self.ptr_type):

                                                   

            g = geom_input

        else:

            raise GDALException(

                "Invalid input type for OGR Geometry construction: %s"

                % type(geom_input)

            )



                                                                           

                                                

        if not g:

            raise GDALException(

                "Cannot create OGR Geometry from input: %s" % geom_input

            )

        self.ptr = g



                                                                          

        if srs:

            self.srs = srs



                                                                

        if (geo_class := GEO_CLASSES.get(self.geom_type.num)) is None:

            raise TypeError(f"Unsupported geometry type: {self.geom_type}")

        self.__class__ = geo_class



                     

    def __getstate__(self):

        srs = self.srs

        if srs:

            srs = srs.wkt

        else:

            srs = None

        return bytes(self.wkb), srs



    def __setstate__(self, state):

        wkb, srs = state

        ptr = capi.from_wkb(wkb, None, byref(c_void_p()), len(wkb))

        if not ptr:

            raise GDALException("Invalid OGRGeometry loaded from pickled state.")

        self.ptr = ptr

        self.srs = srs



    @classmethod

    def _from_wkb(cls, geom_input):

        return capi.from_wkb(

            bytes(geom_input), None, byref(c_void_p()), len(geom_input)

        )



    @staticmethod

    def _from_json(geom_input):

        return capi.from_json(geom_input)



    @classmethod

    def from_bbox(cls, bbox):

        

        x0, y0, x1, y1 = bbox

        return OGRGeometry(

            "POLYGON((%s %s, %s %s, %s %s, %s %s, %s %s))"

            % (x0, y0, x0, y1, x1, y1, x1, y0, x0, y0)

        )



    @staticmethod

    def from_json(geom_input):

        return OGRGeometry(OGRGeometry._from_json(force_bytes(geom_input)))



    @classmethod

    def from_gml(cls, gml_string):

        return cls(capi.from_gml(force_bytes(gml_string)))



                                          

                 

    def __or__(self, other):

        

        return self.union(other)



                 

    def __and__(self, other):

        

        return self.intersection(other)



                 

    def __sub__(self, other):

        

        return self.difference(other)



                 

    def __xor__(self, other):

        

        return self.sym_difference(other)



    def __eq__(self, other):

        

        return isinstance(other, OGRGeometry) and self.equals(other)



    def __str__(self):

        

        return self.wkt



                                   

    @property

    def dimension(self):

        

        return capi.get_dims(self.ptr)



    @property

    def coord_dim(self):

        

        return capi.get_coord_dim(self.ptr)



    @property

    def geom_count(self):

        

        return capi.get_geom_count(self.ptr)



    @property

    def point_count(self):

        

        return capi.get_point_count(self.ptr)



    @property

    def num_points(self):

        

        return self.point_count



    @property

    def num_coords(self):

        

        return self.point_count



    @property

    def geom_type(self):

        

        return OGRGeomType(capi.get_geom_type(self.ptr))



    @property

    def geom_name(self):

        

        return capi.get_geom_name(self.ptr)



    @property

    def area(self):

        

        return capi.get_area(self.ptr)



    @property

    def envelope(self):

        

                                                    

        return Envelope(capi.get_envelope(self.ptr, byref(OGREnvelope())))



    @property

    def empty(self):

        return capi.is_empty(self.ptr)



    @property

    def extent(self):

        

        return self.envelope.tuple



    @property

    def is_3d(self):

        

        return capi.is_3d(self.ptr)



    def set_3d(self, value):

        

        if value is True:

            capi.set_3d(self.ptr, 1)

        elif value is False:

            capi.set_3d(self.ptr, 0)

        else:

            raise ValueError(f"Input to 'set_3d' must be a boolean, got '{value!r}'.")



    @property

    def is_measured(self):

        

        return capi.is_measured(self.ptr)



    def set_measured(self, value):

        

        if value is True:

            capi.set_measured(self.ptr, 1)

        elif value is False:

            capi.set_measured(self.ptr, 0)

        else:

            raise ValueError(

                f"Input to 'set_measured' must be a boolean, got '{value!r}'."

            )



    @property

    def has_curve(self):

        

        return capi.has_curve_geom(self.ptr, 0)



    def get_linear_geometry(self):

        

        return OGRGeometry(capi.get_linear_geom(self.ptr, 0, None))



    def get_curve_geometry(self):

        

        return OGRGeometry(capi.get_curve_geom(self.ptr, None))



                                                   



                      

    def _get_srs(self):

        

        try:

            srs_ptr = capi.get_geom_srs(self.ptr)

            return SpatialReference(srs_api.clone_srs(srs_ptr))

        except SRSException:

            return None



    def _set_srs(self, srs):

        

                                                                            

                                                                     

                                                                       

                                                                  

        if isinstance(srs, SpatialReference):

            srs_ptr = srs.ptr

        elif isinstance(srs, (int, str)):

            sr = SpatialReference(srs)

            srs_ptr = sr.ptr

        elif srs is None:

            srs_ptr = None

        else:

            raise TypeError(

                "Cannot assign spatial reference with object of type: %s" % type(srs)

            )

        capi.assign_srs(self.ptr, srs_ptr)



    srs = property(_get_srs, _set_srs)



                       

    def _get_srid(self):

        srs = self.srs

        if srs:

            return srs.srid

        return None



    def _set_srid(self, srid):

        if isinstance(srid, int) or srid is None:

            self.srs = srid

        else:

            raise TypeError("SRID must be set with an integer.")



    srid = property(_get_srid, _set_srid)



                              

    def _geos_ptr(self):

        from django.contrib.gis.geos import GEOSGeometry



        return GEOSGeometry._from_wkb(self.wkb)



    @property

    def geos(self):

        

        if self.geos_support:

            from django.contrib.gis.geos import GEOSGeometry



            return GEOSGeometry(self._geos_ptr(), self.srid)

        else:

            from django.contrib.gis.geos import GEOSException



            raise GEOSException(f"GEOS does not support {self.__class__.__qualname__}.")



    @property

    def gml(self):

        

        return capi.to_gml(self.ptr)



    @property

    def hex(self):

        

        return b2a_hex(self.wkb).upper()



    @property

    def json(self):

        

        return capi.to_json(self.ptr)



    geojson = json



    @property

    def kml(self):

        

        return capi.to_kml(self.ptr, None)



    @property

    def wkb_size(self):

        

        return capi.get_wkbsize(self.ptr)



    @property

    def wkb(self):

        

        if sys.byteorder == "little":

            byteorder = 1                            

        else:

            byteorder = 0          

        sz = self.wkb_size

                                                                      

                    

        buf = (c_ubyte * sz)()

                                                                      

                                                                     

                                                                                                           

        to_wkb = capi.to_iso_wkb if self.is_measured else capi.to_wkb

        to_wkb(self.ptr, byteorder, byref(buf))

                                                          

        return memoryview(string_at(buf, sz))



    @property

    def wkt(self):

        

                                                                      

                                                                     

                                                                                           

        to_wkt = capi.to_iso_wkt if self.is_measured else capi.to_wkt

        return to_wkt(self.ptr, byref(c_char_p()))



    @property

    def ewkt(self):

        

        srs = self.srs

        if srs and srs.srid:

            return "SRID=%s;%s" % (srs.srid, self.wkt)

        else:

            return self.wkt



                                

    def clone(self):

        

        return OGRGeometry(capi.clone_geom(self.ptr), self.srs)



    def close_rings(self):

        

                                 

        capi.geom_close_rings(self.ptr)



    def transform(self, coord_trans, clone=False):

        

        if clone:

            klone = self.clone()

            klone.transform(coord_trans)

            return klone



                                                                      

                                        

        if isinstance(coord_trans, CoordTransform):

            capi.geom_transform(self.ptr, coord_trans.ptr)

        elif isinstance(coord_trans, SpatialReference):

            capi.geom_transform_to(self.ptr, coord_trans.ptr)

        elif isinstance(coord_trans, (int, str)):

            sr = SpatialReference(coord_trans)

            capi.geom_transform_to(self.ptr, sr.ptr)

        else:

            raise TypeError(

                "Transform only accepts CoordTransform, "

                "SpatialReference, string, and integer objects."

            )



                                

    def _topology(self, func, other):

        

        if not isinstance(other, OGRGeometry):

            raise TypeError(

                "Must use another OGRGeometry object for topology operations!"

            )



                                                                              

                  

        return func(self.ptr, other.ptr)



    def intersects(self, other):

        

        return self._topology(capi.ogr_intersects, other)



    def equals(self, other):

        

        return self._topology(capi.ogr_equals, other)



    def disjoint(self, other):

        

        return self._topology(capi.ogr_disjoint, other)



    def touches(self, other):

        

        return self._topology(capi.ogr_touches, other)



    def crosses(self, other):

        

        return self._topology(capi.ogr_crosses, other)



    def within(self, other):

        

        return self._topology(capi.ogr_within, other)



    def contains(self, other):

        

        return self._topology(capi.ogr_contains, other)



    def overlaps(self, other):

        

        return self._topology(capi.ogr_overlaps, other)



                                           

    def _geomgen(self, gen_func, other=None):

        

        if isinstance(other, OGRGeometry):

            return OGRGeometry(gen_func(self.ptr, other.ptr), self.srs)

        else:

            return OGRGeometry(gen_func(self.ptr), self.srs)



    @property

    def boundary(self):

        

        return self._geomgen(capi.get_boundary)



    @property

    def convex_hull(self):

        

        return self._geomgen(capi.geom_convex_hull)



    def difference(self, other):

        

        return self._geomgen(capi.geom_diff, other)



    def intersection(self, other):

        

        return self._geomgen(capi.geom_intersection, other)



    def sym_difference(self, other):

        

        return self._geomgen(capi.geom_sym_diff, other)



    def union(self, other):

        

        return self._geomgen(capi.geom_union, other)



    @property

    def centroid(self):

        

                                                              

        p = OGRGeometry(OGRGeomType("Point"))

        capi.get_centroid(self.ptr, p.ptr)

        return p





                                  

class Point(OGRGeometry):

    def _geos_ptr(self):

        from django.contrib.gis import geos



        return geos.Point._create_empty() if self.empty else super()._geos_ptr()



    @classmethod

    def _create_empty(cls):

        return capi.create_geom(OGRGeomType("point").num)



    @property

    def x(self):

        

        return capi.getx(self.ptr, 0)



    @property

    def y(self):

        

        return capi.gety(self.ptr, 0)



    @property

    def z(self):

        

        if self.is_3d:

            return capi.getz(self.ptr, 0)



    @property

    def m(self):

        

        if self.is_measured:

            return capi.getm(self.ptr, 0)



    @property

    def tuple(self):

        

        if self.is_3d and self.is_measured:

            return self.x, self.y, self.z, self.m

        if self.is_3d:

            return self.x, self.y, self.z

        if self.is_measured:

            return self.x, self.y, self.m

        return self.x, self.y



    coords = tuple





class LineString(OGRGeometry):

    def __getitem__(self, index):

        

        if 0 <= index < self.point_count:

            x, y, z, m = c_double(), c_double(), c_double(), c_double()

            capi.get_point(self.ptr, index, byref(x), byref(y), byref(z), byref(m))

            if self.is_3d and self.is_measured:

                return x.value, y.value, z.value, m.value

            if self.is_3d:

                return x.value, y.value, z.value

            if self.is_measured:

                return x.value, y.value, m.value

            dim = self.coord_dim

            if dim == 1:

                return (x.value,)

            elif dim == 2:

                return (x.value, y.value)

        else:

            raise IndexError(

                "Index out of range when accessing points of a line string: %s." % index

            )



    def __len__(self):

        

        return self.point_count



    @property

    def tuple(self):

        

        return tuple(self[i] for i in range(len(self)))



    coords = tuple



    def _listarr(self, func):

        

        return [func(self.ptr, i) for i in range(len(self))]



    @property

    def x(self):

        

        return self._listarr(capi.getx)



    @property

    def y(self):

        

        return self._listarr(capi.gety)



    @property

    def z(self):

        

        if self.is_3d:

            return self._listarr(capi.getz)



    @property

    def m(self):

        

        if self.is_measured:

            return self._listarr(capi.getm)





                                   

class LinearRing(LineString):

    pass





class Polygon(OGRGeometry):

    def __len__(self):

        

        return self.geom_count



    def __getitem__(self, index):

        

        if 0 <= index < self.geom_count:

            return OGRGeometry(

                capi.clone_geom(capi.get_geom_ref(self.ptr, index)), self.srs

            )

        else:

            raise IndexError(

                "Index out of range when accessing rings of a polygon: %s." % index

            )



                        

    @property

    def shell(self):

        

        return self[0]                           



    exterior_ring = shell



    @property

    def tuple(self):

        

        return tuple(self[i].tuple for i in range(self.geom_count))



    coords = tuple



    @property

    def point_count(self):

        

                                                                      

        return sum(self[i].point_count for i in range(self.geom_count))





class CircularString(LineString):

    geos_support = False





class CurvePolygon(Polygon):

    geos_support = False





class CompoundCurve(OGRGeometry):

    geos_support = False





                                 

class GeometryCollection(OGRGeometry):

    



    def __getitem__(self, index):

        

        if 0 <= index < self.geom_count:

            return OGRGeometry(

                capi.clone_geom(capi.get_geom_ref(self.ptr, index)), self.srs

            )

        else:

            raise IndexError(

                "Index out of range when accessing geometry in a collection: %s."

                % index

            )



    def __len__(self):

        

        return self.geom_count



    def add(self, geom):

        

        if isinstance(geom, OGRGeometry):

            if isinstance(geom, self.__class__):

                for g in geom:

                    capi.add_geom(self.ptr, g.ptr)

            else:

                capi.add_geom(self.ptr, geom.ptr)

        elif isinstance(geom, str):

            tmp = OGRGeometry(geom)

            capi.add_geom(self.ptr, tmp.ptr)

        else:

            raise GDALException("Must add an OGRGeometry.")



    @property

    def point_count(self):

        

                                                                             

        return sum(self[i].point_count for i in range(self.geom_count))



    @property

    def tuple(self):

        

        return tuple(self[i].tuple for i in range(self.geom_count))



    coords = tuple





                          

class MultiPoint(GeometryCollection):

    pass





class MultiLineString(GeometryCollection):

    pass





class MultiPolygon(GeometryCollection):

    pass





class MultiSurface(GeometryCollection):

    geos_support = False





class MultiCurve(GeometryCollection):

    geos_support = False





                                                                    

GEO_CLASSES = {

    1: Point,

    2: LineString,

    3: Polygon,

    4: MultiPoint,

    5: MultiLineString,

    6: MultiPolygon,

    7: GeometryCollection,

    8: CircularString,

    9: CompoundCurve,

    10: CurvePolygon,

    11: MultiCurve,

    12: MultiSurface,

    101: LinearRing,

    1008: CircularString,                    

    1009: CompoundCurve,                   

    1010: CurvePolygon,                  

    1011: MultiCurve,                

    1012: MultiSurface,                

    2001: Point,           

    2002: LineString,                

    2003: Polygon,             

    2004: MultiPoint,                

    2005: MultiLineString,                     

    2006: MultiPolygon,                  

    2007: GeometryCollection,                        

    2008: CircularString,                    

    2009: CompoundCurve,                   

    2010: CurvePolygon,                  

    2011: MultiCurve,                

    2012: MultiSurface,                

    3001: Point,            

    3002: LineString,                 

    3003: Polygon,              

    3004: MultiPoint,                 

    3005: MultiLineString,                      

    3006: MultiPolygon,                   

    3007: GeometryCollection,                         

    3008: CircularString,                     

    3009: CompoundCurve,                    

    3010: CurvePolygon,                   

    3011: MultiCurve,                 

    3012: MultiSurface,                   

    1 + OGRGeomType.wkb25bit: Point,           

    2 + OGRGeomType.wkb25bit: LineString,                

    3 + OGRGeomType.wkb25bit: Polygon,             

    4 + OGRGeomType.wkb25bit: MultiPoint,                

    5 + OGRGeomType.wkb25bit: MultiLineString,                     

    6 + OGRGeomType.wkb25bit: MultiPolygon,                  

    7 + OGRGeomType.wkb25bit: GeometryCollection,                        

}

