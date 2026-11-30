import tomllib
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

from gdo.base.Application import Application
from gdo.base.Render import Mode
from gdo.base.Trans import Trans
from gdo.core.GDO_Server import GDO_Server
from gdo.form.GDT_Form import GDT_Form
from gdo.form.MethodForm import MethodForm
from gdo.websocket.method.raw import raw


class RawFormTest(TestCase):
    def test_hint_uses_and_escapes_the_websocket_server_trigger(self):
        lang_dir = Path(__file__).resolve().parents[1] / 'lang'
        for iso, example in (('en', 'try &lt;help'), ('de', 'zum Beispiel &lt;help')):
            with self.subTest(iso=iso):
                with (lang_dir / f'websocket_{iso}.toml').open('rb') as stream:
                    translations = tomllib.load(stream)
                server = Mock()
                server.get_trigger.return_value = '<'
                form = GDT_Form()
                with (patch.object(GDO_Server, 'get_by_connector', return_value=server) as find_server,
                      patch.object(MethodForm, 'gdo_create_form'),
                      patch.object(Application, 'get_mode', return_value=Mode.render_html),
                      patch.object(Application, 'get_lang_iso', return_value=iso),
                      patch.dict(Trans.CACHE, {iso: translations})):
                    raw().gdo_create_form(form)
                    self.assertIn(example, form.render_text(Mode.render_html))
                find_server.assert_called_once_with('websocket')
