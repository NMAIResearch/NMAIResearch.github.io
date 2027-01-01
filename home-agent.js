// The front page's button "Copy for your agent": it copies the text in the box, its paragraphs parted by an empty line.
// The button stays hidden without this script, and where the browser gives no clipboard; the text can be selected all the same.
// The words for both answers stand in the page, in its own language.
document.addEventListener('DOMContentLoaded', () => {
  const [button, box, status, done, failed] = ['agentCopy', 'agentText', 'agentCopied', 'agentDone', 'agentFailed'].map(id => document.getElementById(id));
  if (!button || !box || !status || !done || !failed || !navigator.clipboard?.writeText) return;
  button.hidden = false;
  let wait;
  button.addEventListener('click', async () => {
    const text = [...box.querySelectorAll('p')].map(p => p.textContent.trim()).join('\n\n');
    // Emptied first: the same words put there again would not be read out a second time.
    clearTimeout(wait);
    status.textContent = '';
    let answer = done;
    try { await navigator.clipboard.writeText(text); } catch { answer = failed; }
    clearTimeout(wait);
    wait = setTimeout(() => { status.textContent = answer.textContent; }, 100);
  });
});
