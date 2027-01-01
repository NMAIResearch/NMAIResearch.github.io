// The front page's button "Copy for your agent": it copies the text in the box, its paragraphs parted by an empty line.
// The button stays hidden without this script, and where the browser gives no clipboard; the text can be selected all the same.
// The words for both answers stand in the page, in its own language.
document.addEventListener('DOMContentLoaded', () => {
  const [button, box, status, done, failed] = ['agentCopy', 'agentText', 'agentCopied', 'agentDone', 'agentFailed'].map(id => document.getElementById(id));
  if (!button || !box || !status || !done || !failed || typeof navigator.clipboard?.writeText !== 'function') return;
  button.parentElement.hidden = false;
  let last = 0;
  button.addEventListener('click', async () => {
    const press = ++last, text = [...box.querySelectorAll('p')].map(p => p.textContent.trim()).join('\n\n');
    // Emptied first: the same words put there again would not be read out a second time.
    status.textContent = '';
    let answer = done;
    try { await navigator.clipboard.writeText(text); } catch { answer = failed; }
    // Only the last press is answered: an earlier one may come back later.
    setTimeout(() => { if (press === last) status.textContent = answer.textContent; }, 100);
  });
});
