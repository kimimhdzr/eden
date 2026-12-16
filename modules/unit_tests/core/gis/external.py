# Eden Unit Tests
#
# Tests for the GIS external data methods (issue #5: bare excepts)
#
# To run this script use:
# python web2py.py -S eden -M -R applications/eden/modules/unit_tests/core/gis/external.py

import sys
import unittest
from unittest import mock

from gluon import current

from core import GIS

from unit_tests import run_suite

# =============================================================================
class GeocodeErrorTests(unittest.TestCase):
    """ GIS.geocode() error handling """

    # -------------------------------------------------------------------------
    def setUp(self):

        try:
            import geopy
        except ImportError:
            self.skipTest("geopy not installed")

    # -------------------------------------------------------------------------
    def testGeocoderServiceError(self):
        """ A geocoder service error is logged and returned as message """

        from geopy.exc import GeocoderServiceError

        class FailingGeocoder:
            def geocode(self, query, **kwargs):
                raise GeocoderServiceError("Service unavailable")

        with mock.patch.object(current.log, "warning") as warning:
            output = GIS.geocode("Some Street 1", geocoder=FailingGeocoder)

        self.assertEqual(output, "Service unavailable")
        self.assertTrue(warning.called)

    # -------------------------------------------------------------------------
    def testGeocoderTimeout(self):
        """ A geocoder timeout (subclass of GeopyError) is handled too """

        from geopy.exc import GeocoderTimedOut

        class SlowGeocoder:
            def geocode(self, query, **kwargs):
                raise GeocoderTimedOut("Timed out")

        with mock.patch.object(current.log, "warning"):
            output = GIS.geocode("Some Street 1", geocoder=SlowGeocoder)

        self.assertEqual(output, "Timed out")

    # -------------------------------------------------------------------------
    def testKeyboardInterruptNotSwallowed(self):
        """ KeyboardInterrupt is no longer swallowed by the error handler """

        class InterruptedGeocoder:
            def geocode(self, query, **kwargs):
                raise KeyboardInterrupt()

        with self.assertRaises(KeyboardInterrupt):
            GIS.geocode("Some Street 1", geocoder=InterruptedGeocoder)

# =============================================================================
class ImportAdminAreasTests(unittest.TestCase):
    """ GIS.import_admin_areas() error handling """

    # -------------------------------------------------------------------------
    def testMissingOgr(self):
        """ Missing GDAL bindings are logged and nothing is imported """

        gis = GIS()

        # Setting a module to None in sys.modules makes importing it
        # raise ImportError, as if GDAL were not installed
        with mock.patch.dict(sys.modules, {"osgeo": None}), \
             mock.patch.object(current.log, "error") as error, \
             mock.patch.object(GIS, "import_gadm1_L0") as import_L0, \
             mock.patch.object(GIS, "import_gadm1") as import_Lx:
            result = gis.import_admin_areas(source="gadmv1")

        self.assertIsNone(result)
        self.assertTrue(error.called)
        self.assertIn("ogr", error.call_args[0][0])
        import_L0.assert_not_called()
        import_Lx.assert_not_called()

# =============================================================================
if __name__ == "__main__":

    run_suite(
        GeocodeErrorTests,
        ImportAdminAreasTests,
        )

# END ========================================================================
