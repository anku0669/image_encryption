/* main.js — Image Cipher frontend */

// ── NAV scroll effect ────────────────────────────────────────────────────────
window.addEventListener('scroll', () => {
  document.querySelector('nav').classList.toggle('scrolled', window.scrollY > 60);
});

// ── Tab switching ────────────────────────────────────────────────────────────
function switchTab(tab) {
  document.querySelectorAll('.tool-tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.tool-panels').forEach(p => p.classList.remove('active'));
  document.querySelector(`.tool-tab[data-tab="${tab}"]`).classList.add('active');
  document.getElementById(`panel-${tab}`).classList.add('active');
}

// ── Cipher selection ─────────────────────────────────────────────────────────
function selectCipher(el) {
  el.closest('.cipher-grid').querySelectorAll('.cipher-opt').forEach(b => b.classList.remove('sel'));
  el.classList.add('sel');
}

// ── Password toggle ──────────────────────────────────────────────────────────
function togglePw(inputId, btn) {
  const inp = document.getElementById(inputId);
  const isPass = inp.type === 'password';
  inp.type = isPass ? 'text' : 'password';
  btn.textContent = isPass ? 'hide' : 'show';
}

// ── Drag & drop / file input ─────────────────────────────────────────────────
let encFile = null, decFile = null;

function setupDrop(dzId, inputId, fileVar, accept) {
  const dz = document.getElementById(dzId);

  dz.addEventListener('click', () => document.getElementById(inputId).click());

  dz.addEventListener('dragover', e => { e.preventDefault(); dz.classList.add('drag'); });
  dz.addEventListener('dragleave', () => dz.classList.remove('drag'));
  dz.addEventListener('drop', e => {
    e.preventDefault();
    dz.classList.remove('drag');
    const f = e.dataTransfer.files[0];
    if (f) handleFile(f, dzId, fileVar);
  });

  document.getElementById(inputId).addEventListener('change', e => {
    if (e.target.files[0]) handleFile(e.target.files[0], dzId, fileVar);
  });
}

function handleFile(f, dzId, varName) {
  if (varName === 'enc') encFile = f;
  else decFile = f;

  const dz = document.getElementById(dzId);
  const empty = dz.querySelector('.dz-empty');
  const preview = dz.querySelector('.file-preview');
  const thumb = dz.querySelector('.file-thumb');
  const encThumb = dz.querySelector('.file-enc-thumb');
  const nameEl = dz.querySelector('.file-info-name');
  const metaEl = dz.querySelector('.file-info-meta');

  empty.style.display = 'none';
  preview.style.display = 'flex';
  dz.classList.add('has-file');
  nameEl.textContent = f.name;
  metaEl.textContent = formatBytes(f.size) + ' · ' + (f.type || 'application/octet-stream');

  if (f.name.endsWith('.enc')) {
    if (thumb) thumb.style.display = 'none';
    if (encThumb) encThumb.style.display = 'flex';
  } else {
    if (encThumb) encThumb.style.display = 'none';
    if (thumb) {
      thumb.style.display = 'block';
      const url = URL.createObjectURL(f);
      thumb.src = url;
    }
  }
}

function clearFile(dzId, varName, e) {
  e.stopPropagation();
  if (varName === 'enc') encFile = null;
  else decFile = null;

  const dz = document.getElementById(dzId);
  dz.querySelector('.dz-empty').style.display = '';
  dz.querySelector('.file-preview').style.display = 'none';
  dz.classList.remove('has-file', 'drag');
  const thumb = dz.querySelector('.file-thumb');
  if (thumb) thumb.src = '';
}

// ── Status helpers ────────────────────────────────────────────────────────────
function setStatus(boxId, type, msg) {
  const box = document.getElementById(boxId);
  box.className = 'status-box ' + type;
  box.querySelector('.status-msg').textContent = msg;
  box.querySelector('.progress-fill').style.width = '0%';
  const dlBtn = box.querySelector('.dl-btn');
  if (dlBtn) dlBtn.style.display = 'none';
}

function setProgress(boxId, pct) {
  document.getElementById(boxId).querySelector('.progress-fill').style.width = pct + '%';
}

function showDownload(boxId, url, filename) {
  const box = document.getElementById(boxId);
  const dlBtn = box.querySelector('.dl-btn');
  dlBtn.href = url;
  dlBtn.download = filename;
  dlBtn.textContent = 'Download ' + filename;
  dlBtn.style.display = 'inline-flex';
}

// ── Upload & process ─────────────────────────────────────────────────────────
async function runEncrypt() {
  if (!encFile) return alert('Please select an image file.');
  const pw = document.getElementById('enc-pw').value;
  if (!pw) return alert('Please enter a password.');

  const cipher = document.querySelector('#panel-encrypt .cipher-opt.sel')?.dataset.cipher || 'aes-gcm';
  const btn = document.getElementById('enc-btn');
  btn.disabled = true;

  setStatus('enc-status', 'working', 'Encrypting your image…');
  setProgress('enc-status', 20);

  const form = new FormData();
  form.append('image', encFile);
  form.append('password', pw);
  form.append('cipher', cipher);

  try {
    setProgress('enc-status', 50);
    const res = await fetch('/encrypt', { method: 'POST', body: form });

    if (!res.ok) {
      const err = await res.json();
      setStatus('enc-status', 'err', err.error || 'Encryption failed.');
      return;
    }

    setProgress('enc-status', 90);
    const blob = await res.blob();
    const url  = URL.createObjectURL(blob);
    const outName = encFile.name.replace(/\.[^.]+$/, '') + '.enc';

    setStatus('enc-status', 'ok', `Encrypted successfully with ${cipher.toUpperCase()} · ${formatBytes(blob.size)}`);
    setProgress('enc-status', 100);
    showDownload('enc-status', url, outName);

  } catch (e) {
    setStatus('enc-status', 'err', 'Network error: ' + e.message);
  } finally {
    btn.disabled = false;
  }
}

async function runDecrypt() {
  if (!decFile) return alert('Please select an encrypted file.');
  const pw = document.getElementById('dec-pw').value;
  if (!pw) return alert('Please enter a password.');

  const btn = document.getElementById('dec-btn');
  btn.disabled = true;

  setStatus('dec-status', 'working', 'Decrypting…');
  setProgress('dec-status', 20);

  const form = new FormData();
  form.append('encfile', decFile);
  form.append('password', pw);

  try {
    setProgress('dec-status', 50);
    const res = await fetch('/decrypt', { method: 'POST', body: form });

    if (!res.ok) {
      const err = await res.json();
      setStatus('dec-status', 'err', err.error || 'Decryption failed.');
      return;
    }

    setProgress('dec-status', 90);
    const blob    = await res.blob();
    const url     = URL.createObjectURL(blob);
    const outName = decFile.name.replace(/\.enc$/, '') || 'decrypted';

    // Try to get extension from content-disposition header
    const cd   = res.headers.get('content-disposition') || '';
    const match = cd.match(/filename="?([^"]+)"?/);
    const fname = match ? match[1] : outName;

    setStatus('dec-status', 'ok', `Decrypted successfully · ${formatBytes(blob.size)}`);
    setProgress('dec-status', 100);
    showDownload('dec-status', url, fname);

  } catch (e) {
    setStatus('dec-status', 'err', 'Network error: ' + e.message);
  } finally {
    btn.disabled = false;
  }
}

// ── Helpers ──────────────────────────────────────────────────────────────────
function formatBytes(b) {
  if (b < 1024) return b + ' B';
  if (b < 1048576) return (b / 1024).toFixed(1) + ' KB';
  return (b / 1048576).toFixed(2) + ' MB';
}

// ── Init ─────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  setupDrop('dz-enc', 'fi-enc', 'enc', 'image/*');
  setupDrop('dz-dec', 'fi-dec', 'dec', '.enc');

  // Set first cipher as selected
  document.querySelectorAll('.cipher-opt:first-child').forEach(el => el.classList.add('sel'));
});
