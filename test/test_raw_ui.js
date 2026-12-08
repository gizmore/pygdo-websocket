const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {test} = require('node:test');

test('form submission sends once, retaining commands while disconnected', () => {
    let onSubmit;
    const form = {dataset: {}, addEventListener: (name, handler) => {
        assert.equal(name, 'submit'); onSubmit = handler;
    }};
    const line = {form, value: '$servers'};
    const output = [];
    const log = {appendChild: node => output.push(node)};
    const socket = {readyState: 1, send: text => output.push('sent:' + text)};
    const document = {
        getElementById: id => id === 'ws_cmdline' ? line : id === 'ws_log' ? log : null,
        createTextNode: text => text,
        createElement: tagName => ({tagName}),
    };
    const window = {gdo: {}};
    const context = {window, document, console, WebSocket: {OPEN: 1, CONNECTING: 0}};
    context.gdo = window.gdo;
    vm.runInNewContext(fs.readFileSync('gdo/websocket/js/pygdo_websocket.js', 'utf8'), context);
    window.gdo.ws.ws = socket;
    window.gdo.ws.init();
    let prevented = false;
    onSubmit({preventDefault: () => { prevented = true; }});
    assert.equal(prevented, true);
    assert.equal(line.value, '');
    assert.deepEqual(output, ['sent:$servers', {tagName: 'hr'}, ' > $servers\n']);
    line.value = 'hello duck';
    onSubmit({preventDefault() {}});
    assert.deepEqual(output.slice(-3), ['sent:hello duck', {tagName: 'hr'}, ' > hello duck\n']);
    line.value = '$help';
    socket.readyState = 3;
    onSubmit({preventDefault() {}});
    assert.equal(line.value, '$help');
    assert.match(output.at(-1), /not sent/);
    assert.equal(output.filter(node => node.tagName === 'hr').length, 2);
});

test('livestream replaces the previous input and reply without changing raw chat', () => {
    const input = {textContent: ''};
    const reply = {
        textContent: '',
        replaceChildren() { this.textContent = ''; },
        insertAdjacentHTML(_, html) { this.textContent += html; },
    };
    const log = {
        dataset: {wsLatest: ''},
        querySelector: selector => selector === '[data-ws-reply]' ? reply : input,
    };
    const window = {gdo: {}};
    const document = {getElementById: () => log};
    vm.runInNewContext(fs.readFileSync('gdo/websocket/js/pygdo_websocket.js', 'utf8'), {
        window, document, WebSocket: {OPEN: 1},
    });
    const ws = window.gdo.ws;
    const sent = [];
    ws.ws = {readyState: 1, send: message => sent.push(message)};
    ws.send('first');
    ws.appendRenderedLog(log, '<p>first reply</p>');
    ws.send('<second>');
    assert.equal(input.textContent, '> <second>');
    assert.equal(reply.textContent, '');
    ws.appendRenderedLog(log, '<p>second reply</p>');
    ws.appendRenderedLog(log, '<p>latest reply</p>');
    assert.equal(reply.textContent, '<p>latest reply</p>');
    assert.deepEqual(sent, ['first', '<second>']);
});

test('the widget sends its signed policy in the authentication frame', () => {
    const window = {gdo: {}};
    vm.runInNewContext(fs.readFileSync('gdo/websocket/js/pygdo_websocket.js', 'utf8'), {
        window, WebSocket: {OPEN: 1},
    });
    const ws = window.gdo.ws;
    ws.cookie = 'session-token';
    const frames = [];
    const socket = {readyState: 1, send: value => frames.push(value)};
    ws.sendAuth(socket);
    ws.widget = {dataset: {wsChat: '0-1', wsSignature: 'test-signature'}};
    ws.sendAuth(socket);
    assert.deepEqual(frames, ['session-token', 'ws-embed:0-1:test-signature:session-token']);
});

test('embed connects lazily and uses the embedded widget instead of the console', () => {
    let click, appends = 0, focuses = 0;
    const window = {gdo: {}};
    const document = {addEventListener: (type, callback) => { if (type === 'click') click = callback; }};
    vm.runInNewContext(fs.readFileSync('gdo/websocket/js/pygdo_websocket.js', 'utf8'), {window, document});
    const socket = window.gdo.ws;
    const button = {hidden: false, closest: () => widget};
    const log = {};
    const widget = {
        dataset: {wsChat: '0--'},
        querySelector: selector => ({
            '[data-ws-open-chat]': button,
            '[data-ws-log]': log,
            '[data-ws-cmdline]': {focus: () => { focuses++; }},
            template: {content: {cloneNode: () => ({})}},
        })[selector],
        appendChild: () => { appends++; },
    };
    let connects = 0;
    socket.init = () => { connects++; };
    assert.equal(connects, 0);
    click({target: {closest: () => button}});
    click({target: {closest: () => button}});
    assert.equal(connects, 1);
    assert.equal(socket.logElement(), log);
    assert.equal(appends, 1);
    assert.equal(focuses, 1);
});
