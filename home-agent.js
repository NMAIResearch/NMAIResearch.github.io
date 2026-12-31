// The front page's button "Copy for your agent": it copies the text in the box, its paragraphs parted by an empty line.
// The button stays hidden without this script, and where the browser gives no clipboard; the text can be selected all the same.
(() => {
  const TEXT = {en: {done: 'Copied.', failed: 'Your browser did not allow it. Please select the text and copy it.'},
    hu: {done: 'Kimásolva.', failed: 'A böngésző nem engedte. A szöveg kijelölés után kézzel is kimásolható.'}};
  document.addEventListener('DOMContentLoaded', () => {
    const button = document.getElementById('agentCopy'), box = document.getElementById('agentText'), status = document.getElementById('agentCopied');
    if (!button || !box || !status || !navigator.clipboard) return;
    const t = TEXT[document.documentElement.lang === 'hu' ? 'hu' : 'en'];
    button.hidden = false;
    button.addEventListener('click', async () => {
      const text = [...box.querySelectorAll('p')].map(p => p.textContent.trim()).join('\n\n');
      try { await navigator.clipboard.writeText(text); status.textContent = t.done; }
      catch { status.textContent = t.failed; }
    });
  });
})();
