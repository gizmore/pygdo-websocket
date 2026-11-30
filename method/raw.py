from gdo.base.GDT import GDT
from gdo.core.GDO_Server import GDO_Server
from gdo.core.GDT_Container import GDT_Container
from gdo.core.GDT_String import GDT_String
from gdo.form.GDT_Form import GDT_Form
from gdo.form.MethodForm import MethodForm
from gdo.message.GDT_PRE import GDT_PRE


class raw(MethodForm):

    @classmethod
    def gdo_trigger(cls) -> str:
        return ''

    def gdo_user_type(self) -> str | None:
        return 'guest,member'

    def gdo_create_form(self, form: GDT_Form) -> None:
        server = GDO_Server.get_by_connector('websocket')
        trigger = server.get_trigger() if server else '$'
        form.text('info_websocket_raw', (trigger, trigger), escaped=True)
        form.add_fields(
            GDT_String('ws_cmdline').not_null(),
        )
        super().gdo_create_form(form)

    def render_page(self) -> GDT:
        return GDT_Container().add_fields(
            GDT_PRE().attr('id', 'ws_log'),
            super().render_page()
        )

    def form_submitted(self) -> GDT:
        return self.msg('msg_ws_raw_sent')
