# Eden Unit Tests
#
# To run this script use:
# python web2py.py -S eden -M -R applications/eden/modules/unit_tests/core/gis/controller.py

import io
import json
import os
import runpy
import unittest
from contextlib import contextmanager

from gluon import current, HTTP
from gluon.storage import Storage

from unit_tests import run_suite

__all__ = ("GISControllerTestCase",)

# =============================================================================
class _LogProxy:
    """ Read-through proxy for current.log capturing debug() calls """

    def __init__(self, target, record_debug):
        self._target = target
        self.debug = record_debug

    def __getattr__(self, name):
        return getattr(self._target, name)

# =============================================================================
class _CurrentProxy:
    """ Read-through proxy for gluon.current isolating current.log """

    def __init__(self, target, log_proxy):
        self._target = target
        self.log = log_proxy

    def __getattr__(self, name):
        return getattr(self._target, name)

# =============================================================================
class FakeQuery:
    """ Minimal pyDAL query expression stub supporting & and | """

    def __init__(self, expr=None):
        self.expr = expr

    def __and__(self, other):
        return FakeQuery(("&", self, other))

    def __or__(self, other):
        return FakeQuery(("|", self, other))

# =============================================================================
class FakeField:
    """ Minimal pyDAL Field stub supporting query operators and flags """

    def __init__(self, name):
        self.name = name
        self.readable = True
        self.writable = True

    def __eq__(self, other):
        return FakeQuery(("==", self.name, other))

    def __ne__(self, other):
        return FakeQuery(("!=", self.name, other))

# =============================================================================
class FakeTable:
    """ Minimal pyDAL Table stub caching FakeField instances and inserts """

    def __init__(self, tablename):
        self._tablename = tablename
        self._fields = {}
        self.inserted = []

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        field = self._fields.get(name)
        if field is None:
            field = FakeField("%s.%s" % (self._tablename, name))
            self._fields[name] = field
        return field

    def on(self, condition):
        return FakeQuery(("on", self._tablename, condition))

    def insert(self, **kwargs):
        row_id = len(self.inserted) + 1
        record = dict(kwargs)
        record["id"] = row_id
        self.inserted.append(record)
        return row_id

# =============================================================================
class FakeRow(Storage):
    """ Minimal pyDAL Row stub supporting attribute and 'table.field' access """

    def __getitem__(self, key):
        if key not in self and isinstance(key, str) and "." in key:
            table, field = key.split(".", 1)
            return super().__getitem__(table)[field]
        return super().__getitem__(key)

# =============================================================================
class FakeRows(list):
    """ Minimal pyDAL Rows stub supporting .first() and .as_dict(key=...) """

    def first(self):
        return self[0] if self else None

    def as_dict(self, key="id"):
        result = {}
        if "." in key:
            table, field = key.split(".", 1)
            for row in self:
                result[row[table][field]] = row
        else:
            for row in self:
                result[row[key]] = row
        return result

# =============================================================================
class FakeDB:
    """ Minimal pyDAL DB stub returning FakeRows and recording updates """

    def __init__(self, rows=None):
        self._rows = list(rows) if rows is not None else []
        self.updates = []

    def __call__(self, query):
        db_ref = self

        class FakeSet:
            def select(self, *fields, **kwargs):
                return FakeRows(db_ref._rows)

            def update(self, **kwargs):
                db_ref.updates.append((query, dict(kwargs)))
                return 1

        return FakeSet()

# =============================================================================
class GISControllerTestCase(unittest.TestCase):
    """ Unit tests for controllers/gis.py """

    # -------------------------------------------------------------------------
    @contextmanager
    def load_gis_controller(self,
                            function="index",
                            args=None,
                            args_obj=None,
                            get_vars=None,
                            post_vars=None,
                            request_method="GET",
                            body=None,
                            language="en",
                            overrides=None):
        """
            Load controllers/gis.py in an isolated request/response context
            and restore all mutated web2py globals on exit.
        """

        request = current.request
        response = current.response
        session = current.session
        s3 = response.s3

        had_session_s3_key = "s3" in session
        orig_session_s3 = session.get("s3")
        has_session_s3 = orig_session_s3 is not None
        has_language = has_session_s3 and "language" in orig_session_s3
        orig_language = orig_session_s3.get("language") if has_session_s3 else None

        has_request_method = "request_method" in request.env
        orig_request_method = request.env.get("request_method")

        state = Storage(
            controller = request.controller,
            function = request.function,
            args_class = request.args.__class__,
            args = list(request.args),
            vars = Storage(request.vars),
            _vars = Storage(getattr(request, "_vars", request.vars)),
            get_vars = Storage(request.get_vars),
            _get_vars = Storage(getattr(request, "_get_vars", request.get_vars)),
            post_vars = Storage(request.post_vars),
            _post_vars = Storage(getattr(request, "_post_vars", request.post_vars)),
            has_request_method = has_request_method,
            request_method = orig_request_method,
            _body = getattr(request, "_body", None),
            headers = dict(response.headers),
            prep = getattr(s3, "prep", None),
            postp = getattr(s3, "postp", None),
            filter = getattr(s3, "filter", None),
            had_session_s3_key = had_session_s3_key,
            orig_session_s3 = orig_session_s3,
            has_session_s3 = has_session_s3,
            has_language = has_language,
            language = orig_language,
            )

        debug_logs = []

        def record_debug(message, value=None):
            debug_logs.append((message, value))

        current_proxy = _CurrentProxy(current, _LogProxy(current.log, record_debug))

        def crud_controller(*cargs, **ckwargs):
            return Storage(args = cargs,
                           kwargs = ckwargs,
                           prep = response.s3.prep,
                           postp = response.s3.postp,
                           filter = getattr(response.s3, "filter", None),
                           )

        path = os.path.join(current.request.folder, "controllers", "gis.py")

        try:
            request.controller = "gis"
            request.function = function
            request.args = args_obj if args_obj is not None else state.args_class(list(args) if args else [])

            gvars = Storage(get_vars or {})
            pvars = Storage(post_vars or {})
            all_vars = Storage(gvars)
            all_vars.update(pvars)

            request._vars = all_vars
            request.vars = all_vars
            request._get_vars = gvars
            request.get_vars = gvars
            request._post_vars = pvars
            request.post_vars = pvars
            request.env.request_method = request_method
            if body is not None:
                request._body = body

            s3.prep = None
            s3.postp = None
            s3.filter = None
            if not has_session_s3:
                session.s3 = Storage()
            session.s3.language = language

            env = current.globalenv.copy()
            env.update({"request": request,
                        "response": response,
                        "session": session,
                        "db": current.db,
                        "s3db": current.s3db,
                        "settings": current.deployment_settings,
                        "auth": current.auth,
                        "s3": s3,
                        "get_vars": request.get_vars,
                        "current": current_proxy,
                        "crud_controller": crud_controller,
                        })
            if overrides:
                env.update(overrides)

            module = runpy.run_path(path, init_globals=env)
            yield Storage(module=module, debug_logs=debug_logs)
        finally:
            request.controller = state.controller
            request.function = state.function
            request.args = state.args_class(state.args)
            request._vars = Storage(state._vars)
            request.vars = Storage(state.vars)
            request._get_vars = Storage(state._get_vars)
            request.get_vars = Storage(state.get_vars)
            request._post_vars = Storage(state._post_vars)
            request.post_vars = Storage(state.post_vars)
            if state.has_request_method:
                request.env.request_method = state.request_method
            elif "request_method" in request.env:
                del request.env["request_method"]
            request._body = state._body
            response.headers.clear()
            response.headers.update(state.headers)
            s3.prep = state.prep
            s3.postp = state.postp
            s3.filter = state.filter
            if state.has_session_s3:
                if state.has_language:
                    session.s3.language = state.language
                else:
                    session.s3.pop("language", None)
            elif state.had_session_s3_key:
                session.s3 = state.orig_session_s3
            else:
                session.pop("s3", None)

    # -------------------------------------------------------------------------
    def test_controller_module_loads(self):
        """ Verify controllers/gis.py loads and exposes target actions """

        with self.load_gis_controller() as ctx:
            for name in ("define_map",
                         "ldata",
                         "hdata",
                         "l0",
                         "config",
                         "geocode_manual",
                         "maps"):
                self.assertIn(name, ctx.module)
                self.assertTrue(callable(ctx.module[name]))

    # -------------------------------------------------------------------------
    @staticmethod
    def _make_define_map_overrides():
        """ Build isolated gis and settings stubs for define_map() tests """

        calls = Storage(set_config=[], get_config=0, show_map=[])

        def set_config(cfg_id):
            calls.set_config.append(cfg_id)
            return Storage(wmsbrowser_url=None)

        def get_config():
            calls.get_config += 1
            return Storage(wmsbrowser_url=None)

        def show_map(**kwargs):
            calls.show_map.append(kwargs)
            return "<map>"

        overrides = {
            "gis": Storage(set_config=set_config,
                           get_config=get_config,
                           show_map=show_map),
            "settings": Storage(get_gis_legend=lambda: False,
                                get_gis_search_geonames=lambda: False,
                                get_gis_poi_create_resources=lambda: None),
        }
        return overrides, calls

    # -------------------------------------------------------------------------
    def test_define_map_invalid_config_string_falls_back_and_logs(self):
        """ Invalid string config var falls back to default config and logs ValueError """

        overrides, calls = self._make_define_map_overrides()
        with self.load_gis_controller(function="index",
                                      get_vars={"config": "abc"},
                                      overrides=overrides) as ctx:
            result = ctx.module["define_map"]()

        self.assertEqual(result, "<map>")
        self.assertEqual(calls.set_config, [])
        self.assertEqual(calls.get_config, 1)
        self.assertEqual(len(ctx.debug_logs), 1)
        msg, exc = ctx.debug_logs[0]
        self.assertIn("gis.define_map", msg)
        self.assertIn("'abc'", msg)
        self.assertIsInstance(exc, ValueError)

    # -------------------------------------------------------------------------
    def test_define_map_duplicate_config_list_falls_back_and_logs(self):
        """ Duplicate query var list falls back to default config and logs TypeError """

        overrides, calls = self._make_define_map_overrides()
        with self.load_gis_controller(function="index",
                                      get_vars={"config": ["1", "2"]},
                                      overrides=overrides) as ctx:
            result = ctx.module["define_map"]()

        self.assertEqual(result, "<map>")
        self.assertEqual(calls.set_config, [])
        self.assertEqual(calls.get_config, 1)
        self.assertEqual(len(ctx.debug_logs), 1)
        msg, exc = ctx.debug_logs[0]
        self.assertIn("gis.define_map", msg)
        self.assertIn("['1', '2']", msg)
        self.assertIsInstance(exc, TypeError)

    # -------------------------------------------------------------------------
    def test_define_map_valid_config_int_calls_set_config(self):
        """ Valid integer config var calls gis.set_config() without debug logs """

        overrides, calls = self._make_define_map_overrides()
        with self.load_gis_controller(function="index",
                                      get_vars={"config": "5"},
                                      overrides=overrides) as ctx:
            result = ctx.module["define_map"]()

        self.assertEqual(result, "<map>")
        self.assertEqual(calls.set_config, [5])
        self.assertEqual(calls.get_config, 0)
        self.assertEqual(ctx.debug_logs, [])

    # -------------------------------------------------------------------------
    def test_ldata_missing_arg_raises_400(self):
        """ Missing location_id arg in ldata() raises HTTP 400 """

        with self.load_gis_controller(function="ldata", args=[]) as ctx:
            with self.assertRaises(HTTP) as cm:
                ctx.module["ldata"]()

        self.assertEqual(cm.exception.status, 400)

    # -------------------------------------------------------------------------
    def test_hdata_missing_arg_raises_400(self):
        """ Missing location_id arg in hdata() raises HTTP 400 """

        with self.load_gis_controller(function="hdata", args=[]) as ctx:
            with self.assertRaises(HTTP) as cm:
                ctx.module["hdata"]()

        self.assertEqual(cm.exception.status, 400)

    # -------------------------------------------------------------------------
    def test_l0_missing_arg_raises_400_with_json_body(self):
        """ Missing record_id arg in l0() raises HTTP 400 with JSON message """

        with self.load_gis_controller(function="l0", args=[]) as ctx:
            with self.assertRaises(HTTP) as cm:
                ctx.module["l0"]()

        self.assertEqual(cm.exception.status, 400)
        self.assertIn("Need to specify a record ID!", cm.exception.body)

    # -------------------------------------------------------------------------
    def test_missing_arg_handlers_do_not_swallow_non_index_error(self):
        """ Non-IndexError failures on request.args[0] propagate out of ldata/hdata/l0 """

        class ExplodingArgs:
            def __getitem__(self, index):
                raise RuntimeError("boom")

        for fn_name in ("ldata", "hdata", "l0"):
            with self.subTest(function=fn_name):
                with self.load_gis_controller(function=fn_name,
                                              args_obj=ExplodingArgs()) as ctx:
                    with self.assertRaisesRegex(RuntimeError, "boom"):
                        ctx.module[fn_name]()

    # -------------------------------------------------------------------------
    @staticmethod
    def _make_ldata_row(loc_id, name, level, parent=None, name_l10n=None, translate=False):
        """ Build a flat or joined FakeRow matching ldata() query output """

        loc = FakeRow(id=loc_id,
                      name=name,
                      level=level,
                      parent=parent,
                      lon_min=None,
                      lat_min=None,
                      lon_max=None,
                      lat_max=None)
        if translate:
            return FakeRow(gis_location=loc,
                           gis_location_name=FakeRow(name_l10n=name_l10n))
        return loc

    # -------------------------------------------------------------------------
    @staticmethod
    def _make_ldata_overrides(rows, translate=False):
        """ Build isolated db/s3db/settings/s3base stubs for ldata() tests """

        return {
            "db": FakeDB(rows=rows),
            "s3db": Storage(gis_location=FakeTable("gis_location"),
                            gis_location_name=FakeTable("gis_location_name")),
            "settings": Storage(get_L10n_translate_gis_location=lambda: translate),
            "s3base": Storage(s3_keep_messages=lambda: None),
        }

    # -------------------------------------------------------------------------
    def test_ldata_unknown_location_returns_empty_json_and_logs(self):
        """ Unknown location_id in ldata() returns '{}' and logs KeyError """

        for translate, lang in ((False, "en"), (True, "fr")):
            with self.subTest(translate=translate):
                overrides = self._make_ldata_overrides(rows=[], translate=translate)
                with self.load_gis_controller(function="ldata",
                                              args=["999"],
                                              language=lang,
                                              overrides=overrides) as ctx:
                    result = ctx.module["ldata"]()

                self.assertEqual(result, "{}")
                self.assertEqual(len(ctx.debug_logs), 1)
                msg, exc = ctx.debug_logs[0]
                self.assertIn("gis.ldata", msg)
                self.assertIn("999", msg)
                self.assertIsInstance(exc, KeyError)

    # -------------------------------------------------------------------------
    def test_ldata_none_level_returns_empty_json_and_logs(self):
        """ Location with level=None in ldata() returns '{}' and logs TypeError """

        for translate, lang in ((False, "en"), (True, "fr")):
            with self.subTest(translate=translate):
                rows = [self._make_ldata_row(10, "Point", None, translate=translate)]
                overrides = self._make_ldata_overrides(rows=rows, translate=translate)
                with self.load_gis_controller(function="ldata",
                                              args=["10"],
                                              language=lang,
                                              overrides=overrides) as ctx:
                    result = ctx.module["ldata"]()

                self.assertEqual(result, "{}")
                self.assertEqual(len(ctx.debug_logs), 1)
                msg, exc = ctx.debug_logs[0]
                self.assertIn("gis.ldata", msg)
                self.assertIn("10", msg)
                self.assertIsInstance(exc, TypeError)

    # -------------------------------------------------------------------------
    def test_ldata_non_numeric_level_returns_empty_json_and_logs(self):
        """ Location with non-numeric level (e.g. 'GR') returns '{}' and logs ValueError """

        for translate, lang in ((False, "en"), (True, "fr")):
            with self.subTest(translate=translate):
                rows = [self._make_ldata_row(10, "Group", "GR", translate=translate)]
                overrides = self._make_ldata_overrides(rows=rows, translate=translate)
                with self.load_gis_controller(function="ldata",
                                              args=["10"],
                                              language=lang,
                                              overrides=overrides) as ctx:
                    result = ctx.module["ldata"]()

                self.assertEqual(result, "{}")
                self.assertEqual(len(ctx.debug_logs), 1)
                msg, exc = ctx.debug_logs[0]
                self.assertIn("gis.ldata", msg)
                self.assertIn("10", msg)
                self.assertIsInstance(exc, ValueError)

    # -------------------------------------------------------------------------
    def test_ldata_valid_l0_returns_children_json(self):
        """ Valid L0 parent with L1 child returns child JSON with zero debug logs """

        for translate, lang in ((False, "en"), (True, "fr")):
            with self.subTest(translate=translate):
                rows = [
                    self._make_ldata_row(10, "Country", "L0",
                                         name_l10n="Pays", translate=translate),
                    self._make_ldata_row(11, "Region", "L1", parent=10,
                                         name_l10n="Région", translate=translate),
                ]
                overrides = self._make_ldata_overrides(rows=rows, translate=translate)
                with self.load_gis_controller(function="ldata",
                                              args=["10"],
                                              language=lang,
                                              overrides=overrides) as ctx:
                    result = ctx.module["ldata"]()

                data = json.loads(result)
                self.assertIn("11", data)
                self.assertEqual(data["11"]["l"], 1)
                self.assertEqual(data["11"]["f"], 10)
                self.assertEqual(data["11"]["n"], "Région" if translate else "Region")
                self.assertEqual(ctx.debug_logs, [])

    # -------------------------------------------------------------------------
    def _run_config_postp(self, post_vars, item_payload, config_id=42):
        """ Invoke config() to capture postp() and run it on a url-representation payload """

        fake_s3db = Storage(set_method=lambda *a, **kw: None,
                            gis_rheader=None,
                            gis_layer_config=FakeTable("gis_layer_config"))
        with self.load_gis_controller(function="config",
                                      post_vars=post_vars,
                                      overrides={"s3db": fake_s3db}) as ctx:
            call = ctx.module["config"]()
            r = Storage(interactive=False, representation="url", id=config_id)
            output = {"item": json.dumps(item_payload)}
            result = call.postp(r, output)
            return json.loads(result["item"])

    # -------------------------------------------------------------------------
    def test_config_postp_temp_removes_message_and_sets_id(self):
        """ config() postp() with temp=True removes optional message and sets id """

        for payload in ({"status": "success", "message": "Saved"},
                        {"status": "success"}):
            with self.subTest(has_message="message" in payload):
                parsed = self._run_config_postp(
                    post_vars={"temp": True, "layers": "[]"},
                    item_payload=payload,
                    config_id=42,
                )
                self.assertNotIn("message", parsed)
                self.assertEqual(parsed["id"], 42)
                self.assertEqual(parsed["status"], "success")

    # -------------------------------------------------------------------------
    def test_config_postp_hide_removes_message(self):
        """ config() postp() with hide=True removes optional message without setting id """

        for payload in ({"status": "success", "message": "Saved"},
                        {"status": "success"}):
            with self.subTest(has_message="message" in payload):
                parsed = self._run_config_postp(
                    post_vars={"hide": True, "layers": "[]"},
                    item_payload=payload,
                    config_id=42,
                )
                self.assertNotIn("message", parsed)
                self.assertNotIn("id", parsed)
                self.assertEqual(parsed["status"], "success")

    # -------------------------------------------------------------------------
    def _run_geocode_manual_prep(self, method, db_rows, record_id=7):
        """ Invoke geocode_manual() with isolated stubs and run its captured prep() """

        show_map_calls = []

        def show_map(**kwargs):
            show_map_calls.append(kwargs)
            return "<geocode-map>"

        overrides = {
            "db": FakeDB(rows=db_rows),
            "s3db": Storage(gis_location=FakeTable("gis_location"),
                            configure=lambda *a, **kw: None),
            "gis": Storage(get_config=lambda: Storage(lat=10.0, lon=20.0, zoom=5),
                           show_map=show_map),
        }
        with self.load_gis_controller(function="geocode_manual",
                                      overrides=overrides) as ctx:
            call = ctx.module["geocode_manual"]()
            r = Storage(method=method, record=Storage(id=record_id), id=record_id)
            prep_result = call.prep(r)
        return prep_result, show_map_calls

    # -------------------------------------------------------------------------
    def test_geocode_manual_prep_update_uses_location_coords(self):
        """ geocode_manual() prep() on update uses coordinates from DB location """

        row = Storage(lat=1.5, lon=2.5, level=None)
        prep_result, show_map_calls = self._run_geocode_manual_prep(
            method="update",
            db_rows=[row],
        )

        self.assertTrue(prep_result)
        self.assertEqual(len(show_map_calls), 1)
        self.assertEqual(show_map_calls[0]["lat"], 1.5)
        self.assertEqual(show_map_calls[0]["lon"], 2.5)
        self.assertEqual(show_map_calls[0]["zoom"], 7)
        self.assertTrue(show_map_calls[0]["add_feature"])
        self.assertFalse(show_map_calls[0]["add_feature_active"])

    # -------------------------------------------------------------------------
    def test_geocode_manual_prep_read_without_coords_uses_config_defaults(self):
        """ geocode_manual() prep() on read falls back to config lat/lon when missing """

        for label, rows in (("null_coords", [Storage(lat=None, lon=None, level=None)]),
                            ("missing_record", [])):
            with self.subTest(case=label):
                prep_result, show_map_calls = self._run_geocode_manual_prep(
                    method="read",
                    db_rows=rows,
                )

                self.assertTrue(prep_result)
                self.assertEqual(len(show_map_calls), 1)
                self.assertEqual(show_map_calls[0]["lat"], 10.0)
                self.assertEqual(show_map_calls[0]["lon"], 20.0)
                self.assertEqual(show_map_calls[0]["zoom"], 7)
                self.assertFalse(show_map_calls[0]["add_feature"])
                self.assertFalse(show_map_calls[0]["add_feature_active"])

    # -------------------------------------------------------------------------
    def _run_maps(self, method, payload, args=None):
        """ Invoke maps() with isolated gis_wmc / gis_wmc_layer stubs """

        wmc_table = FakeTable("gis_wmc")
        layer_table = FakeTable("gis_wmc_layer")
        fake_db = FakeDB(rows=[])
        overrides = {
            "db": fake_db,
            "s3db": Storage(gis_wmc=wmc_table, gis_wmc_layer=layer_table),
        }
        body = io.StringIO(json.dumps(payload))
        with self.load_gis_controller(function="maps",
                                      args=args,
                                      request_method=method,
                                      body=body,
                                      overrides=overrides) as ctx:
            result = ctx.module["maps"]()
        return result, wmc_table, layer_table, fake_db

    # -------------------------------------------------------------------------
    def test_maps_post_optional_layer_keys_default_to_none(self):
        """ maps() POST defaults omitted optional layer keys to None """

        payload = {
            "map": {
                "center": [12.3, 45.6],
                "zoom": 8,
                "layers": [
                    {"source": "osm", "visibility": True, "title": "Base"},
                ],
            }
        }
        result, wmc_table, layer_table, _ = self._run_maps("POST", payload)

        self.assertEqual(json.loads(result), {"id": 1})
        self.assertEqual(len(layer_table.inserted), 1)
        layer = layer_table.inserted[0]
        self.assertEqual(layer["source"], "osm")
        self.assertIs(layer["visibility"], True)
        self.assertEqual(layer["title"], "Base")
        for key in ("opacity", "name", "type_", "group_", "fixed", "img_format", "transparent"):
            self.assertIsNone(layer[key])
        self.assertEqual(wmc_table.inserted[0]["layer_id"], [1])

    # -------------------------------------------------------------------------
    def test_maps_post_optional_layer_keys_preserved(self):
        """ maps() POST preserves all provided optional layer keys """

        payload = {
            "map": {
                "center": [12.3, 45.6],
                "zoom": 8,
                "layers": [
                    {
                        "source": "wms",
                        "visibility": True,
                        "title": "Roads",
                        "opacity": 0.7,
                        "name": "roads",
                        "type": "WMS",
                        "group": "overlay",
                        "fixed": True,
                        "format": "image/png",
                        "transparent": True,
                    },
                ],
            }
        }
        result, _, layer_table, _ = self._run_maps("POST", payload)

        self.assertEqual(json.loads(result), {"id": 1})
        layer = layer_table.inserted[0]
        self.assertEqual(layer["opacity"], 0.7)
        self.assertEqual(layer["name"], "roads")
        self.assertEqual(layer["type_"], "WMS")
        self.assertEqual(layer["group_"], "overlay")
        self.assertIs(layer["fixed"], True)
        self.assertEqual(layer["img_format"], "image/png")
        self.assertIs(layer["transparent"], True)

    # -------------------------------------------------------------------------
    def test_maps_put_optional_layer_keys_default_to_none_and_preserved(self):
        """ maps() PUT defaults omitted optional keys to None and preserves provided ones """

        payload = {
            "map": {
                "center": [1.0, 2.0],
                "zoom": 6,
                "layers": [
                    {"source": "osm", "visibility": False, "title": "Minimal"},
                    {
                        "source": "wms",
                        "visibility": True,
                        "title": "Full",
                        "opacity": 0.5,
                        "name": "full",
                        "type": "WMS",
                        "group": "background",
                        "fixed": False,
                        "format": "image/jpeg",
                        "transparent": False,
                    },
                ],
            }
        }
        result, _, layer_table, fake_db = self._run_maps("PUT", payload, args=["9"])

        self.assertEqual(json.loads(result), {"id": "9"})
        self.assertEqual(len(layer_table.inserted), 2)
        minimal = layer_table.inserted[0]
        for key in ("opacity", "name", "type_", "group_", "fixed", "img_format", "transparent"):
            self.assertIsNone(minimal[key])

        full = layer_table.inserted[1]
        self.assertEqual(full["opacity"], 0.5)
        self.assertEqual(full["name"], "full")
        self.assertEqual(full["type_"], "WMS")
        self.assertEqual(full["group_"], "background")
        self.assertIs(full["fixed"], False)
        self.assertEqual(full["img_format"], "image/jpeg")
        self.assertIs(full["transparent"], False)

        self.assertEqual(len(fake_db.updates), 1)
        self.assertEqual(fake_db.updates[0][1]["layer_id"], [1, 2])

    # -------------------------------------------------------------------------
    def test_maps_non_dict_layer_fails_fast(self):
        """ Non-dict layer entry in maps() POST/PUT raises AttributeError immediately """

        payload = {"map": {"center": [0, 0], "zoom": 3, "layers": [123]}}
        for method, args in (("POST", []), ("PUT", ["9"])):
            with self.subTest(method=method):
                with self.assertRaisesRegex(AttributeError, "'int' object has no attribute 'get'"):
                    self._run_maps(method, payload, args=args)

# =============================================================================
if __name__ == "__main__":

    run_suite(
        GISControllerTestCase,
        )

# END ========================================================================
