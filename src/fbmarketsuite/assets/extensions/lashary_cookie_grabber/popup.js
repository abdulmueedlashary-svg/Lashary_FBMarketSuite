document.addEventListener('DOMContentLoaded', async () => {
  const fbDot = document.getElementById('fbDot');
  const fbStatusText = document.getElementById('fbStatusText');
  const cUserDetails = document.getElementById('cUserDetails');
  const btnSendToApp = document.getElementById('btnSendToApp');
  const btnCopyJson = document.getElementById('btnCopyJson');
  const btnCopyHeader = document.getElementById('btnCopyHeader');
  const toastMsg = document.getElementById('toastMsg');

  let currentCookies = [];
  let cUserVal = '';
  let xsVal = '';

  function showToast(text, isError = false) {
    toastMsg.textContent = text;
    toastMsg.className = 'message ' + (isError ? 'error' : 'success');
    setTimeout(() => {
      toastMsg.className = 'message';
    }, 4000);
  }

  async function loadCookies() {
    try {
      const dotCookies = await chrome.cookies.getAll({ domain: ".facebook.com" });
      const nonDotCookies = await chrome.cookies.getAll({ domain: "facebook.com" });
      const map = new Map();
      [...dotCookies, ...nonDotCookies].forEach(c => map.set(c.name, c));
      currentCookies = Array.from(map.values());

      const cUser = currentCookies.find(c => c.name === 'c_user');
      const xs = currentCookies.find(c => c.name === 'xs');
      cUserVal = cUser ? cUser.value : '';
      xsVal = xs ? xs.value : '';

      if (cUserVal && xsVal) {
        fbDot.className = 'dot green';
        fbStatusText.textContent = 'Active Facebook Session';
        cUserDetails.textContent = `UID: ${cUserVal} • Total Cookies: ${currentCookies.length}`;
      } else {
        fbDot.className = 'dot red';
        fbStatusText.textContent = 'Not Logged In to Facebook';
        cUserDetails.textContent = 'Please log in to facebook.com in this browser first.';
      }
    } catch (e) {
      fbDot.className = 'dot red';
      fbStatusText.textContent = 'Cookie Read Error';
      cUserDetails.textContent = e.message;
    }
  }

  function getCleanCookies() {
    return currentCookies.map(c => ({
      name: c.name,
      value: c.value,
      domain: c.domain || '.facebook.com',
      path: c.path || '/',
      secure: c.secure !== undefined ? c.secure : true,
      httpOnly: c.httpOnly !== undefined ? c.httpOnly : false,
      sameSite: c.sameSite || 'None',
      expirationDate: c.expirationDate
    }));
  }

  function getHeaderString() {
    return currentCookies.map(c => `${c.name}=${c.value}`).join('; ');
  }

  btnCopyJson.addEventListener('click', async () => {
    if (!currentCookies.length) {
      showToast('No Facebook cookies found!', true);
      return;
    }
    const jsonStr = JSON.stringify(getCleanCookies(), null, 2);
    await navigator.clipboard.writeText(jsonStr);
    showToast('✓ Copied JSON cookies to clipboard!');
  });

  btnCopyHeader.addEventListener('click', async () => {
    if (!currentCookies.length) {
      showToast('No Facebook cookies found!', true);
      return;
    }
    const headerStr = getHeaderString();
    await navigator.clipboard.writeText(headerStr);
    showToast('✓ Copied header cookies string!');
  });

  btnSendToApp.addEventListener('click', async () => {
    if (!currentCookies.length || !cUserVal) {
      showToast('No active Facebook session to export.', true);
      return;
    }

    showToast('Sending session to Lashary App…');

    try {
      const payload = {
        uid: cUserVal,
        name: `FB User ${cUserVal}`,
        cookies: getCleanCookies(),
        header_cookies: getHeaderString(),
        source: 'chrome_extension'
      };

      // Try local Flutter host API (ports 8765, 8766, 8000)
      let sent = false;
      const ports = [8765, 8766, 8000];
      for (const p of ports) {
        try {
          const resp = await fetch(`http://127.0.0.1:${p}/v1/accounts/import_cookie_session`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
          });
          if (resp.ok) {
            const data = await resp.json();
            showToast('⚡ Session imported directly into Lashary!');
            sent = true;
            break;
          }
        } catch (_) {}
      }

      if (!sent) {
        // Fallback: Copy to clipboard so user can paste with 1 click
        const jsonStr = JSON.stringify(getCleanCookies(), null, 2);
        await navigator.clipboard.writeText(jsonStr);
        showToast('App offline: Copied JSON cookies to clipboard instead!');
      }
    } catch (e) {
      showToast(`Error: ${e.message}`, true);
    }
  });

  await loadCookies();
});
