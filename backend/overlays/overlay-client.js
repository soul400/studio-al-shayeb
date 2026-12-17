(function () {
  window.AlShayebOverlay = function (overlayKey, onState, onRanking) {
    var wsUrl = (location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws/overlays';
    var ws = null;
    var retryMs = 1500;

    function connect() {
      ws = new WebSocket(wsUrl);
      ws.onmessage = function (ev) {
        try {
          var msg = JSON.parse(ev.data);
          if (msg.type === 'overlay_state' && msg.payload && msg.payload.overlay_key === overlayKey) {
            onState(Boolean(msg.payload.visible), msg.payload.payload || {});
          } else if (msg.type === 'ranking_updated' && typeof onRanking === 'function') {
            onRanking(msg.payload);
          }
        } catch (e) {}
      };
      ws.onclose = function () {
        onState(false, {});
        setTimeout(connect, retryMs);
      };
      ws.onerror = function () {
        try { ws.close(); } catch (e) {}
      };
    }

    // Also hydrate via REST once on load for instant preview
    fetch('/api/overlays')
      .then(function (r) { return r.json(); })
      .then(function (list) {
        var found = list.find(function (x) { return x.overlay_key === overlayKey; });
        if (found) onState(Boolean(found.visible), found.payload || {});
      })
      .catch(function () {});

    connect();
  };
})();
