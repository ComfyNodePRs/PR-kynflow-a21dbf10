import { app } from '../../scripts/app.js';
import { api } from '../../scripts/api.js';

let panel;
let frame;
let status;
let opening = false;

async function openCanvas() {
  if (!panel) {
    panel = document.createElement('dialog');
    panel.setAttribute('aria-label', 'Kynflow');
    panel.style.cssText = 'position:fixed;inset:0;margin:auto;width:100vw;height:100dvh;max-width:100%;max-height:100%;padding:0;border:0;background:#17191d;color:#eee';
    const bar = document.createElement('header');
    bar.style.cssText = 'height:36px;display:flex;align-items:center;gap:16px;padding:0 12px;font:14px system-ui';
    const back = document.createElement('button');
    back.type = 'button';
    back.textContent = '← ComfyUI';
    back.onclick = () => panel.close();
    status = document.createElement('span');
    status.setAttribute('role', 'status');
    bar.append(back, status);
    frame = document.createElement('iframe');
    frame.title = 'Kynflow';
    frame.allow = 'clipboard-read; clipboard-write; fullscreen';
    frame.style.cssText = 'display:block;width:100%;height:calc(100% - 36px);border:0';
    panel.append(bar, frame);
    document.body.append(panel);
  }
  if (!panel.open) panel.showModal();
  if (opening) return;
  opening = true;
  try {
    status.textContent = 'Kynflow…';
    const response = await api.fetchApi('/kynflow/launch', { method: 'POST' });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || response.statusText);
    // Keep the live board mounted across switches, including unsaved text and the viewport.
    const url = `http://127.0.0.1:${result.port}/`;
    if (frame.src !== url || frame.dataset.pid !== String(result.pid)) {
      frame.dataset.pid = String(result.pid);
      frame.src = url;
    }
    // Also works when ComfyUI's --offline policy blocks cross-port frames.
    const link = document.createElement('a');
    link.href = url;
    link.target = '_blank';
    link.rel = 'noopener';
    link.textContent = 'Kynflow ↗';
    status.replaceChildren(link);
  } catch (error) {
    status.textContent = String(error.message || error);
  } finally {
    opening = false;
  }
}

app.registerExtension({
  name: 'Kynflow.Canvas',
  commands: [{ id: 'Kynflow.OpenCanvas', label: 'Kynflow', function: openCanvas }],
  menuCommands: [{ path: ['View'], commands: ['Kynflow.OpenCanvas'] }],
});
