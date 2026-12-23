"""Puts the site's palette, layout and header around a diagram drawn by Archify. Used by both reproduce scripts."""

HEAD = '''
<style data-design-style="screen">
/* Screen layouts for the authored article and the generated diagram shells. */
@media screen {
  body[data-design-page="article-print"] { padding: 0; }
  body[data-design-page="article-print"] .page {
    box-sizing: border-box;
    inline-size: min(calc(100% - 28px), 57rem);
    min-block-size: 0;
    margin: 20px auto;
    padding: clamp(18px,6vw,82px);
    border: 0;
    box-shadow: none;
  }
  body[data-design-page="article-print"] .page :is(p,li,td,th,a) { overflow-wrap: anywhere; }
  body[data-design-page="article-print"] .page table { inline-size: 100%; table-layout: fixed; }
  body[data-design-page="article-print"] .title { max-inline-size: 21ch; }
  body[data-design-page="diagram"] .toolbar { min-inline-size: 0; flex-wrap: wrap; }
  body[data-design-page="diagram"] .container { box-sizing: border-box; max-inline-size: min(94vw, 1440px); min-inline-size: 0; }
  body[data-design-page="diagram"] :is(h1,h2,h3,button) { overflow-wrap: anywhere; }
  body[data-design-page="diagram"] .toolbar > * { min-inline-size: 0; }
  body[data-design-page="diagram"] .container :is(img,iframe) { max-inline-size: 100%; }
}
@media (max-width: 640px) {
  body[data-design-page="diagram"] .toolbar { gap: 6px; }
  body[data-design-page="diagram"] .toolbar :is(a,button,input,select) { max-inline-size: 100%; }
  body[data-design-page="diagram"] .container { padding-inline: min(14px, 4vw); }
}
@media (prefers-reduced-motion: reduce) {
  body[data-design-page="diagram"] .toolbar * { transition: none !important; animation-duration: .001ms !important; }
}
@media screen {
  body[data-design-page="article-print"] .page {
    border-block-start: 5px solid var(--navy, #21334c);
    font-size: 1rem;
  }
  body[data-design-page="article-print"] .title {
    font: 500 clamp(2.25rem,6vw,4.5rem)/1.02 Georgia, "DejaVu Serif", serif;
    letter-spacing: -.042em;
  }
  body[data-design-page="diagram"] .toolbar { border-block-end: 4px solid var(--frontend-stroke, currentColor); }
  body[data-design-page="diagram"] .container { border-block-start: 1px solid var(--frontend-stroke, currentColor); }
  body[data-design-page="diagram"] .container h1 { font: 500 clamp(1.8rem,4.7vw,3.6rem)/1.04 Georgia, "DejaVu Serif", serif; }
}
</style>
<style data-journal-release="screen">
/* Plain section labels and a steady status cue around the diagram. */
@media screen {
  html[data-preset="signal-flow"] body { background-image: none; }
  html[data-preset="signal-flow"][data-theme="light"] body { background-image: none; }
  html[data-preset="signal-flow"] .header-row::after {
    background: transparent;
    border: 0;
    border-radius: 0;
    padding: 0;
    box-shadow: none;
  }
  .diagram-guide-eyebrow, .relationship-lens-eyebrow,
  .route-probe-eyebrow, .semantic-lens-eyebrow { letter-spacing: .045em; }
  .cards > .card {
    background: transparent;
    border: 0;
    border-block-start: 1px solid var(--toolbar-border);
    border-radius: 0;
    box-shadow: none;
  }
  .guided-view-copy { border-left:0; }
}
</style><link rel="stylesheet" href="site-header.css">
<style>
/* The view buttons keep one line and the row scrolls. In a frame the outer page already shows the site header. */
.diagram-nav button{white-space:nowrap;flex-shrink:0}
@media(max-width:480px){.diagram-nav button,.diagram-nav [data-view="reset"]{min-width:2.25rem}.diagram-nav :is(#btn-route-probe,#btn-overview-map,#btn-semantic-lens){padding-inline:.25rem}}
html[data-framed] .site-header{display:none}
</style>
<script>if (window.self !== window.top) document.documentElement.dataset.framed = 'true';</script>
<script defer src="survey-field.js"></script>
'''

BODY = '''<body data-design-page="diagram" class="portfolio-standalone">
<header class="site-header" data-survey-field><div><a class="brand" href="index.html">NMAI Research</a>
<div class="brand-subtitle">Independent AI research</div></div>
<nav aria-label="Main navigation" class="site-nav"><a aria-current="true" href="research.html">Research<span class="nav-vault"> Vault</span></a><a href="software-vault/">Software<span class="nav-vault"> Vault</span></a><a href="https://nmairesearch.com/game-vault/">Game<span class="nav-vault"> Vault</span></a><a href="music-vault/">Music<span class="nav-vault"> Vault</span></a><a href="video-vault/">Video<span class="nav-vault"> Vault</span></a></nav>
<button class="theme-toggle-btn" type="button" aria-label="Switch diagram colour theme" onclick="document.getElementById('btn-theme').click()">Theme</button></header>
'''

PULSE = 'html[data-motion-capable="true"] .pulse-dot { animation: %s; }'


def swap(page, old, new):
    """Replace the one place that holds the old text; refuse none or several."""
    if page.count(old) != 1:
        raise RuntimeError(f'Expected one place in the diagram for {old!r}')
    return page.replace(old, new)


def dress(rendered, palette):
    """Return the page as the site publishes it."""
    page = swap(rendered, PULSE % 'pulse 2s infinite', PULSE % 'none')
    page = swap(page, '</head>', '<style id="nmai-house-palette">\n' + palette + '</style>\n' + HEAD + '</head>')
    return swap(page, '<body>\n', BODY)
