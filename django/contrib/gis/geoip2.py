



import ipaddress

import socket



from django.conf import settings

from django.core.exceptions import ValidationError

from django.core.validators import validate_ipv46_address

from django.utils._os import to_path

from django.utils.functional import cached_property



__all__ = ["HAS_GEOIP2"]



try:

    import geoip2.database

except ImportError:                    

    HAS_GEOIP2 = False

else:

    HAS_GEOIP2 = True

    __all__ += ["GeoIP2", "GeoIP2Exception"]





                                                                           

                                                                      

SUPPORTED_DATABASE_TYPES = {

    "DBIP-City-Lite",

    "DBIP-Country-Lite",

    "GeoIP2-City",

    "GeoIP2-Country",

    "GeoLite2-City",

    "GeoLite2-Country",

}





class GeoIP2Exception(Exception):

    pass





class GeoIP2:

                                         

                                                            

    MODE_AUTO = 0

                                          

    MODE_MMAP_EXT = 1

                                        

    MODE_MMAP = 2

                                                  

    MODE_FILE = 4

                                             

    MODE_MEMORY = 8

    cache_options = frozenset(

        (MODE_AUTO, MODE_MMAP_EXT, MODE_MMAP, MODE_FILE, MODE_MEMORY)

    )



    _path = None

    _reader = None



    def __init__(self, path=None, cache=0, country=None, city=None):

        

        if cache not in self.cache_options:

            raise GeoIP2Exception("Invalid GeoIP caching option: %s" % cache)



        path = path or getattr(settings, "GEOIP_PATH", None)

        city = city or getattr(settings, "GEOIP_CITY", "GeoLite2-City.mmdb")

        country = country or getattr(settings, "GEOIP_COUNTRY", "GeoLite2-Country.mmdb")



        if not path:

            raise GeoIP2Exception(

                "GeoIP path must be provided via parameter or the GEOIP_PATH setting."

            )



        path = to_path(path)



                                                                       

        for path in (path, path / city, path / country):

            if path.is_file():

                self._path = path

                self._reader = geoip2.database.Reader(path, mode=cache)

                break

        else:

            raise GeoIP2Exception(

                "Path must be a valid database or directory containing databases."

            )



        database_type = self._metadata.database_type

        if database_type not in SUPPORTED_DATABASE_TYPES:

            raise GeoIP2Exception(f"Unable to handle database edition: {database_type}")



    def __del__(self):

                                                      

        if self._reader:

            self._reader.close()



    def __repr__(self):

        m = self._metadata

        version = f"v{m.binary_format_major_version}.{m.binary_format_minor_version}"

        return f"<{self.__class__.__name__} [{version}] _path='{self._path}'>"



    @cached_property

    def _metadata(self):

        return self._reader.metadata()



    @cached_property

    def is_city(self):

        return "City" in self._metadata.database_type



    @cached_property

    def is_country(self):

        return "Country" in self._metadata.database_type



    def _query(self, query, *, require_city=False):

        if not isinstance(query, (str, ipaddress.IPv4Address, ipaddress.IPv6Address)):

            raise TypeError(

                "GeoIP query must be a string or instance of IPv4Address or "

                "IPv6Address, not type %s" % type(query).__name__,

            )



        if require_city and not self.is_city:

            raise GeoIP2Exception(f"Invalid GeoIP city data file: {self._path}")



        if isinstance(query, str):

            try:

                validate_ipv46_address(query)

            except ValidationError:

                                                                               

                query = socket.gethostbyname(query)



        function = self._reader.city if self.is_city else self._reader.country

        return function(query)



    def city(self, query):

        

        response = self._query(query, require_city=True)

        region = response.subdivisions[0] if response.subdivisions else None

        return {

            "accuracy_radius": response.location.accuracy_radius,

            "city": response.city.name,

            "continent_code": response.continent.code,

            "continent_name": response.continent.name,

            "country_code": response.country.iso_code,

            "country_name": response.country.name,

            "is_in_european_union": response.country.is_in_european_union,

            "latitude": response.location.latitude,

            "longitude": response.location.longitude,

            "metro_code": response.location.metro_code,

            "postal_code": response.postal.code,

            "region_code": region.iso_code if region else None,

            "region_name": region.name if region else None,

            "time_zone": response.location.time_zone,

                                              

            "dma_code": response.location.metro_code,

            "region": region.iso_code if region else None,

        }



    def country_code(self, query):

        

        return self.country(query)["country_code"]



    def country_name(self, query):

        

        return self.country(query)["country_name"]



    def country(self, query):

        

        response = self._query(query, require_city=False)

        return {

            "continent_code": response.continent.code,

            "continent_name": response.continent.name,

            "country_code": response.country.iso_code,

            "country_name": response.country.name,

            "is_in_european_union": response.country.is_in_european_union,

        }



    def lon_lat(self, query):

        

        data = self.city(query)

        return data["longitude"], data["latitude"]



    def lat_lon(self, query):

        

        data = self.city(query)

        return data["latitude"], data["longitude"]



    def geos(self, query):

        

                                                                         

        from django.contrib.gis.geos import Point



        return Point(self.lon_lat(query), srid=4326)

