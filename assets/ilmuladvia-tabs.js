// Reveal the panel containing a deep link, including links to an individual action card.
(() => {
  const nav = document.querySelector('[data-ia-tabs]');
  const tabs = [...nav.querySelectorAll('[role="tab"]')];
  const panels = tabs.map(tab => document.getElementById(tab.getAttribute('aria-controls')));

  function select(index) {
    tabs.forEach((tab, i) => {
      const selected = index === i;
      tab.classList.toggle(tab.dataset.activeClass || 'active', selected);
      tab.setAttribute('aria-selected', String(selected));
      tab.tabIndex = selected ? 0 : -1;
      panels[i].classList.toggle('active', selected);
    });
  }

  function followHash() {
    const target = document.getElementById(location.hash.slice(1));
    const index = panels.findIndex(panel => target && panel.contains(target));
    select(index < 0 ? 0 : index);
    if (index >= 0) target.scrollIntoView({block: 'start'});
  }

  function activate(index) {
    const hash = '#' + panels[index].id;
    select(index);
    if (location.hash !== hash) history.pushState(null, '', hash);
  }

  tabs.forEach((tab, i) => {
    tab.addEventListener('click', () => activate(i));
    tab.addEventListener('keydown', event => {
      // The first tab is on the right in all three Urdu readers.
      const next = {ArrowLeft: (i + 1) % tabs.length, ArrowRight: (i + tabs.length - 1) % tabs.length,
        Home: 0, End: tabs.length - 1}[event.key];
      if (next === undefined) return;
      event.preventDefault();
      activate(next);
      tabs[next].focus();
    });
  });
  window.addEventListener('hashchange', followHash);
  followHash();
})();
