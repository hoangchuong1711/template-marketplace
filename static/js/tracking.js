// No cookies or query strings leave this website. Business events come from backend.
(() => {
  const element = document.getElementById('browser-tracking');
  if (!element || !window.crypto?.randomUUID) return;
  const page = JSON.parse(element.textContent);
  for (const name of page.names) {
    const body = JSON.stringify({name, event_id: crypto.randomUUID(), token: page.token});
    fetch('/events/', {
      method: 'POST', credentials: 'same-origin', keepalive: true,
      headers: {'Content-Type': 'application/json', 'X-CSRFToken': page.csrf}, body,
    }).catch(() => { /* Tracking failure must not interrupt browsing or checkout. */ });
  }
})();
