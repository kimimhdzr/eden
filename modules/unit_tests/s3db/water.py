# Water Unit Tests
#
# To run this script use:
# python web2py.py -S eden -M -R applications/eden/modules/unit_tests/s3db/water.py
#
import unittest

from gluon import current
from gluon.storage import Storage

from unit_tests import run_suite

# =============================================================================
class WaterModelTests(unittest.TestCase):
    """ Tests for the Water module data model """

    # -------------------------------------------------------------------------
    def setUp(self):

        current.auth.override = True

        # Enable the module in the harness even if the template disables it
        settings = current.deployment_settings
        self.water_module_added = "water" not in settings.modules
        if self.water_module_added:
            settings.modules["water"] = Storage(name_nice="Water")

        loaded = current.response.get("eden_model_load")
        if loaded:
            for name in ("WaterWellModel", "WaterModel"):
                while name in loaded:
                    loaded.remove(name)

    # -------------------------------------------------------------------------
    def tearDown(self):

        current.db.rollback()
        current.auth.override = False

        if self.water_module_added:
            del current.deployment_settings.modules["water"]

    # -------------------------------------------------------------------------
    def testWellCrudStrings(self):
        """ Well pages have their own titles and buttons """

        current.s3db.table("water_well")
        strings = current.response.s3.crud_strings.get("water_well")

        self.assertIsNotNone(strings)
        self.assertEqual(str(strings.label_create), "Create Well")
        self.assertEqual(str(strings.title_list), "Wells")

    # -------------------------------------------------------------------------
    def testZoneTypeDeleteIsRestricted(self):
        """ Deleting a zone type that is in use fails and keeps its zones """

        s3db = current.s3db

        ttable = s3db.water_zone_type
        ztable = s3db.water_zone

        type_id = ttable.insert(name="WaterTestZoneType")
        zone_id = ztable.insert(name="WaterTestZone", zone_type_id=type_id)

        resource = s3db.resource("water_zone_type", id=type_id)
        deleted = resource.delete()

        self.assertEqual(deleted, 0)
        zone = current.db(ztable.id == zone_id).select(ztable.deleted,
                                                       limitby = (0, 1),
                                                       ).first()
        self.assertFalse(zone.deleted)

    # -------------------------------------------------------------------------
    def testUnusedZoneTypeCanBeDeleted(self):
        """ A zone type with no zones can still be deleted """

        s3db = current.s3db

        type_id = s3db.water_zone_type.insert(name="WaterTestUnusedType")

        resource = s3db.resource("water_zone_type", id=type_id)
        self.assertEqual(resource.delete(), 1)

# =============================================================================
if __name__ == "__main__":

    run_suite(
        WaterModelTests,
    )

# END ========================================================================
