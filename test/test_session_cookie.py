import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from gdo.base.Application import Application
from gdo.websocket.ChatPolicy import parse_auth, signature
from gdo.websocket.connector.Websocket import Websocket
from gdo.websocket.module_websocket import module_websocket


class WebsocketSessionCookieTest(unittest.TestCase):
    def test_embed_api_gates_access_and_signs_config_for_current_session(self):
        module = object.__new__(module_websocket)
        module.t = lambda key, args: key
        user = MagicMock()
        with (patch.object(Websocket, 'can_chat', return_value=False) as can_chat,
              patch.object(module, 'chat_cookie', return_value='session-1'),
              patch.object(Application, 'config', return_value='test-key')):
            self.assertIn('ws_chat_sign_in', module.embed_chat(user).render_html())
            can_chat.assert_called_once_with(user)
            can_chat.return_value = True
            markup = module.embed_chat(user).render_html()
            self.assertIn('data-ws-chat="---"', markup)
            self.assertIn('<template>', markup)
            self.assertIn('data-ws-log data-ws-latest', markup)
            markup = module.embed_chat(user, allow_dog_cmds=False, allow_mira_ai=True, all_to_mira=True).render_html()
            self.assertIn('data-ws-chat="011"', markup)
            self.assertIn(f'data-ws-signature="{signature("011", "session-1")}"', markup)

    def test_signed_policy_rejects_edited_flags_or_different_session(self):
        with patch.object(Application, 'config', return_value='test-key'):
            mac = signature('011', 'session-1')
            self.assertEqual(('session-1', '011'), parse_auth(f'ws-embed:011:{mac}:session-1'))
            self.assertIsNone(parse_auth(f'ws-embed:111:{mac}:session-1'))
            self.assertIsNone(parse_auth(f'ws-embed:011:{mac}:session-2'))
            self.assertIsNone(parse_auth(f'ws-embed:01x:{mac}:session-1'))
            self.assertEqual(('session-1', '---'), parse_auth('session-1'))
        with patch.object(Application, 'config', return_value=''):
            self.assertIsNone(parse_auth(f'ws-embed:011:{mac}:session-1'))

    def test_livestream_and_console_connections_have_separate_command_policy(self):
        connector = Websocket()
        connector._server = SimpleNamespace(get_trigger=lambda: '$', get_connector=lambda: connector)
        mod = MagicMock()
        user = MagicMock()
        raw = SimpleNamespace(gdo_user=user, gdo_chat_policy='---', send_message=MagicMock())
        live = SimpleNamespace(gdo_user=user, gdo_chat_policy='011', send_message=MagicMock())
        with (patch.object(connector, 'module_websocket', return_value=mod),
              patch.object(Application, 'init_thread'), patch.object(Application, 'tick'),
              patch.object(Application, 'init_common'), patch.object(Application, 'set_current_user'),
              patch.object(Application, 'MESSAGES', create=True) as messages,
              patch('gdo.core.GDO_Session.GDO_Session.for_user'),
              patch('gdo.websocket.connector.Websocket.Logger.debug'),
              patch('gdo.websocket.connector.Websocket.t', side_effect=lambda key: key)):
            mod.cfg_allow_dog_cmds.return_value = True
            mod.cfg_allow_mira_ai.return_value = False
            connector.handler({'handler': raw}, None, '$ping')
            self.assertFalse(messages.put.call_args.args[0]._ws_all_to_mira)
            messages.put.reset_mock()
            connector.handler({'handler': live}, None, '$ping')
            live.send_message.assert_called_once_with('err_ws_dog_cmds_disabled')
            mod.cfg_allow_dog_cmds.return_value = False
            connector.handler({'handler': raw}, None, '$ping')
            raw.send_message.assert_called_once_with('err_ws_dog_cmds_disabled')
            mod.cfg_all_to_mira.return_value = False
            connector.handler({'handler': live}, None, 'Hello')
            live.send_message.assert_called_with('err_ws_mira_ai_disabled')
            messages.put.assert_not_called()
            mod.cfg_allow_mira_ai.return_value = True
            connector.handler({'handler': live}, None, 'Hello')
            self.assertTrue(messages.put.call_args.args[0]._ws_all_to_mira)
            connector.handler({'handler': raw}, None, 'Hello')
            self.assertFalse(messages.put.call_args.args[0]._ws_all_to_mira)
            live.gdo_chat_policy = '001'
            connector.handler({'handler': live}, None, 'Hello again')
            self.assertEqual('err_ws_mira_ai_disabled', live.send_message.call_args.args[0])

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
