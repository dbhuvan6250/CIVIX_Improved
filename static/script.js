document.addEventListener('DOMContentLoaded', () => {
  const menuButton = document.querySelector('.menu-toggle');
  const nav = document.querySelector('.nav-links');
  if (menuButton && nav) {
    menuButton.addEventListener('click', () => {
      const isOpen = nav.classList.toggle('open');
      menuButton.setAttribute('aria-expanded', String(isOpen));
    });
    nav.querySelectorAll('a').forEach(link => link.addEventListener('click', () => {
      nav.classList.remove('open'); menuButton.setAttribute('aria-expanded', 'false');
    }));
  }

  const launch = document.getElementById('chatLaunch');
  const panel = document.getElementById('chatPanel');
  const close = document.getElementById('chatClose');
  const form = document.getElementById('chatForm');
  const input = document.getElementById('chatInput');
  const messages = document.getElementById('chatMessages');
  const setChatOpen = (open) => {
    if (!panel || !launch) return;
    panel.hidden = !open;
    const label = launch.querySelector('span');
    if (label) label.textContent = open ? 'Close assistant' : 'Ask CIVIX';
    launch.setAttribute('aria-expanded', String(open));
    if (open && input) input.focus();
  };
  if (launch && panel) launch.addEventListener('click', () => setChatOpen(panel.hidden));
  if (close) close.addEventListener('click', () => setChatOpen(false));
  function addMessage(text, who) {
    const el = document.createElement('div'); el.className = who === 'user' ? 'user-msg' : 'bot-msg';
    el.textContent = text; messages.appendChild(el); messages.scrollTop = messages.scrollHeight; return el;
  }
  if (form && input && messages) form.addEventListener('submit', async (event) => {
    event.preventDefault(); const message = input.value.trim(); if (!message) return;
    addMessage(message, 'user'); input.value = ''; const pending = addMessage('Thinking…', 'bot');
    const sendButton = form.querySelector('button'); if (sendButton) sendButton.disabled = true;
    try {
      const response = await fetch('/api/chat', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({message})});
      const data = await response.json(); pending.textContent = data.reply || 'Sorry, I could not respond.';
    } catch (error) { pending.textContent = 'I could not connect just now. Please try again.'; }
    finally { if (sendButton) sendButton.disabled = false; input.focus(); }
  });
});
