# Eden Unit Tests
#
# Issue #6 (GitHub #17): narrowed bare excepts in controllers/inv.py
#
# To run this script use:
# python web2py.py -S eden -M -R applications/eden/modules/unit_tests/s3db/inv_excepts.py

import unittest

from gluon import HTTP, current
from gluon.storage import Storage

from unit_tests import run_suite
from unit_tests.s3db.helpers import ControllerRedirect, SupplyChainTestCase

# The JSON endpoints that answer HTTP 400 when the item ID is missing
JSON_ENDPOINTS = ("inv_item_quantity",
                  "inv_item_packs",
                  "recv_item_json",
                  "send_item_json",
                  )

# =============================================================================
class BrokenArgs(list):
    """ Request args that fail with an unexpected error when read """

    def __getitem__(self, index):
        raise RuntimeError("unexpected failure reading request.args")

# =============================================================================
class InvControllerExceptTests(SupplyChainTestCase):
    """ Narrowed excepts in controllers/inv.py (issue #6) """

    # -------------------------------------------------------------------------
    def testMissingIdStillAnswers400(self):
        """ A missing item ID (IndexError) still gives HTTP 400 """

        for name in JSON_ENDPOINTS:
            with self.subTest(endpoint=name):
                with self.controller("inv", function=name) as controller:
                    with self.assertRaises(HTTP) as error:
                        controller.module[name]()
                self.assertEqual(error.exception.status, 400)

    # -------------------------------------------------------------------------
    def testUnexpectedErrorIsNoLongerHidden(self):
        """ An error other than IndexError is not turned into HTTP 400 """

        # With the old bare except, this RuntimeError was caught and the
        # user got "No value provided!" (HTTP 400), hiding the real problem
        for name in JSON_ENDPOINTS:
            with self.subTest(endpoint=name):
                with self.controller("inv", function=name) as controller:
                    current.request.args = BrokenArgs()
                    with self.assertRaises(RuntimeError):
                        controller.module[name]()

    # -------------------------------------------------------------------------
    def testMissingShipmentIdRedirectsToSendList(self):
        """ A missing shipment ID redirects to inv/send (not a TypeError) """

        # Uses the real redirect(): redirect(f="send") used to raise TypeError
        for name in ("send_returns", "return_process", "send_cancel"):
            with self.subTest(controller=name):
                with self.controller("inv", function=name) as controller:
                    with self.assertRaises(ControllerRedirect) as redirect:
                        controller.module[name]()
                url = str(redirect.exception.url)
                self.assertTrue(url.endswith("/inv/send"), url)

    # -------------------------------------------------------------------------
    def testWarehousePrepWithoutSiteField(self):
        """ warehouse prep works when list_fields has no site_id, or is not set """

        s3db = current.s3db
        # prep reads db.inv_warehouse later on, so make sure it is defined
        s3db.table("inv_warehouse")
        saved_list_fields = s3db.get_config("inv_inv_item", "list_fields")
        saved_prep = s3db.inv_prep
        s3db.inv_prep = lambda r: None

        def run_prep(list_fields):
            s3db.configure("inv_inv_item", list_fields=list_fields)
            with self.controller("inv", function="warehouse") as controller:
                prep = controller.module["warehouse"]().prep
                r = Storage(component=Storage(name="inv_item"),
                            component_name="inv_item",
                            record=Storage(site_id=1),
                            method=None,
                            vars=Storage(),
                            representation="html",
                            resource=Storage(add_filter=lambda query: None,
                                             get_config=lambda key: None,
                                             ),
                            )
                return prep(r)

        try:
            # site_id not in list_fields: ValueError, nothing to remove
            self.assertTrue(run_prep(["item_id", "quantity"]))
            self.assertEqual(s3db.get_config("inv_inv_item", "list_fields"),
                             ["item_id", "quantity"])
            # No list_fields configured: AttributeError on None
            self.assertTrue(run_prep(None))
        finally:
            s3db.inv_prep = saved_prep
            s3db.configure("inv_inv_item", list_fields=saved_list_fields)

# =============================================================================
if __name__ == "__main__":

    run_suite(
        InvControllerExceptTests,
    )

# END ========================================================================
