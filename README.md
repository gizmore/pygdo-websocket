# pygdo-websocket

Websocket Connector for the [pygdo](https://github.com/gizmore/pygdo) application framework.

Embed one chat widget per page with `module_websocket.instance().embed_chat(user,
allow_dog_cmds=False, allow_mira_ai=True, all_to_mira=False)`. Omitted options
inherit the module settings. The widget connects on click. Dog verifies a
session-bound signature using `core.secret`; a widget cannot enable Dog commands
or Mira AI if the corresponding server switch is off. The standalone console
continues to use the module settings.

- `ws_allow_dog_cmds=1`: allow commands in the WebSocket console, subject to
  the usual user permissions. Livestream connections always reject commands.
- `ws_allow_mira_ai=1`: allow chat input to reach Mira AI.
- `ws_all_to_mira=0`: require addressing Mira as usual. With `1`, all ordinary
  chat lines are forwarded without a mention. This does not enable commands or
  override the AI switch or the user's opt-out.

The module setting `ws_mira_comment_commands` defaults to off. When enabled,
WebSocket commands still run normally and are also forwarded to Mira for
commentary, subject to Mira's existing per-user opt-out. Command contents are
therefore shared with Mira; enable this only where that is appropriate.
