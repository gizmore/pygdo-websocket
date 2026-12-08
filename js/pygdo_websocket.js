"use strict"

window.gdo.ws = {

    ws: null,
    tls: 0,
    autoconnect: 0,
    connecting: null,
    proto: null,
    widget: null,

    appendLog: function(log, text) {
        if(log) {
            log.appendChild(document.createTextNode(
                String(text).replace(/(?:\r\n|\r|\n)+$/, '') + "\n"
            ));
        }
    },

    appendRenderedLog: function(log, html) {
        if(log) {
            const reply = window.gdo.ws.latestReply(log);
            if (reply) reply.replaceChildren();
            const target = reply || log;
            target.insertAdjacentHTML('beforeend', String(html).replace(/(?:\r\n|\r|\n)+$/, ''));
            if (!reply) target.appendChild(document.createTextNode("\n"));
        }
    },

    latestReply: function(log) {
        return log?.dataset?.wsLatest !== undefined ? log.querySelector('[data-ws-reply]') : null;
    },

    logElement: function() {
        return this.widget ? this.widget.querySelector('[data-ws-log]') : document.getElementById('ws_log');
    },

    embed: function(widget) {
        if (this.widget || this.ws) return;
        this.widget = widget;
        const button = widget.querySelector('[data-ws-open-chat]');
        const template = widget.querySelector('template');
        widget.appendChild(template.content.cloneNode(true));
        button.hidden = true;
        this.init();
        widget.querySelector('[data-ws-cmdline]').focus();
    },

    gdo_init: function() {
        if (!document.getElementById('ws_log')) {
            return;
        }
        window.gdo.fetch('websocket.protocol.json').then(function(data) {
            window.gdo.ws.init();
        });
    },

    init: function() {
        const line = this.widget ? this.widget.querySelector('[data-ws-cmdline]') : document.getElementById('ws_cmdline');
        const form = line && line.form;
        if(form && !form.dataset.gdoWebsocketBound) {
            form.dataset.gdoWebsocketBound = '1';
            form.addEventListener('submit', function(e) {
                e.preventDefault();
                const text = line && line.value;
                if(text && text.trim() && gdo.ws.send(text)) {
                    line.value = '';
                }
            });
        }
        window.gdo.ws.connect();
    },

    connect: function() {
        const current = window.gdo.ws.ws;
        if (current && (current.readyState === WebSocket.CONNECTING || current.readyState === WebSocket.OPEN)) {
            return;
        }
        const proto = window.gdo.ws.tls ? 'wss' : 'ws';
        const wsUri = proto + "://" + window.gdo.ws.ip + ":" + window.gdo.ws.port;
        const ws = window.gdo.ws.ws = new WebSocket(wsUri);
        ws.addEventListener("open", () => {
            if(window.gdo.ws.connecting) {
                clearTimeout(window.gdo.ws.connecting);
            }
            window.gdo.ws.connecting = null;
            window.gdo.ws.sendAuth(ws);
        });
        ws.addEventListener("close", (event) => {
            if (window.gdo.ws.ws === ws) {
                window.gdo.ws.ws = null;
                if (event.code === 1008) {
                    console.warn('WebSocket authentication is required; reconnect disabled.');
                    return;
                }
                if (!window.gdo.ws.connecting) {
                    window.gdo.ws.connecting = setTimeout(() => {
                        window.gdo.ws.connecting = null;
                        window.gdo.ws.connect();
                    }, 60000);
                }
            }
        });
        ws.addEventListener("message", (e) => {
            const log = window.gdo.ws.logElement();
            if(log) {
                window.gdo.ws.appendRenderedLog(log, e.data);
            } else {
                 console.log(e.data);
            }
        });
        ws.addEventListener("error", (e) => {
            console.error(e)
        });
    },
    sendAuth: function(ws) {
        if (ws && ws.readyState === WebSocket.OPEN) {
            const {cookie, widget} = this;
            ws.send(widget ? `ws-embed:${widget.dataset.wsChat}:${widget.dataset.wsSignature}:${cookie}` : cookie);
        }
    },
    send: function(data, ws) {
        const log = this.logElement();
        const reply = window.gdo.ws.latestReply(log);
        ws = ws || window.gdo.ws.ws;
        if (!ws || ws.readyState !== WebSocket.OPEN) {
            console.warn('WebSocket is not open; message was not sent.');
            if (reply) reply.textContent = 'Not connected; command was not sent.';
            else window.gdo.ws.appendLog(log, 'Not connected; command was not sent.');
            return false;
        }
        ws.send(data);
        if (reply) {
            log.querySelector('[data-ws-input]').textContent = '> ' + data;
            reply.replaceChildren();
        } else {
            if (log && !this.widget) log.appendChild(document.createElement('hr'));
            window.gdo.ws.appendLog(log, " > " + data);
        }
        return true;
    },

};

if (typeof document !== 'undefined') {
    document.addEventListener?.('click', (event) => {
        const button = event.target.closest('[data-ws-open-chat]');
        if (button && !button.hidden) window.gdo.ws.embed(button.closest('[data-ws-chat]'));
    });
}
