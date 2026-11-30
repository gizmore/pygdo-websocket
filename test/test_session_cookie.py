import unittest
from unittest.mock import MagicMock, patch

from gdo.base.Application import Application
from gdo.websocket.connector.Websocket import Websocket
from gdo.websocket.module_websocket import module_websocket


class WebsocketSessionCookieTest(unittest.TestCase):
    def test_chat_accepts_only_authenticated_members_or_password_guests(self):
        session = MagicMock()
        session.is_persisted.return_value = True
        user = session.get_user.return_value
        user.is_user.return_value = True
        user.is_persisted.return_value = True
        with patch('gdo.websocket.connector.Websocket.module_enabled', return_value=True):
            for authenticated, guest, password, expected in (
                (False, False, '', None), (True, False, '', user),
                (False, True, 'stored-hash', None), (True, True, '', None),
                (True, True, 'stored-hash', user),
            ):
                with self.subTest(authenticated=authenticated, guest=guest, has_password=bool(password)):
                    user.is_authenticated.return_value = authenticated
                    user.is_type.return_value = guest
                    user.get_setting_val.return_value = password
                    self.assertIs(expected, Websocket.authenticated_session_user(session))

    def test_uses_configured_cookie_name_and_default(self):
        for configured, expected in (('PyGDO', 'PyGDO'), (None, 'GDO'), ('', 'GDO')):
            with self.subTest(configured=configured):
                module = object.__new__(module_websocket)
                module.cfg_client_tls = MagicMock(return_value=True)
                module.cfg_client_host = MagicMock(return_value='localhost')
                module.cfg_client_port = MagicMock(return_value=61555)
                module.get_config_value = MagicMock(return_value=False)
                module.add_js_inline = MagicMock()
                with patch.object(Application, 'config', return_value=configured), \
                     patch.object(Application, 'get_cookie', return_value='test-session') as get_cookie:
                    module.gdo_init_sidebar(None)
                get_cookie.assert_called_once_with(expected)
                self.assertIn('test-session', module.add_js_inline.call_args.args[0])
