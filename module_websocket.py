import json
from html import escape

from gdo.base.Application import Application
from gdo.base.GDO_Module import GDO_Module
from gdo.base.GDT import GDT
from gdo.core.GDO_Server import GDO_Server
from gdo.core.Connector import Connector
from gdo.core.GDO_Session import GDO_Session
from gdo.core.GDO_User import GDO_User
from gdo.core.GDT_Bool import GDT_Bool
from gdo.core.GDT_Path import GDT_Path
from gdo.message.GDT_HTML import GDT_HTML
from gdo.net.GDT_Host import GDT_Host
from gdo.net.GDT_Port import GDT_Port
from gdo.ui.GDT_Link import GDT_Link
from gdo.ui.GDT_Page import GDT_Page
from gdo.ui.GDT_PageLocation import GDT_PageLocation
from gdo.websocket.ChatPolicy import encode_policy, signature
from gdo.websocket.connector.Websocket import Websocket


class module_websocket(GDO_Module):

    ##########
    # Config #
    ##########

    def gdo_module_config(self) -> list[GDT]:
        return [
            GDT_Host('ws_host').not_null().initial('127.0.0.1'),
            GDT_Port('ws_port').not_null().initial('61551'),
            GDT_Bool('ws_tls').not_null().initial('0'),
            GDT_Path('ws_tls_key').existing_file(),
            GDT_Path('ws_tls_cert').existing_file(),
            GDT_Host('ws_client_host').not_null().initial(Application.config('core.domain')),
            GDT_Port('ws_client_port').not_null().initial('61555'),
            GDT_Bool('ws_client_tls').not_null().initial('1'),
            GDT_Bool('ws_autoconnect').not_null().initial('1'),
            GDT_Bool('ws_raw').not_null().initial('1'),
            GDT_Bool('ws_allow_dog_cmds').not_null().initial('1').tooltip('tt_ws_allow_dog_cmds'),
            GDT_Bool('ws_allow_mira_ai').not_null().initial('1').tooltip('tt_ws_allow_mira_ai'),
            GDT_Bool('ws_all_to_mira').not_null().initial('0').tooltip('tt_ws_all_to_mira'),
            GDT_Bool('ws_mira_comment_commands').not_null().initial('0').tooltip('tt_ws_mira_comment_commands'),
            GDT_PageLocation('ws_raw_location').initial('_left_bar'),
        ]

    def cfg_host(self) -> str:
        return self.get_config_val('ws_host')

    def cfg_port(self) -> int:
        return self.get_config_value('ws_port')

    def cfg_tls(self) -> bool:
        return self.get_config_value('ws_tls')

    def cfg_tls_key_path(self) -> str:
        return self.get_config_val('ws_tls_key')

    def cfg_tls_cert_path(self) -> str:
        return self.get_config_val('ws_tls_cert')

    def cfg_client_host(self) -> str:
        return self.get_config_val('ws_client_host')

    def cfg_client_port(self) -> int:
        return self.get_config_value('ws_client_port')

    def cfg_client_tls(self) -> bool:
        return self.get_config_value('ws_client_tls')

    def cfg_auto_connect(self) -> bool:
        return self.get_config_value('ws_autoconnect')

    def cfg_mira_comment_commands(self) -> bool:
        return bool(self.get_config_value('ws_mira_comment_commands'))

    def cfg_allow_dog_cmds(self) -> bool:
        return bool(self.get_config_value('ws_allow_dog_cmds'))

    def cfg_allow_mira_ai(self) -> bool:
        return bool(self.get_config_value('ws_allow_mira_ai'))

    def cfg_all_to_mira(self) -> bool:
        return bool(self.get_config_value('ws_all_to_mira'))

    ########
    # Init #
    ########

    async def gdo_install(self):
        if not GDO_Server.get_by_connector('websocket'):
            GDO_Server.blank({
                'serv_name': 'ws',
                'serv_connector': 'websocket',
            }).insert()

    def gdo_init_gdts(self):
        Connector.register(Websocket)

    def gdo_load_scripts(self, page: 'GDT_Page'):
        self.add_js('js/pygdo_websocket.js')
        self.add_css('css/pygdo_websocket.css')

    def autoconnect_script(self):
        self.add_js_inline("window.gdo.ws.init();")

    @staticmethod
    def chat_cookie() -> str | None:
        name = Application.config('sess.name', GDO_Session.COOKIE_NAME) or GDO_Session.COOKIE_NAME
        return Application.get_cookie(name)

    def embed_chat(self, user: GDO_User | None, *, allow_dog_cmds: bool | None = None,
                   allow_mira_ai: bool | None = None, all_to_mira: bool | None = None) -> GDT_HTML:
        """Render a click-to-connect chat widget for the current web session."""
        if not Websocket.can_chat(user):
            return GDT_HTML().html(f'<p>{escape(self.t("ws_chat_sign_in", ()))}</p>')
        policy = encode_policy(allow_dog_cmds, allow_mira_ai, all_to_mira)
        mac = signature(policy, self.chat_cookie())
        if not mac:
            return GDT_HTML().html(f'<p>{escape(self.t("ws_chat_unavailable", ()))}</p>')
        label = escape(self.t('ws_open_chat', ()))
        message = escape(self.t('ws_chat_message', ()))
        send = escape(self.t('ws_chat_send', ()))
        return GDT_HTML().html(
            f'<section data-ws-chat="{policy}" data-ws-signature="{mac}">'
            f'<button type="button" data-ws-open-chat>{label}</button>'
            '<template><div><div class="ws-chat-log" data-ws-log data-ws-latest>'
            '<div data-ws-input></div><div data-ws-reply aria-live="polite"></div></div>'
            f'<form><label>{message} <input data-ws-cmdline type="text" required></label> '
            f'<button type="submit">{send}</button></form></div></template></section>')

    def gdo_init_sidebar(self, page: 'GDT_Page'):
        cookie = json.dumps(self.chat_cookie()).replace('<', '\\u003c')
        self.add_js_inline("window.gdo.ws.tls = " + str(int(self.cfg_client_tls())) +";\nwindow.gdo.ws.ip = '" + self.cfg_client_host() + "';\nwindow.gdo.ws.port = " + str(self.cfg_client_port()) + ";\nwindow.gdo.ws.cookie = " + cookie + ";")
        if self.get_config_value('ws_raw'):
            self.get_config_value('ws_raw_location').add_field(GDT_Link().href(self.href('raw')).text('module_websocket').icon('plug'))
