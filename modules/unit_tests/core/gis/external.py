# Eden Unit Tests
#
# Tests for the GIS external data methods (issue #5: bare excepts)
#
# To run this script use:
# python web2py.py -S eden -M -R applications/eden/modules/unit_tests/core/gis/external.py

import os
import sys
import unittest
from io import BytesIO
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
class GeocodeSettingsTests(unittest.TestCase):
    """ GIS.geocode() uses the right credentials for each service """

    # -------------------------------------------------------------------------
    def setUp(self):

        try:
            import geopy
        except ImportError:
            self.skipTest("geopy not installed")

        gis_settings = current.deployment_settings.gis
        self.saved = {key: gis_settings.get(key)
                      for key in ("api_google", "geonames_username")}
        gis_settings.api_google = "GOOGLE-KEY"
        gis_settings.geonames_username = "GEONAMES-USER"

    # -------------------------------------------------------------------------
    def tearDown(self):

        gis_settings = current.deployment_settings.gis
        for key, value in self.saved.items():
            if value is None:
                gis_settings.pop(key, None)
            else:
                gis_settings[key] = value

    # -------------------------------------------------------------------------
    def testGeoNamesUsesGeoNamesUsername(self):
        """ GeoNames geocoder gets the GeoNames username """

        with mock.patch("geopy.geocoders.GeoNames") as GeoNames:
            GeoNames.return_value.geocode.return_value = None
            output = GIS.geocode("Some Street 1", geocoder="geonames")

        GeoNames.assert_called_once_with(username="GEONAMES-USER")
        self.assertEqual(output, "No results found")

    # -------------------------------------------------------------------------
    def testGoogleUsesGoogleApiKey(self):
        """ Google geocoder gets the Google API key """

        with mock.patch("geopy.geocoders.GoogleV3") as GoogleV3:
            GoogleV3.return_value.geocode.return_value = None
            output = GIS.geocode("Some Street 1", geocoder="google")

        GoogleV3.assert_called_once_with(api_key="GOOGLE-KEY")
        self.assertEqual(output, "No results found")

# =============================================================================
class FetchKMLTests(unittest.TestCase):
    """ GIS.fetch_kml() with KML and KMZ downloads (which are bytes) """

    KML = b"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://earth.google.com/kml/2.2">
<Document>
<Placemark><name>Caf\xc3\xa9</name><Style><IconStyle><Icon><href>files/icon.png</href></Icon></IconStyle></Style></Placemark>
</Document>
</kml>"""

    # -------------------------------------------------------------------------
    def setUp(self):

        import tempfile
        self.tempdir = tempfile.TemporaryDirectory()
        folder = self.tempdir.name
        self.filepath = os.path.join(folder, "output.kml")

        # Write the KMZ cache into the temp folder, not the real static/cache
        # (request is a Storage, i.e. a dict, so patch.dict restores it safely)
        self.folder_patch = mock.patch.dict(current.request, {"folder": folder})
        self.folder_patch.start()

    # -------------------------------------------------------------------------
    def tearDown(self):

        self.folder_patch.stop()
        self.tempdir.cleanup()

    # -------------------------------------------------------------------------
    def fetch_kml(self, *downloads):
        """ Call fetch_kml with a fake download (no network access) """

        with mock.patch("gluon.tools.fetch", side_effect=list(downloads)) as fetch:
            warning = GIS().fetch_kml("https://example.org/layer.kml",
                                      self.filepath,
                                      "session_id_eden",
                                      "1",
                                      )
        if os.path.exists(self.filepath):
            with open(self.filepath, encoding="utf-8") as f:
                output = f.read()
        else:
            # Nothing was written
            output = None
        return warning, output, fetch

    # -------------------------------------------------------------------------
    def testPlainKML(self):
        """ A plain KML download is written to the cache as text """

        warning, output, fetch = self.fetch_kml(self.KML)

        self.assertEqual(warning, "")
        self.assertIn("<name>Caf\u00e9</name>", output)

    # -------------------------------------------------------------------------
    def testOverlayWarning(self):
        """ Overlays are detected in the downloaded KML """

        kml = self.KML.replace(b"</Document>",
                               b"<GroundOverlay></GroundOverlay></Document>")
        warning, output, fetch = self.fetch_kml(kml)

        self.assertEqual(warning, "GroundOverlay")

    # -------------------------------------------------------------------------
    def testKMZ(self):
        """ A KMZ download is unzipped, its files cached and references rewritten """

        import zipfile
        buffer = BytesIO()
        with zipfile.ZipFile(buffer, "w") as kmz:
            kmz.writestr("doc.kml", self.KML)
            kmz.writestr("files/", b"")         # Folder entry (skipped)
            kmz.writestr("files/icon.png", b"\x89PNG")

        warning, output, fetch = self.fetch_kml(buffer.getvalue())

        self.assertEqual(warning, "")
        self.assertIn("<name>Caf\u00e9</name>", output)
        # Reference rewritten to the cached copy
        self.assertNotIn("<href>files/icon.png</href>", output)
        self.assertIn("/static/cache/kml/files/icon.png", output)
        # Embedded file written to the cache
        icon = os.path.join(current.request.folder,
                            "static", "cache", "kml", "files", "icon.png")
        with open(icon, "rb") as f:
            self.assertEqual(f.read(), b"\x89PNG")

    # -------------------------------------------------------------------------
    def testUnsafeKMZEntry(self):
        """ A KMZ entry with ../ in its path is never written outside the cache """

        import zipfile
        buffer = BytesIO()
        with zipfile.ZipFile(buffer, "w") as kmz:
            kmz.writestr("doc.kml", self.KML)
            kmz.writestr("../unsafe.txt", b"unsafe")

        with mock.patch.object(current.log, "warning") as warning_log:
            warning, output, fetch = self.fetch_kml(buffer.getvalue())

        # static/cache exists (it holds the kml cache folder), so this
        # would be written if the entry were not skipped
        unsafe = os.path.join(current.request.folder,
                              "static", "cache", "unsafe.txt")
        self.assertFalse(os.path.exists(unsafe))
        self.assertTrue(warning_log.called)
        self.assertIn("../unsafe.txt", warning_log.call_args[0][0])
        # The main KML is still processed
        self.assertIn("<name>Caf\u00e9</name>", output)

    # -------------------------------------------------------------------------
    def testDamagedKMZ(self):
        """ A damaged KMZ logs an error and does not raise """

        damaged = b"PK\x03\x04 this is not really a zip file"

        with mock.patch.object(current.log, "error") as error_log:
            warning, output, fetch = self.fetch_kml(damaged)

        self.assertEqual(warning, "")
        self.assertIsNone(output)
        self.assertTrue(error_log.called)
        self.assertIn("Cannot open KMZ", error_log.call_args[0][0])

    # -------------------------------------------------------------------------
    def testNetworkLink(self):
        """ A NetworkLink is not followed, only logged """

        link = b"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://earth.google.com/kml/2.2">
<NetworkLink><Link><href>https://example.org/linked.kml</href></Link></NetworkLink>
</kml>"""

        with mock.patch.object(current.log, "warning") as warning_log:
            warning, output, fetch = self.fetch_kml(link, self.KML)

        # Only the original file is downloaded
        self.assertEqual(fetch.call_count, 1)
        self.assertTrue(warning_log.called)
        self.assertIn("NetworkLink", warning_log.call_args[0][0])
        self.assertIn("<NetworkLink>", output)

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
        GeocodeSettingsTests,
        FetchKMLTests,
        ImportAdminAreasTests,
        )

# END ========================================================================
